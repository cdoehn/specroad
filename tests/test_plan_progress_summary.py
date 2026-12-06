"""Read the same plan through the compact and detailed public CLI contracts."""
from specroad.cli.application import dispatch_result
from support.native_plan_authoring import setup
from support.plan_graph import aid, carrier
from support.read_only import inventory, no_write_attempts


def progress(root, target, *, compact=False):
    args = ['plan', 'progress', target, '--format', 'json']
    if compact:
        args.append('--summary')
    return dispatch_result(args, cwd=root)


def test_partial_completion_has_the_same_required_counts_as_full_progress(tmp_path):
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    carrier(tmp_path, 10, [{'n': 1, 'implemented': True}, {'n': 2}, {'n': 3, 'required': False}])
    target = aid('IPLAN', 10)
    before = inventory(tmp_path)
    with no_write_attempts():
        full, brief = progress(tmp_path, target), progress(tmp_path, target, compact=True)
    assert full.exit_code == brief.exit_code == 0
    data = full.as_dict()['result']['observation']
    result = brief.as_dict()['result']
    assert result['format_version'] == 'plan-observation-command-v1'
    assert result['command_id'] == 'plan.progress'
    assert result['observation'] == {
        'format_version': 'plan-progress-summary-v1', 'validation_scope': data['validation_scope'],
        'target_id': target, 'completed_required': 1, 'total_required': 2, 'blockers': []}
    assert (data['completed_required'], data['total_required'], data['total_optional']) == (1, 2, 1)
    assert data['sources'] and data['entries'] and data['readiness']['blockers'] == []
    assert inventory(tmp_path) == before
