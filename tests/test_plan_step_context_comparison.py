"""One context and independent public reads of the same small native project."""
from hashlib import sha256

from specroad.cli.application import dispatch_result
from support.model import put
from support.native_plan_authoring import files
from support.plan_coverage import project
from support.plan_impact import scenario
from support.records import record_value
from test_plan_context import result
from test_plan_step_context import _read
from test_plan_step_context_sources import _fixture


def _single(root, *args):
    return result(dispatch_result([*args, '--format', 'json'], cwd=root))


def _two_plans(root):
    req, left, right, owner, direct, other, indirect = scenario()
    # Stale binding, without changing either stored checkbox or the revision.
    req['title'] = 'Revised requirement'
    project(root, [(owner, direct), (other, indirect)], [req, left, right],
            bundled=False, artifacts=[])
    return req, [left, right], [direct, indirect]


def test_progress_impact_and_trace_agree_on_direct_and_indirect_work(tmp_path):
    req, tasks, entries = _two_plans(tmp_path)
    before = files(tmp_path)
    impact = _single(tmp_path, 'plan', 'impact', req['id'])['observation']
    assert impact['plan_impact']['complete']
    affected = {row['entry_id']: row for row in impact['plan_impacts'] if row['entry_id']}
    trace = _single(tmp_path, 'trace', req['id'], '--direction', 'both', '--depth', '2')
    distances = {n['id']: n['distance'] for n in trace['nodes']}
    assert set(affected) == {e['id'] for e in entries}
    for distance, entry in enumerate(entries, start=1):
        target = entry['id']
        context = _read(tmp_path, '--step', target)['context']
        detailed = _single(tmp_path, 'plan', 'progress', target)['observation']
        brief = _single(tmp_path, 'plan', 'progress', target, '--summary')['observation']
        matched = context['progress']
        # The standalone reader adds its own project scope and source manifest.
        assert matched['validation_scope'] == 'supplied_plan_checkbox_progress'
        sources = [dict(path=item['path'], sha256=item['sha256']) for item in context['sources']]
        assert detailed == {**matched, 'sources': sources,
                            'validation_scope': 'current_project_plan_checkbox_progress'}
        for field in ('target_id', 'completed_required', 'total_required'):
            assert matched[field] == brief[field]
        assert matched['readiness']['blockers'] == brief['blockers'] == []
        row = affected[target]
        assert row['stored_completed'] is matched['stored_completed'] is entry['implemented']
        assert (context['plan_id'], context['entry_id']) == (row['plan_id'], row['entry_id'])
        # Impact also finds indirect work. Only a stale binding requires a binding review.
        assert row['review_needed']
        assert matched['review_needed'] == (distance == 1)
        binding, = context['requirements']
        assert row['new_binding'] == dict(requirement_id=binding['id'],
            requirement_revision=binding['revision'], requirement_context_sha256=binding['context_sha256'])
        assert distances[target] == distance == len(row['paths'][0]['edges'])
        nodes = {n['id']: n for n in context['nodes']}
        paths = nodes[req['id']]['paths']
        if distance == 1:
            assert any(p['source_id'] == target and p['type'] == 'plans' for p in paths)
        else:
            assert {p['source_id'] for p in paths} == {task['id'] for task in tasks}
            assert all(any(p['source_id'] == target and p['type'] == 'works_on'
                           for p in nodes[t['id']]['paths']) for t in tasks)
    assert files(tmp_path) == before


def test_context_preserves_all_selected_artifacts_relations_and_review_statuses(tmp_path):
    req, tasks, (direct, entry) = _two_plans(tmp_path)
    before = files(tmp_path)
    context = _read(tmp_path, '--step', entry['id'])['context']
    nodes = context['nodes']
    wanted = {entry['id'], entry['plan_id'], req['id'], *(task['id'] for task in tasks)}
    assert [n['id'] for n in nodes] == sorted(wanted)
    assert direct['id'] not in {p['source_id'] for n in nodes for p in n['paths']}
    assert context['groups']['task'] == sorted(t['id'] for t in tasks)
    assert context['groups']['requirement'] == [req['id']]
    assert set(context['missing_links']) == {'code_ref', 'verification', 'test', 'evidence',
                                             'risk', 'decision'}
    edges = set()
    for node in nodes:
        shown = _single(tmp_path, 'artifact', 'show', node['id'])
        assert node['artifact'] == shown['artifact']
        edges.update(r['relation_id'] for r in shown['outgoing'] if r['target'] in wanted)
    assert {p['relation_id'] for n in nodes for p in n['paths']} == edges
    response = dispatch_result(['relation', 'status', '--format', 'json'], cwd=tmp_path)
    assert response.complete and response.result, response.as_dict()
    status = response.as_dict()['result']['observation']
    assert status['exit_code'] == response.exit_code
    fields = ('source_id', 'relation_id', 'target_id', 'status', 'reason',
              'selected_review_id', 'matching_review_ids', 'historical_review_ids')
    expected = [{k: row[k] for k in fields} for row in status['relations']
                if row['relation_id'] in edges and row['status'] != 'current']
    assert expected and context['open_reviews'] == expected
    assert files(tmp_path) == before


def test_context_observes_the_same_checkout_as_code_ref_check(tmp_path):
    raw = b'pass\n'
    code = record_value('code_ref', file_sha256=sha256(raw).hexdigest())
    root, _, _, entry = _fixture(tmp_path, code)
    checkout = tmp_path / 'checkout'
    put(checkout, code['path'], raw)
    before = files(tmp_path)
    options = ['--code-root', str(checkout)]
    context = _read(root, '--step', entry['id'], *options)['context']
    observed, = context['code_references']
    checked = _single(root, 'code-ref', 'check', code['id'], *options)
    assert observed['id'] == code['id'] and observed['state'] == checked['state'] == 'current'
    assert observed['file_sha256'] == checked['file_sha256'] == sha256(raw).hexdigest()
    for key in ('reason', 'git_commit', 'diagnostics', 'new_position'):
        assert observed[key] == checked[key]
    assert files(tmp_path) == before
