"""21.h.W: independent checkbox counts, original source bytes and no Git."""
from copy import deepcopy
from specroad.graph.plan_progress import plan_progress
from specroad.query.plan_progress import read_plan_progress
from support.plan_graph import aid, carrier
from support.native_plan_authoring import setup, values
from support.read_only import inventory, no_write_attempts


def test_required_leaves_are_counted_once_without_parent_or_git_completion(tmp_path):
    setup(tmp_path, with_plan=False)
    carrier(tmp_path, 10, [{'n':1, 'entry_kind':'stage', 'implemented':True},
        {'n':2, 'level':3, 'implemented':True}, {'n':3, 'level':3},
        {'n':4, 'required':False, 'implemented':True}])
    before = inventory(tmp_path)
    with no_write_attempts():
        report = read_plan_progress(tmp_path, aid('IPLAN', 10))
    assert inventory(tmp_path) == before
    assert (report['total_required'], report['completed_required'], report['percent']) == (2, 1, 50)
    assert (report['total_optional'], report['completed_optional']) == (1, 1)
    assert report['required_ids'] == [aid('PENTRY', 2), aid('PENTRY', 3)]
    assert report['optional_ids'] == [aid('PENTRY', 4)]
    assert report['derived_completed'] is False and not report['git_status_evaluated']
    assert not report['approval_granted'] and not report['write_authorized']
    assert values(tmp_path)[aid('PENTRY', 1)]['implemented'] is True


def test_empty_heading_is_not_a_completed_work_item(tmp_path):
    setup(tmp_path, with_plan=False)
    carrier(tmp_path, 10, [{'n':1, 'entry_kind':'stage', 'implemented':True}])
    result = read_plan_progress(tmp_path, aid('PENTRY', 1))
    assert result['total_required'] == result['completed_required'] == 0
    assert result['percent'] is None and result['derived_completed'] is None
    assert result['reason'] == 'no_required_work' and result['stored_completed'] is True
    assert result['diagnostics'] == [{'code':'SRV203', 'artifact_id':aid('PENTRY', 1),
        'stored_completed':True, 'derived_completed':None}]


def test_pure_progress_does_not_rewrite_a_manually_contradictory_parent(tmp_path):
    setup(tmp_path, with_plan=False)
    carrier(tmp_path, 10, [{'n':1, 'entry_kind':'stage', 'implemented':True}, {'n':2, 'level':3}])
    rows = list(values(tmp_path).values()); before = deepcopy(rows)
    result = plan_progress(rows, aid('PENTRY', 1))
    assert rows == before
    assert result['stored_completed'] is True and result['derived_completed'] is False
    assert [d['code'] for d in result['diagnostics']] == ['SRV203']
    assert result['readiness']['ready'] is True


def test_plan_progress_raw_and_structured_commands_keep_the_project_unchanged(tmp_path):
    from specroad.cli.application import execute, execute_request
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    carrier(tmp_path, 10, [{'n':1, 'implemented':True}, {'n':2}])
    before = inventory(tmp_path)
    with no_write_attempts():
        raw = execute(['plan','progress',aid('IPLAN',10),'--format','json'],cwd=tmp_path).result
        structured = execute_request({'command_id':'plan.progress',
            'arguments':{'target':aid('IPLAN',10)}, 'options':{'--format':'json'}},cwd=tmp_path).result
    assert raw.exit_code == structured.exit_code == 0
    assert raw.project == structured.project
    assert raw.project['project_id'] == 'sample'
    assert raw.project['project_root'] == str(tmp_path.resolve())
    assert raw.result == structured.result
    report = raw.as_dict()['result']['observation']
    assert report['format_version'] == 'plan-progress-v1'
    assert report['percent'] == 50
    assert {item['target_id'] for item in report['entries']} == {
        aid('IPLAN', 10), aid('PENTRY', 1), aid('PENTRY', 2)}
    assert report['sources'] and report['readiness']['ready']
    assert inventory(tmp_path) == before
