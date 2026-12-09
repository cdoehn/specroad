"""Bound failures, source observations and isolated AI proposals on small fixtures."""
from hashlib import sha256
import pytest
from specroad.authoring.code_inputs import CodeInputs
from specroad.changes.request_ids import AuthoringError
from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.security import ProjectBoundary
from support.linked_authoring import linked_project
from support.model import put
from support.native_plan_authoring import ALLOW, files, proposal_input
from support.scenario_authoring import run_as_author
from test_linked_authoring import check, goal, read_artifact


def test_stale_selection_needs_reviewed_bytes_range_and_current_revision(tmp_path):
    root = linked_project(tmp_path/'p')
    put(root,'input.txt',b'x\nkeep\n')
    result = run_as_author(root,['code-ref','capture','input.txt','--start-line','2','--end-line','2','--summary'])
    assert result.exit_code == 0, result.as_dict()
    target, = result.result['outcome']['created_artifacts']
    put(root,'other.txt',b'v1')
    second = run_as_author(root,['code-ref','capture','other.txt','--summary'])
    assert second.exit_code == 0, second.as_dict()
    raw = b'keep\nother\nkeep\n'
    put(root,'input.txt',raw)
    state = check(root,target)
    assert (state['state'],state['reason']) == ('stale','selection_ambiguous')
    before = files(root)
    cmd = ['code-ref','refresh',target,'--expected-revision','1']
    assert run_as_author(root,cmd).exit_code == 6
    args = ['--start-line','3','--end-line','3','--accept-file-sha256']
    assert run_as_author(root,[*cmd,*args,'0'*64]).exit_code == 6
    assert run_as_author(root,[*cmd[:-1],'2',*args,state['file_sha256']]).exit_code == 6
    assert files(root) == before
    put(root,'other.txt',b'v2')
    unrelated_stale = files(root)
    blocked = run_as_author(root,[*cmd,*args,state['file_sha256']])
    assert blocked.details['diagnostic']['reason'] == 'restore_code_reference_not_current'
    assert files(root) == unrelated_stale
    put(root,'other.txt',b'v1')
    result = run_as_author(root, [*cmd,*args,state['file_sha256']])
    assert result.exit_code == 0, result.as_dict()
    assert read_artifact(root,'code_ref',target)['start_line'] == 3
    from specroad.authoring.plans import _operations
    from specroad.cli.results import thaw
    update, = thaw(result.result['outcome']['audit']['operations'])
    assert _operations('code-ref.refresh', [update]) == [update]
    unrelated = dict(op='replace',path='/title',value='Another operation')
    with pytest.raises(AuthoringError, match='authoring_command_operation_mismatch'):
        _operations('code-ref.refresh', [{**update,'patch':[*update['patch'],unrelated]}])
    (root/'input.txt').unlink()
    assert check(root,target)['state'] == 'missing'
    before = files(root)
    assert run_as_author(root,[*cmd[:-1],'2']).exit_code == 6 and files(root) == before


def test_source_recheck_detects_changed_bytes_even_with_same_file_length(tmp_path):
    put(tmp_path,'f',b'one')
    inputs = CodeInputs(ProjectBoundary(tmp_path))
    inputs.bind('f',sha256(b'one').hexdigest())
    inputs.verify()
    put(tmp_path,'f',b'two')
    with pytest.raises(AuthoringError) as changed:
        inputs.verify()
    assert changed.value.exit_code == 6


def test_pinned_file_uses_git_bytes_and_survives_working_file_removal(tmp_path):
    from support.git_objects import GitFixture
    git = GitFixture(tmp_path/'p')
    committed = b'\x00' + b'opaque'
    oid = git.commit({'binary.dat':committed})
    root = linked_project(git.root)
    put(root,'binary.dat',b'working copy')
    result = run_as_author(root,['code-ref','capture','binary.dat','--git-commit',oid,'--summary'])
    assert result.exit_code == 0, result.as_dict()
    target, = result.result['outcome']['created_artifacts']
    (root/'binary.dat').unlink()
    state = check(root,target)
    assert state['state'] == 'current' and state['file_sha256'] == sha256(committed).hexdigest()
    value = read_artifact(root,'code_ref',target)
    assert state['git_commit'] == value['git_commit'] == oid and len(value['git_blob']) == 40


def test_late_unknown_alias_rolls_back_and_names_the_row(tmp_path):
    root = linked_project(tmp_path/'p')
    invalid = dict(command_id='relation.add',source='@one',target='@missing',type='supersedes')
    for invalid_target in ('@missing', {'id': 'unexpected object'}):
        invalid['target'] = invalid_target
        put(root,'ops.json',jcs({'operations':[goal('One','one'),invalid]}))
        before = files(root)
        result = run_as_author(root,['change','batch','--input','ops.json'])
        assert result.exit_code == 2, result.as_dict()
        assert result.details['diagnostic']['pointer'] == '/operations/1/target'
        assert files(root) == before


def test_ai_batch_summary_and_replay_bind_one_isolated_draft(tmp_path):
    root = linked_project(tmp_path/'p')
    caller = tmp_path / 'caller'
    rows = [goal('One','one'),goal('@one','two'),
            dict(command_id='relation.add',source='@one',type='supersedes',target='@two')]
    put(caller,'ops.json',jcs({'operations':rows}))
    put(caller,'explain.json',jcs(proposal_input()))
    cmd = ['change','batch','--project',str(root),'--input','ops.json','--actor-type','ai','--actor-id','writer',
           '--request-id','batch-ai','--summary','--format','json']
    host = InvocationContextBuilder(publication_authority=ALLOW)
    before = files(root)
    assert execute(cmd,cwd=caller,context_builder=host).result.exit_code == 7
    assert files(root) == before
    args = [*cmd,'--as-proposal','--proposal-input','explain.json']
    result = execute(args,cwd=caller,context_builder=host).result
    assert result.exit_code == 0, result.as_dict()
    summary = result.result['outcome']
    assert summary['operation_count'] == 3 and not summary['approval_granted']
    draft = read_artifact(root,'proposal',summary['proposal_id'])
    first, second, relation = draft['change_plan']['operations']
    assert dict(summary['aliases']) == {'one':first['artifact']['id'],'two':second['artifact']['id']}
    assert relation['source'] == summary['aliases']['one'] and relation['relation']['target'] == summary['aliases']['two']
    assert second['artifact']['title'] == '@one' and draft['proposal_status'] == 'draft'
    assert all(not (root/'spec/goals'/ (identity+'.json')).exists() for identity in summary['created_artifacts'])
    after = files(root)
    replay = execute(args,cwd=caller,context_builder=host).result
    assert replay.exit_code == 0 and replay.result['outcome']['replayed']
    assert dict(replay.result['outcome']['aliases']) == dict(summary['aliases']) and files(root) == after


def test_unique_relocation_proposal_checks_the_current_target_without_publishing_it(tmp_path):
    root = linked_project(tmp_path/'p')
    put(root, 'sample.py', b'first\nkept\n')
    capture = run_as_author(root, ['code-ref','capture','sample.py','--start-line','2','--end-line','2','--summary'])
    assert capture.exit_code == 0, capture.as_dict()
    target, = capture.result['outcome']['created_artifacts']
    put(root, 'sample.py', b'prefix\nfirst\nkept\n')
    put(tmp_path, 'explain.json', jcs(proposal_input()))
    host = InvocationContextBuilder(publication_authority=ALLOW)
    draft = execute(['code-ref','refresh',target,'--expected-revision','1','--as-proposal',
                     '--proposal-input','explain.json','--actor-type','ai','--actor-id','writer',
                     '--request-id','relocation','--project',str(root),'--summary','--format','json'],
                    cwd=tmp_path, context_builder=host).result
    assert draft.exit_code == 0, draft.as_dict()
    assert check(root,target)['state'] == 'relocated'
    plan_id = draft.result['outcome']['proposal_id']
    args = ['proposal','check',plan_id,'--format','json']
    checked = execute(args,cwd=root).result
    assert checked.exit_code == 0 and checked.result['passed'], checked.as_dict()
    put(root, 'sample.py', b'prefix\nextra\nfirst\nkept\n')
    changed = execute(args,cwd=root).result
    assert changed.exit_code != 0 and not changed.result['passed']
    assert read_artifact(root,'code_ref',target)['revision'] == 1
