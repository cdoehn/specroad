"""Tiny native graphs exercise actual workers and the uncached serial oracle."""
from contextlib import contextmanager, nullcontext
from hashlib import sha256
import json
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from specroad.graph.review_context_values import EndpointReviewContext
from specroad.graph.review_status import RelationReviewStatuses
from specroad.migration import model_inputs
from specroad.model.canonical import canonical_json_bytes as encode, canonical_json_sha256
from specroad.model.model_manifest import ProjectReadBinding
from specroad.validation import ModelDocument
from specroad.validation import _document_jobs as docs, _inventory as cache
from specroad.validation import _local_checks as local, _review_jobs as reviews
from support.read_only import inventory, no_write_attempts
from support.reference_project import records, write
from support.targets import SCOPE, model
from test_document_reference_pass import invoke
from test_relation_review_status import endpoints, review
from test_validation_jobs import two_workers


@contextmanager
def two_review_workers():
    with patch.object(reviews, '_cpu_count', return_value=2), \
         patch.object(reviews, '_MIN_RELATIONS_PER_JOB', 1):
        yield


def test_cli_full_report_matches_uncached_path_with_one_partition_per_source(tmp_path):
    values = records(1)
    write(tmp_path, values)
    before = inventory(tmp_path)
    argv = ['validate', '--project', str(tmp_path), '--strict', '--format', 'json']
    with no_write_attempts(), patch.object(local, 'inventory', return_value=nullcontext(None)):
        baseline = invoke(argv)
        assert baseline[0] == 0, baseline
    with no_write_attempts():
        assert invoke(argv) == invoke([*argv, '--jobs=4']) == baseline
    with no_write_attempts(allow_subprocess=True), two_workers(), two_review_workers(), \
         patch.object(docs, 'run_child', wraps=docs.run_child) as artifacts, \
         patch.object(reviews, 'run_child', wraps=reviews.run_child) as children, \
         patch.object(cache, 'artifact_entry', wraps=cache.artifact_entry) as serial_entry, \
         patch.object(cache, 'context_projection', wraps=cache.context_projection) as serial_context:
        assert invoke([*argv, '--jobs', '4']) == baseline
    assert artifacts.call_count == children.call_count == 2
    assert not serial_entry.called and not serial_context.called
    seen = [edge['relation_id'] for call in children.call_args_list
            for edge, *_ in json.loads(call.kwargs['input_bytes'])]
    assert sorted(seen) == sorted(edge['relation_id'] for v in values for edge in v['relations'])
    assert inventory(tmp_path) == before and cache.current_inventory() is None


def test_cli_selected_error_preserves_order_and_bindings_after_incomplete_review_pass(tmp_path):
    values = records(1)
    values[-1]['language'] = 'qzz'
    write(tmp_path, values)
    argv = ['validate', values[-1]['id'], '--strict', '--format', 'json', '--project', str(tmp_path)]
    with patch.object(local, 'inventory', return_value=nullcontext(None)):
        baseline = invoke(argv)
    assert baseline[0] != 0 and b'unverified_registry' in baseline[1], baseline
    with two_review_workers(), patch.object(reviews, 'run_child', side_effect=OSError) as child:
        assert invoke([*argv, '--jobs', '2']) == baseline
    assert child.call_count == 2


def test_cache_exact_bytes_detached_records_new_bindings_and_mutable_manifest_input():
    source, target = endpoints()
    first = model([source, target])
    second = model([source, target], binding=ProjectReadBinding('sample', '/other', (3, 4)))
    original = first.manifest(first.artifacts, SCOPE)
    with local.local_checks(1, first), patch.object(cache, 'artifact_entry', wraps=cache.artifact_entry) as make:
        snapshot = first.snapshot()
        assert make.call_count == 2
        a, b = model_inputs.records(snapshot)
        resource = model_inputs.record_resource(second, a)
        assert resource.binding == second.binding and resource.data['sha256'] == canonical_json_sha256(a.data)
        assert model_inputs.record_resource(first, a).binding == first.binding
        assert make.call_count == 2
        object.__setattr__(a, 'source_bytes', b.source_bytes)
        assert cache.prepared_resource(first, a) is None
        assert model_inputs.records(first)[0].source_bytes == first.documents[0].content
        doc = first.documents[0]
        padded = cache.read_native(ModelDocument(doc.path, doc.content + b'\n'))
        assert padded.source_bytes == doc.content + b'\n' and cache.prepared_resource(first, padded) is None
        changed = snapshot.artifacts
        changed[0]['statement'] = 'A different assertion with the original revision.'
        assert snapshot.manifest(changed, SCOPE).sha256 != original.sha256
        assert snapshot.manifest(snapshot.artifacts, SCOPE).canonical_bytes == original.canonical_bytes
        with local.local_checks(1, None):
            assert cache.current_inventory() is None
        assert cache.current_inventory() is not None
    assert cache.current_inventory() is None


def test_cache_native_file_canonical_manifest_and_projected_context_have_distinct_domains(tmp_path):
    project = write(tmp_path, records(1))
    originals = model_inputs.records(project)
    sources = [ModelDocument(r.path, r.source_bytes + b'\n') for r in originals]
    values = {r.path: r.data for r in originals}
    ids = {r.identity.id for r in originals}

    def respond(command, *, input_bytes, **options):
        return CompletedProcess(command, 0, docs._inspect(input_bytes), b'')

    with patch.object(docs, 'run_child', side_effect=respond):
        rows = docs._partition(project, sources, values, ids)
    for row, doc, record in zip(rows, sources, originals, strict=True):
        expected = EndpointReviewContext(record)
        assert row.checksum == sha256(doc.content).hexdigest()
        assert row.entry == model_inputs.artifact_resource(project, record.data).data
        assert row.entry['sha256'] == expected.artifact_sha256 != row.checksum
        assert row.context == expected.context_sha256 != expected.artifact_sha256


def reviewed_model():
    source, target = endpoints()
    confirmed = review(source, target)
    rejected = review(source, target, number=21, decision='rejected')
    stale = review(source, target, number=22, source_context_sha256='0' * 64)
    graph = model([*records(0)[:2], source, target, rejected, confirmed, stale])
    return graph, source, target, confirmed, rejected


def test_review_parallel_history_latest_rejection_force_and_new_observation():
    current, source, _, confirmed, rejected = reviewed_model()
    rows = model_inputs.records(current)
    expected = RelationReviewStatuses(rows)
    selected = (source['id'], confirmed['relation_id'])
    assert expected.for_relation(*selected).reason == 'current_review_rejected'
    retained = [r for r in rows if r.identity.id != rejected['id']]
    provenance = [{'path': next(r.path for r in retained if r.identity.id == confirmed['id'])}]
    with two_review_workers(), local.local_checks(4, current), \
         patch.object(reviews, 'run_child', wraps=reviews.run_child) as child:
        actual = RelationReviewStatuses(reversed(rows))
        assert actual.data == expected.data and actual.diagnostics == expected.diagnostics
        assert RelationReviewStatuses(retained).for_relation(*selected).status == 'current'
        forced = RelationReviewStatuses(retained, force_provenance=provenance)
        assert forced.for_relation(*selected).reason == 'force_review_requires_independent_evidence'
        assert not forced.approval_granted
        assert child.call_count == 2
        assert len(cache.current_inventory().relations) == 2
        assert all(b'decision' not in call.kwargs['input_bytes'] for call in child.call_args_list)


@pytest.mark.parametrize('change', ['source', 'target', 'rationale', 'missing', 'self'])
def test_review_same_id_and_revision_do_not_hide_changes(change):
    original, source, target, confirmed, _ = reviewed_model()
    if change == 'rationale':
        source['relations'][0]['rationale'] = 'New reason.'
    elif change == 'self':
        source['relations'][0]['target'] = source['id']
    elif change != 'missing':
        (source if change == 'source' else target)['statement'] = 'Changed.'
    other = model([source, confirmed] + ([] if change == 'missing' else [target]))
    rows = model_inputs.records(other)
    expected = RelationReviewStatuses(rows)
    with local.local_checks(1, original):
        RelationReviewStatuses(model_inputs.records(original))
        actual = RelationReviewStatuses(rows)
    assert encode(actual.data) == encode(expected.data) and actual.diagnostics == expected.diagnostics
    assert actual.statuses[0].status == ('invalid' if change in ('missing', 'self') else 'suspect')


@pytest.mark.parametrize('fault', ['truncated', 'swapped', 'wrong-flag', 'wrong-type', 'stale-receipt'])
def test_review_rejects_bad_partition_and_replays_every_history(fault):
    project, *_ = reviewed_model()
    sources = model_inputs.records(project)
    expected = RelationReviewStatuses(sources)

    def damaged(command, *, input_bytes, **options):
        output = reviews._inspect(input_bytes)
        _, rows = json.loads(output)
        if rows[0][2]:
            if fault == 'truncated':
                rows.clear()
            elif fault == 'swapped':
                rows[0][0] = 'REL-' + '0' * 26
            elif fault == 'wrong-flag':
                rows[0][2][0] = not rows[0][2][0]
            elif fault == 'wrong-type':
                rows[0][2][0] = 1
            output = docs._receipt(b'other' if fault == 'stale-receipt' else input_bytes, rows)
        return CompletedProcess(command, 0, output, b'')

    with two_review_workers(), local.local_checks(2, project), \
         patch.object(reviews, 'run_child', side_effect=damaged) as child:
        result = RelationReviewStatuses(sources)
        assert child.call_count == 2 and cache.current_inventory().relations == {}
        assert result.data == expected.data and result.diagnostics == expected.diagnostics
