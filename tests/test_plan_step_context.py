"""Small native carriers and live observations for the plan entry reader."""
from hashlib import sha256

import pytest

from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.contracts import CommandUsageError
from specroad.cli.requests import CommandRequest
from specroad.cli.self_description import describe_command
from specroad.model._schema import validate_builtin
from specroad.model.canonical import canonical_json_sha256
from specroad.model.errors import ModelError
from specroad.model.schema_catalog import SchemaCatalog
from support.domain import domain_value
from support.model import put
from support.native_plan_authoring import files
from support.plan_coverage import binding, pair, project, requirement
from support.plan_graph import edge
from support.plan_impact import native
from support.plan_sources import token
from support.records import record_value
from test_plan_context import result


def _read(root, *args):
    outcome = execute(['plan', 'context', '--format', 'json', *args], cwd=root).result
    assert outcome.complete and outcome.exit_code == 0, outcome.as_dict()
    return result(outcome)


def test_step_context_matches_reporting_capture_without_per_unit_projections(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from specroad.cli.results import serialize_result
    from specroad.query import plan_context
    from specroad.work import snapshot

    req = requirement(1)
    plan, entry = pair(1, [req], [binding(req, 1)])
    root = project(tmp_path / 'project', [(plan, entry)], [req])

    def run():
        outcome = execute(['plan', 'context', '--step', entry['id'], '--format', 'json'], cwd=root).result
        assert outcome.complete and outcome.exit_code == 0 and outcome.result_ref is None
        assert result(outcome)['context']['entry_id'] == entry['id']
        return outcome.exit_code, serialize_result(outcome).encode()

    @contextmanager
    def reporting_capture(roots, entries):
        # Reference the original full reports and linear lookup on the same bytes.
        with snapshot.InputSnapshotTask(roots, entries) as task:
            class Reference:
                @property
                def complete(self):
                    return task.state['complete']

                def advance_units(self, units):
                    task.advance(units)

                def read_input(self, root_id, path):
                    row = next(r for r in task.state['inputs']
                               if r['root_id'] == root_id and r['path'] == path)
                    assert row['complete']
                    return b''.join(task.read_block(c['sha256']) for c in row['chunks'])
            yield Reference()

    with monkeypatch.context() as reference:
        reference.setattr(plan_context, 'InputSnapshotTask', reporting_capture)
        expected = run()

    def unexpected_report(**kwargs):
        raise AssertionError('plan context requested a detailed capture report')

    monkeypatch.setattr(snapshot, 'capture_progress', unexpected_report)
    assert run() == expected


def test_context_by_stable_id_and_qualified_number_preserves_multiple_task_routes(tmp_path):
    root, values, _ = native(tmp_path / 'project', stale=False)
    req, first, second, _, _, plan, entry = values
    before = files(root)
    by_id = _read(root, '--step', entry['id'])
    assert by_id['format_version'] == 'plan-step-context-v1'
    context = by_id['context']
    assert by_id['context_sha256'] == canonical_json_sha256(context)
    assert context['model_sha256'] == canonical_json_sha256(context['sources'])
    assert context['entry_id'] == entry['id'] and context['plan_id'] == plan['id']
    assert context['display_id'] == entry['display_id']
    assert not context['approval_granted'] and not context['write_authorized']
    nodes = {n['id']: n for n in context['nodes']}
    assert len(nodes) == len(context['nodes'])
    assert nodes[entry['id']]['artifact']['implemented'] is False
    assert context['groups']['requirement'] == [req['id']]
    assert nodes[req['id']]['artifact'] == req
    for task in (first, second):
        assert nodes[task['id']]['artifact']['implementation_status'] == 'not_started'
        assert any(p['source_id'] == entry['id'] and p['type'] == 'works_on'
                   for p in nodes[task['id']]['paths'])
        assert any(p['source_id'] == task['id'] and p['type'] == 'implemented_by'
                   and p['direction'] == 'incoming' for p in nodes[req['id']]['paths'])
    assert _read(root, '--step', entry['display_id']) == by_id
    qualified = _read(root, '--step', entry['display_id'], '--plan', plan['id'], '--limit', '0')
    assert qualified['page']['node_ids'] == [] and qualified['page']['total'] == len(nodes)
    assert qualified['context'] == context and qualified['context_sha256'] == by_id['context_sha256']
    assert files(root) == before


def test_context_uses_actual_checkout_and_keeps_test_evidence_and_reviews(tmp_path):
    raw = b'pass\n'
    checkout = tmp_path / 'checkout'
    code = record_value('code_ref', file_sha256=sha256(raw).hexdigest())
    test = record_value('test')
    evidence = record_value('evidence')
    req = requirement(1)
    evidence['subjects'][0]['artifact_id'] = req['id']
    req['relations'] = [edge(1001, 'implemented_by', code['id']), edge(1002, 'verified_by', test['id'])]
    risk, decision = domain_value('risk'), domain_value('decision')
    plan, entry = pair(3, [req], [binding(req, 3)])
    entry['acceptance_criteria'] = ['Review the stored evidence.']
    entry['relations'] = [edge(1003, 'references', risk['id']), edge(1004, 'references', decision['id'])]
    root = project(tmp_path / 'model', [(plan, entry)], [req, code, test, evidence, risk, decision])
    checkout.mkdir()
    put(checkout, code['path'], raw)
    before = files(tmp_path)
    unbound = _read(root, '--step', entry['id'])['context']
    assert unbound['code_references'][0]['state'] == 'unknown'
    options = {'--project': 'model', '--code-root': 'checkout', '--step': entry['id'], '--format': 'json'}
    doc = result(execute_request({'command_id': 'plan.context', 'options': options}, cwd=tmp_path).result)
    context = doc['context']
    assert context['model_sha256'] == unbound['model_sha256'] and context != unbound
    check, = context['code_references']
    assert check['id'] == code['id'] and check['state'] == 'current'
    assert check['file_sha256'] == sha256(raw).hexdigest()
    for item in (req, test, code, evidence, decision, risk):
        assert context['groups'][item['artifact_type']] == [item['id']]
    assert context['criteria'] == [{'id': entry['id'], 'field': 'acceptance_criteria'}]
    evidence_node, = [n for n in context['nodes'] if n['id'] == evidence['id']]
    assert evidence_node['artifact']['result'] == 'failed'
    assert any(p.get('pointer') == '/subjects/0/artifact_id' for p in evidence_node['paths'])
    assert any(r['relation_id'] == req['relations'][0]['relation_id'] and r['status'] == 'unreviewed'
               for r in context['open_reviews'])
    assert files(tmp_path) == before


def test_step_inherits_real_plan_blockers_without_changing_checkboxes(tmp_path):
    req = requirement(7)
    p, before = pair(4, [req])
    q, after = pair(5, [req], [binding(req, 5)])
    prerequisite = dict(plan_id=p['id'], entry_id=before['id'], relation_id='REL-' + token(4561))
    q['prerequisites'] = [prerequisite]
    root = project(tmp_path / 'model', [(p, before), (q, after)], [req])
    context = _read(root, '--step', after['id'])['context']
    assert context['prerequisites'] == [dict(owner_id=q['id'], **prerequisite)]
    readiness = context['progress']['readiness']
    assert not readiness['ready'] and not readiness['stored_completed']
    assert any(b['artifact_id'] == before['id'] and b['reason'] == 'not_completed'
               for b in readiness['blockers'])
    assert 'code_ref' in context['missing_links'] and not context['code_references']
    assert not context['progress']['git_status_evaluated']


def test_step_request_binding_and_published_result_contracts():
    registry = builtin_registry()
    description = describe_command(registry, 'plan.context')
    catalog = SchemaCatalog(registry)
    resource = catalog.get(description['request_schema']['$id'])
    variant, = description['variants']
    for options, schema in (
        ({'--step': '15.C', '--code-root': '.', '--plan': 'p'}, 'plan-step-context-v1'),
        ({'--input': 'in.json', '--work-dir': 'outside'}, 'plan-context-v1'),
        ({}, None), ({'--plan': 'p'}, None), ({'--step': '15.C', '--input': 'in.json'}, None),
        ({'--input': 'in.json', '--plan': 'p'}, None), ({'--input': 'in.json', '--code-root': '.'}, None),
        ({'--step': '15.C', '--work-dir': 'outside'}, None),
    ):
        request = CommandRequest('plan.context', options)
        document = request.as_dict()
        if schema is None:
            with pytest.raises(ModelError):
                resource.validate(document)
            with pytest.raises(CommandUsageError):
                registry.bind_request(request)
        else:
            resource.validate(document)
            command = registry.bind_request(request).command
            assert command.protocol.result_schema == schema
            assert command.protocol.work.continuation_supported == ('--input' in options)
        if schema == 'plan-step-context-v1':
            validate_builtin(document, variant['request_schema'])
            assert variant['result_schema'] == schema
        else:
            with pytest.raises(ModelError):
                validate_builtin(document, variant['request_schema'])
