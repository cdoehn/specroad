"""Compare small complete observations with the independent, unshared readers."""
from contextlib import nullcontext
from hashlib import sha256
import json
from subprocess import CompletedProcess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from specroad.documents import _reference_sources as sources, roles, structure, views
from specroad.documents._include_graph import _include_graph
from specroad.documents.includes import DocumentIncludeCycleError
from specroad.graph import plan_sources, relation_values, review_status
from specroad.graph._review_projection import relation_content_sha256
from specroad.graph.references import RelationReferences
from specroad.graph.relations import SourceRelations
from specroad.migration import model_inputs
from specroad.model.canonical import canonical_json_bytes as encode, canonical_json_sha256
from specroad.qualification import evidence, project, _evidence_jobs
from specroad.runtime._local_jobs import weighted_groups
from specroad.storage.plan_markdown import PlanSource, parse_plan
from specroad.validation import _document_jobs as jobs, _inventory, _local_checks as local
from specroad.validation import _model_checks as checks, _review_jobs as reviews, production
from support.model_validation import artifact
from support.plan_sources import small_source
from support.profile_composition import lint
from support.read_only import no_write_attempts
from support.reference_project import records, write
from support.targets import model
from test_document_reference_pass import invoke
from test_document_views import view_project
from test_evidence_jobs import _sample
from test_production_validation_right import data_for, report
from test_validation_jobs import two_workers
from test_validation_reuse import reviewed_model, two_review_workers


@pytest.mark.parametrize('selected', [False, True], ids=['full', 'selected-error'])
def test_cli_same_bytes_and_exit_with_weighted_workers(tmp_path, selected):
    values = records(1) if selected else [*records(0)[:2], *_sample()]
    args = ['validate', '--project', str(tmp_path), '--strict', '--format', 'json']
    if selected:
        values[-1]['language'] = 'qzz'
        args.insert(1, values[-1]['id'])
    write(tmp_path, values)
    with (no_write_attempts(), patch.object(local, 'inventory', return_value=nullcontext(None)),
          patch.object(project, 'ReferenceReads', return_value=None)):
        expected = invoke(args)
    if selected:
        assert expected[0] != 0 and b'unverified_registry' in expected[1]
    else:
        assert expected[0] == 0
    assert json.loads(expected[1])['result']['checked_ids'] == sorted(v['id'] for v in values)
    with (no_write_attempts(allow_subprocess=True), two_workers(), two_review_workers(),
          patch.object(_evidence_jobs, '_cpu_count', return_value=2),
          patch.object(jobs, 'run_child', wraps=jobs.run_child) as children,
          patch.object(_inventory._Inventory, 'accept', autospec=True,
                       side_effect=_inventory._Inventory.accept) as accepted):
        assert invoke([*args, '--jobs', '2']) == expected
        assert children.call_count == 2 and accepted.call_count == 1


def test_groups_balance_bytes_while_preserving_counts_and_order():
    costs = [90, 1, 80, 2, 70, 3, 5]
    items = list(range(len(costs)))
    groups = weighted_groups(items, 2, costs.__getitem__)
    assert sorted(i for group in groups for i in group) == items
    assert sorted(map(len, groups)) == [3, 4]
    assert all(group == sorted(group) for group in groups)
    assert max(sum(costs[i] for i in group) for group in groups) < sum(costs[::2])
    assert weighted_groups(items, 2, costs.__getitem__) == groups


def test_plan_projections_share_only_the_physical_file_digest():
    raw, plan, entry = small_source()
    source = parse_plan(raw, path='spec/implementation-plans/' + plan['id'] + '.md')
    calls = []
    original = PlanSource.file_sha256.fget

    def observe(carrier):
        calls.append(carrier.path)
        return original(carrier)

    with patch.object(PlanSource, 'file_sha256', property(observe)):
        rows = plan_sources._owned_records((source,))
    assert calls == [source.path]
    assert [r.data for r in rows] == [plan, entry]
    assert [r.carrier_sha256 for r in rows] == [sha256(raw).hexdigest()] * 2


def test_relation_reader_keeps_original_bytes_and_owns_nested_fields():
    doc = model(records(1)).documents
    source = next(d for d in doc if json.loads(d.content)['artifact_type'] == 'document')
    decoded = json.loads(source.content)
    with patch.object(relation_values, 'parse_json_object', wraps=relation_values.parse_json_object) as read:
        independent = SourceRelations(source.content, path=source.path)
        checked = checks.check_document(source, decoded)
        assert read.call_count == 1
    decoded['relations'][0]['target'] = 'changed'
    assert checked == independent and checked.source_bytes == source.content
    assert checked.relations[0].data == independent.data['relations'][0]


def _respond(command, *, input_bytes, **options):
    return CompletedProcess(command, 0, jobs._inspect(input_bytes), b'')


@pytest.mark.parametrize('history', [False, True], ids=['subjects', 'review-endpoints'])
def test_field_dependencies_match_separate_graph_traversal(history):
    supplied = reviewed_model()[0] if history else model(_sample())
    rows = model_inputs.records(supplied)
    expected = checks._foreign_edges(rows, RelationReferences(rows))
    values = {row.path: row.data for row in rows}
    with patch.object(jobs, 'run_child', side_effect=_respond):
        observed = jobs._partition(supplied, supplied.documents, values)
    prepared = SimpleNamespace(targets={row.path: row.targets for row in observed})
    for cached in (None, prepared):
        edges = []
        assert not checks._reference_issues(rows, edges=edges, prepared=cached)
        assert expected and edges == expected


def test_field_dependencies_preserve_each_missing_target_and_pointer():
    requirement, contract, first, second = _sample()
    supplied = model([requirement, contract, first, second])
    all_rows = model_inputs.records(supplied)
    values = {r.path: r.data for r in all_rows}
    with patch.object(jobs, 'run_child', side_effect=_respond):
        observed = jobs._partition(supplied, supplied.documents, values)
    prepared = SimpleNamespace(targets={row.path: row.targets for row in observed})
    # Keep every referencing source byte-identical while omitting its target.
    rows = [r for r in all_rows if r.identity.id != requirement['id']]
    expected = checks._reference_issues(rows)
    assert len(expected) == 3
    assert all(item['reason'] == 'validation_field_target_missing' for item in expected)
    assert sorted(item['pointer'] for item in expected) == [
        '/subjects/0', '/subjects/0/artifact_id', '/subjects/0/artifact_id']
    assert checks._reference_issues(rows, edges=[], prepared=prepared) == expected


@pytest.mark.parametrize('fault', ['missing-link', 'stale-hash', 'wrong-id', 'missing-relation'])
def test_reject_incomplete_or_reassigned_work_even_with_new_outer_receipt(fault):
    supplied = model([*records(0)[:2], *_sample()])
    values = {d.path: json.loads(d.content) for d in supplied.documents}

    def damaged(command, *, input_bytes, **options):
        _, rows = json.loads(jobs._inspect(input_bytes))
        if fault == 'missing-link':
            next(r for r in rows if r[-3])[-3].pop()
        else:
            row = next(r for r in rows if r[-2])
            if fault == 'stale-hash':
                row[-2][0][1] = '0' * 64
            else:
                if fault == 'wrong-id':
                    row[-2][0][0] = 'REL-' + '9' * 26
                else:
                    row[-2].clear()
                row[-1] = jobs._link_binding(row[0], row[2], row[-3], row[-2])
        return CompletedProcess(command, 0, jobs._receipt(input_bytes, rows), b'')

    with patch.object(jobs, 'run_child', side_effect=damaged):
        assert jobs._partition(supplied, supplied.documents, values) is None


def test_review_reuses_bound_fields_and_hashes_but_rechecks_changed_bytes():
    supplied, source, *_ = reviewed_model()
    rows = model_inputs.records(supplied)
    baseline = review_status.RelationReviewStatuses(rows)
    expected = {(r.path, e.identity.id): relation_content_sha256(e) for r in rows for e in r.relations}
    with (two_workers(), patch.object(jobs, 'run_child', side_effect=_respond),
          local.local_checks(2, supplied),
          patch.object(review_status, 'validate_domain_fields', wraps=review_status.validate_domain_fields) as fields,
          patch.object(reviews, 'content_hash', wraps=reviews.content_hash) as compute):
        active = _inventory.current_inventory()
        assert active.edge_hashes == expected and expected
        actual = review_status.RelationReviewStatuses(rows)
        assert actual.data == baseline.data and actual.diagnostics == baseline.diagnostics
        assert not fields.called and not compute.called
        changed = tuple(SourceRelations(r.source_bytes + b'\n', path=r.path)
                        if r.identity.id == source['id'] else r for r in rows)
        assert review_status.RelationReviewStatuses(changed).data == baseline.data
        assert fields.call_count == 1
    assert _inventory.current_inventory() is None


def test_evidence_hashes_once_per_record_with_all_comparisons():
    values = _sample()
    supplied = model(values)
    with patch.object(evidence, 'cache', lambda f: f):
        expected = evidence.evidence_assessments(supplied)
    for publish in (True, False):
        with (patch.object(evidence, '_evidence_hashes', wraps=evidence._evidence_hashes) as hashes,
              patch.object(evidence, '_assess_current', wraps=evidence._assess_current) as assess):
            if publish:
                assert encode(list(evidence.evidence_assessments(supplied))) == encode(list(expected))
            else:
                evidence.check_evidence(supplied, jobs=1)
            assert hashes.call_count == 2 and assess.call_count == len(expected) == 4


def test_rule_program_shared_with_independent_evaluations_and_findings():
    values = [artifact('requirement', n, language='en') for n in range(2)]
    rule = lint('local:all', value=False, severity='error')
    data = data_for(values, rules=[rule])
    with (patch.object(production, 'SrxProgram', wraps=production.SrxProgram) as construct,
          patch.object(production, 'evaluate', wraps=production.evaluate) as evaluate):
        result = report(data)
    assert sum(c.kwargs['rule_id'] == rule['rule_id'] for c in construct.call_args_list) == 1
    calls = [c.args for c in evaluate.call_args_list if c.args[0].rule_id == rule['rule_id']]
    assert len(calls) == 2 and calls[0][0] is calls[1][0] and calls[0][1] is not calls[1][1]
    findings = [d for d in result.diagnostics if d.get('rule_id') == rule['rule_id']]
    assert sorted(d['artifact_id'] for d in findings) == sorted(v['id'] for v in values)
    assert all(d['rule_sha256'] == canonical_json_sha256(rule) for d in findings)


def test_document_snapshot_matches_separate_role_structure_include_and_view_reads():
    view = view_project()[-1]
    values = records(1)
    values[-1]['owner'] = 'team'
    supplied = model([*values, view])
    roles_before = roles.assess_document_roles(supplied).data
    structure_before = structure.assess_document_structure(supplied).data
    include_before = _include_graph(supplied.documents, DocumentIncludeCycleError, model=supplied)
    view_before = views.resolve_view(supplied, view['id']).data
    reads = sources.ReferenceReads(supplied)
    with (patch.object(sources, 'read_records', wraps=sources.read_records) as read,
          patch.object(sources, 'local_references', wraps=sources.local_references) as lookup,
          patch.object(sources, 'read_root', wraps=sources.read_root) as root):
        assert roles._assess_roles(supplied, reads=reads).data == roles_before
        assert structure._assess_structure(supplied, reads=reads).data == structure_before
        assert _include_graph(supplied.documents, DocumentIncludeCycleError,
                              model=supplied, reads=reads) == include_before
        assert views._resolve_view(supplied, view['id'], reads=reads).data == view_before
        assert read.call_count == lookup.call_count == root.call_count == 1
