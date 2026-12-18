"""Small differential checks against independent, serial native observations."""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
from unittest.mock import patch
from uuid import UUID

import pytest

from specroad.authoring import native_generic as writer, native_qualification as native
from specroad.authoring.project_sources import AuthoringSources
from specroad.changes._target_checks import _describe
from specroad.cli.results import serialize_result
from specroad.documents._reference_sources import ReferenceReads
from specroad.documents.tables import _resolve_table, resolve_table_block
from specroad.graph import _review_status_selection as decisions, review_status
from specroad.graph.references import RelationReferences
from specroad.migration.model_inputs import records as read_model
from specroad.model.errors import ModelError
from specroad.qualification import _evidence_jobs as evidence_jobs
from specroad.qualification.services import QualificationServices
from specroad.query import selection
from specroad.validation import _document_jobs as documents
from specroad.validation._local_checks import local_checks
from specroad.validation.values import GateContext, _GateSources
from support.linked_authoring import linked_project
from support.native_plan_authoring import files
from support.records import record_value, ref
from support.reference_project import records
from support.scenario_authoring import run_as_author
from support.targets import model
from test_document_tables import table_project
from test_evidence_jobs import _sample
from test_source_batch import COMMAND, sample, update
from test_validation_jobs import two_workers
from test_validation_reuse import reviewed_model


def _preview(root, *options):
    # The plan and audit both bind wall time and allocated IDs.
    with patch.object(writer, 'datetime') as clock, \
         patch.object(writer, 'uuid4', side_effect=[UUID(int=1), UUID(int=2)]):
        clock.now.return_value = datetime(2026, 12, 16, tzinfo=timezone.utc)
        result = run_as_author(root, [*COMMAND, '--dry-run', '--request-id', 'preview', *options])
    return result.exit_code, serialize_result(result)


def test_batch_preview_preserves_full_wire_and_exit_on_workers_and_fallback(tmp_path):
    root = tmp_path / 'project'
    _, identity = sample(root)
    before = files(root)

    def separate_gates(*args, batch_jobs, **options):
        return native.publication_gates(*args, **options)

    def serial(payloads, original, services, jobs):
        return native.validate_project(payloads, services=services)

    with patch.object(writer, 'publication_gates', separate_gates), \
         patch.object(native, 'validate_batch', serial):
        expected = _preview(root)
    assert expected[0] == 0, expected
    assert _preview(root) == expected
    with two_workers(), patch.object(documents, 'run_child', wraps=documents.run_child) as children, \
         patch.object(native, 'validate_batch', wraps=native.validate_batch) as passes:
        assert _preview(root, '--jobs', '2') == expected
        assert children.call_count >= 4
        assert passes.call_count == 2  # starting model, then one complete target
    with two_workers(), patch.object(documents, 'run_child', side_effect=OSError) as failed:
        assert _preview(root, '--jobs=2') == expected
        assert failed.called
    assert files(root) == before
    update(root, identity, 999)
    conflict = _preview(root)
    assert conflict[0] != 0 and _preview(root, '--jobs', '2') == conflict


def test_batch_jobs_rejects_bad_limits_before_any_write(tmp_path):
    from specroad.cli.commands import builtin_registry
    from specroad.cli.requests import CommandRequest
    from specroad.cli.self_description import describe_command

    root = tmp_path / 'project'
    sample(root)
    before = files(root)
    registry = builtin_registry()
    options = {'--actor-type': 'human', '--actor-id': 'editor', '--input': 'batch.json', '--jobs': '2'}
    request = CommandRequest('change.batch', options=options)
    assert registry.bind_request(request).options['--jobs'] == '2'
    schema = describe_command(registry, 'change.batch')['request_schema']
    assert schema['properties']['options']['properties']['--jobs']['type'] == 'string'
    for value in ('0', '-1', 'two', '1.5'):
        assert run_as_author(root, [*COMMAND, '--jobs=' + value]).exit_code == 2
    assert files(root) == before


def test_batch_evidence_runs_in_real_local_workers(tmp_path):
    root = tmp_path / 'project'
    linked_project(root, _sample())
    sources = AuthoringSources(root)
    payload = {**sources.snapshot.raw, **sources.receipts.payloads}
    _, expected = native.validate_project(payload)
    with patch.object(evidence_jobs, '_cpu_count', return_value=2), \
         patch.object(evidence_jobs, 'run_child', wraps=evidence_jobs.run_child) as workers:
        _, observed, _ = native.validate_batch(payload, sources.model, None, 2)
    assert expected == observed and workers.call_count == 2


def test_batch_checks_live_content_and_history_on_every_gate_and_restarts(tmp_path):
    root = tmp_path / 'project'
    source = record_value('source', locator='sources/original.txt',
                          content_sha256=sha256(b'bound').hexdigest())
    linked_project(root, [source])
    sources = AuthoringSources(root)
    target = sources.model
    answers = iter([b'bound', b'changed', b'bound', b'bound', b'bound'])
    services = QualificationServices(source_content=lambda *_: next(answers))
    gates = native.publication_gates(sources, target, services=services, batch_jobs=1)[-2:]

    def context(records, gate):
        return GateContext._create(records, target.documents, target.profile, records.ids,
                                   gate, 'check', target._sources_sha256)

    with patch.object(sources, 'verify_history', wraps=sources.verify_history) as history, \
         patch.object(native, 'validate_batch', wraps=native.validate_batch) as passes:
        first = _GateSources(read_model(target))
        assert gates[0].check(context(first, gates[0])).checked_ids == tuple(sorted(first.ids))
        with pytest.raises(ModelError) as changed:
            gates[1].check(context(first, gates[1]))
        assert changed.value.reason == 'restore_source_content_changed'
        assert passes.call_count == 1
        # A failed observation invalidates reuse even within the same pass.
        gates[0].check(context(first, gates[0]))
        assert passes.call_count == 2
        second = _GateSources(read_model(target))
        for gate in gates:
            ctx = context(second, gate)
            assert gate.check(ctx).input_sha256 == ctx.input_sha256
        assert passes.call_count == 3 and history.call_count == 5
        altered = target.artifacts
        altered[0]['title'] = 'Changed with the same ID'
        other = _GateSources(read_model(model(altered)))
        with pytest.raises(ModelError) as mismatch:
            gates[1].check(context(other, gates[1]))
        assert mismatch.value.reason == 'authoring_target_binding_changed'
        assert passes.call_count == 3


def test_live_authority_inputs_never_take_the_shared_path():
    supplied = model(records(0))
    assert native._shareable(supplied, supplied.artifacts)
    for item in (dict(artifact_type='proposal'), dict(artifact_type='baseline'),
                 dict(artifact_type='task', implementation_status='implemented'),
                 dict(artifact_type='requirement', maturity='approved')):
        assert not native._shareable(supplied, [*supplied.artifacts, item])


def test_impact_reuses_one_index_and_digest_per_side_including_changed_edges():
    impact = import_module('specroad.graph.direct_impact')
    initial = records(1, requirements=2)
    edited = deepcopy(initial)
    edited[2]['relations'][0]['target'] = edited[-1]['id']
    for value in edited[2:]:
        value.update(revision=value['revision'] + 1, title='Revised ' + value['title'])
    left, right = model(initial), model(edited)
    with patch.object(impact, 'RelationIndex', wraps=impact.RelationIndex) as indices, \
         patch.object(impact, 'canonical_json_sha256', wraps=impact.canonical_json_sha256) as digests:
        _describe(left, left.artifacts, target_model=left)
        assert not indices.called and not digests.called
        diff, observed = _describe(left, right.artifacts, target_model=right)
        assert indices.call_count == digests.call_count == 2
    changed = [row['artifact_id'] for row in diff['changes']]
    assert len(changed) == 3
    for side, supplied in (('before', left), ('after', right)):
        references = RelationReferences(read_model(supplied))
        assert observed[side]['items'] == [impact.direct_impact(i, references).data for i in changed]
    assert observed['before']['items'] != observed['after']['items']


def test_review_fast_path_keeps_invalid_edges_and_actual_history():
    current, *_ = reviewed_model()
    original = decisions._status

    def serial(source, relation, index, history, **options):
        return original(source, relation, index, history)

    values = records(1)
    for supplied in (current, model(values), model(values[:-1])):
        rows = read_model(supplied)
        with patch.object(review_status, '_status', serial):
            expected = review_status.RelationReviewStatuses(rows)
        with local_checks(1, supplied, authoring=True), \
             patch.object(decisions, 'RelationReviewContext', side_effect=AssertionError):
            seen = review_status.RelationReviewStatuses(rows)
        assert seen.data == expected.data and seen.diagnostics == expected.diagnostics
    assert any(s.reason == 'missing_relation_target' for s in seen.statuses)


def test_document_queries_share_graph_but_keep_their_own_sort_page_and_inputs():
    values = table_project()
    second = table_project(limit=1)[0]
    second['id'] = ref('BLOCK', '2')
    values.append(second)
    supplied = model(values)
    ids = [values[0]['id'], second['id']]
    expected = [resolve_table_block(supplied, key).data for key in ids]
    assert [row['row_count'] for row in expected] == [2, 1]
    reads = ReferenceReads(supplied)
    values[1]['title'] = 'Different'
    changed = model(values)
    with patch.object(selection, 'LoadedGraph', wraps=selection.LoadedGraph) as graphs:
        assert [_resolve_table(reads, key).data for key in ids] == expected
        assert graphs.call_count == 1
        reads.queries.graph(read_model(changed))
        assert graphs.call_count == 2
        assert _resolve_table(ReferenceReads(supplied), ids[0]).data == expected[0]
        assert graphs.call_count == 3
