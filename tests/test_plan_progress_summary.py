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


def test_ready_and_blocked_entries_preserve_each_distinct_blocker(tmp_path):
    from support.plan_readiness import ref
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    carrier(tmp_path, 10, [
        {'n': 1},
        {'n': 2, 'implemented': True, 'prerequisites': [ref(20, 10, 1)]},
        {'n': 3, 'implemented': True, 'prerequisites': [ref(30, 10, 1)]},
        {'n': 4, 'entry_kind': 'stage'},
        {'n': 5, 'prerequisites': [ref(51, 10, 2), ref(52, 10, 3), ref(53, 10, 4)]},
    ])
    open_leaf = aid('PENTRY', 1)
    empty_stage = aid('PENTRY', 4)
    blockers = [(open_leaf, 'not_completed'), (empty_stage, 'no_required_work')]
    before = inventory(tmp_path)
    for target, counts, expected in [(open_leaf, (0, 1), []), (aid('PENTRY', 5), (0, 1), blockers),
                                     (aid('IPLAN', 10), (2, 4), blockers)]:
        with no_write_attempts():
            full, brief = progress(tmp_path, target), progress(tmp_path, target, compact=True)
        assert brief.exit_code == full.exit_code == 0
        detailed, compact = (value.as_dict()['result']['observation'] for value in (full, brief))
        assert compact['target_id'] == detailed['target_id'] == target
        assert (compact['completed_required'], compact['total_required']) == counts
        assert counts == (detailed['completed_required'], detailed['total_required'])
        witnesses = detailed['readiness']['blockers']
        assert sorted({(row['artifact_id'], row['reason']) for row in witnesses}) == expected
        assert compact['blockers'] == [dict(artifact_id=key, reason=why) for key, why in expected]
        if target == aid('PENTRY', 5):
            assert len({tuple(row['path']) for row in witnesses if row['artifact_id'] == open_leaf}) == 2
    assert inventory(tmp_path) == before


def test_unknown_target_keeps_the_native_error_in_both_projections(tmp_path):
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    carrier(tmp_path, 10, [{'n': 1}])
    target = aid('PENTRY', 99)
    with no_write_attempts():
        full, brief = progress(tmp_path, target), progress(tmp_path, target, compact=True)
    assert brief.exit_code == full.exit_code == 3
    assert brief.result is full.result is None
    assert not brief.complete and not full.complete
    assert brief.as_dict()['diagnostics'] == full.as_dict()['diagnostics']
    assert [item.rationale for item in brief.diagnostics] == ['plan_progress_target_missing']


def test_compact_cli_still_detects_replaced_plan_source(tmp_path, monkeypatch):
    from specroad.query import plan_progress as reader
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    path = tmp_path / carrier(tmp_path, 10, [{'n': 1}])
    evaluate = reader.plan_progress

    def change_after_count(*args, **kwargs):
        result = evaluate(*args, **kwargs)
        path.write_bytes(path.read_bytes() + b'Changed after evaluation.\n')
        return result

    monkeypatch.setattr(reader, 'plan_progress', change_after_count)
    result = progress(tmp_path, aid('IPLAN', 10), compact=True)
    assert result.exit_code == 6 and not result.complete and result.result is None
    assert [item.rationale for item in result.diagnostics] == ['plan_observation_source_changed']
