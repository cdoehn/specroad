"""21.v.R: public adapters, original bytes and small complete native projects."""
from copy import deepcopy
import json
from hashlib import sha256
import pytest
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli.result_schemas import validate_result_document
from specroad.changes import PublicationAuthority
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.acceptance_cli import project, example, READERS, PROPOSALS
from support.read_only import inventory, no_write_attempts
from support.domain import domain_value
from support.model import put


def call(request, root, *, authority=None):
    return execute_request(request, cwd=root, context_builder=InvocationContextBuilder(
        publication_authority=authority)).result


@pytest.mark.parametrize('name', READERS)
def test_registered_readers_observe_native_results_without_writes(tmp_path, name):
    root = tmp_path/'project'
    command = builtin_registry().resolve(name)
    request = example(root, command)
    before = inventory(root)
    with no_write_attempts(): result = call(request, root)
    expected = 3 if name == 'release.readiness' else 0
    assert result.exit_code == expected, result.as_dict()
    document = result.as_dict()
    validate_result_document(command.protocol.result_schema, document['result'])
    value = document['result']
    if name == 'release.readiness':
        assert value['format_version'] == command.protocol.result_schema == 'release-readiness-v2'
        assert len(value['gates']) == 8 and value['ready'] is False
        assert not value['approval_granted']
    elif name.startswith('baseline.'):
        observed = value['observation']
        if name == 'baseline.compare': assert observed['changed'] is False
        else: assert observed['integrity']['snapshot_integrity_verified']
    elif name == 'proposal.show':
        assert value['proposal']['proposal_status'] == 'draft'
        assert value['history']['current_approval'] is False
    elif name == 'lint':
        assert value['checks_complete'] and value['checked_ids']
        assert not value['optional_analyzers_started']
    assert inventory(root) == before


@pytest.mark.parametrize('name', PROPOSALS)
def test_proposal_authoring_dry_run_uses_ordered_native_change_plan(tmp_path, name):
    root=tmp_path/'project'
    request=example(root, builtin_registry().resolve(name))
    before=inventory(root)
    with no_write_attempts(): result=call(request, root)
    assert result.exit_code == 0, result.as_dict()
    validate_result_document('proposal-authoring-v1', result.as_dict()['result'])
    value=result.as_dict()['result']; proposal=value['proposal']
    assert value['approval_granted'] is False and not value['review_validity']['current_approval']
    assert proposal['proposal_status'] == 'draft'
    assert len(proposal['changes']) == len(proposal['change_plan']['operations'])
    expected={'proposal.create':0,'proposal.change.add':1,'proposal.change.add-batch':1,'proposal.change.update':1,
              'proposal.change.remove':0,'proposal.change.move':1}[name]
    assert len(proposal['changes']) == expected
    assert inventory(root)==before


def test_create_publishes_original_receipt_and_replays_without_allocating_again(tmp_path):
    root=tmp_path/'project'; project(root)
    request=dict(command_id='proposal.create', options={'--project':str(root),
        '--actor-type':'human','--actor-id':'owned-cli-author','--request-id':'create-once',
        '--title':'Explicit change', '--rationale':'A requested native draft'})
    authority=PublicationAuthority('owned-cli-host','1',lambda check: True)
    first=call(request,root,authority=authority)
    assert first.exit_code==0,first.as_dict()
    value=first.as_dict()['result']; original=value['proposal']
    raw=(root/artifact_path('proposal',original['id'],'SR')).read_bytes()
    assert json.loads(raw)==original and original['revision']==1
    assert value['outcome']['completion']['current_target_verified']
    before=inventory(root)
    with no_write_attempts(): repeated=call(request,root,authority=authority)
    assert repeated.exit_code==0 and repeated.as_dict()['result']['proposal']==original
    assert repeated.as_dict()['result']['outcome']['replayed']
    assert inventory(root)==before
    conflict=deepcopy(request);conflict['options']['--title']='Another intent'
    with no_write_attempts(): denied=call(conflict,root,authority=authority)
    assert denied.exit_code==6 and inventory(root)==before


@pytest.mark.parametrize('name',PROPOSALS)
def test_proposal_commands_cannot_supply_their_own_host_authority(tmp_path,name):
    root=tmp_path/'project'; request=example(root,builtin_registry().resolve(name))
    request['options'].pop('--dry-run',None)
    request['publication_authority']={'approved':True}
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code in (2,7) and inventory(root)==before


def test_format_check_and_publication_keep_semantic_root_and_immutable_originals(tmp_path):
    root=tmp_path/'project'; model=project(root)
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    path=root/artifact_path('goal',goal['id'],'SR')
    path.write_text(json.dumps(goal,indent=3)+'\n')
    before=inventory(root)
    with no_write_attempts(): checked=execute(['format','--check','--fail-on-change','--project',str(root)],cwd=root).result
    assert checked.exit_code==1,checked.as_dict()
    assert artifact_path('goal',goal['id'],'SR') in checked.as_dict()['result']['changed_paths']
    assert inventory(root)==before
    request=dict(command_id='format',options={'--project':str(root),'--actor-type':'human',
        '--actor-id':'formatter','--request-id':'format-once'})
    written=call(request,root,authority=PublicationAuthority('owned-cli-host','1',lambda check: True))
    assert written.exit_code==0,written.as_dict()
    from specroad.authoring._inspection_snapshot import InspectionSnapshot
    from specroad.changes.target_model import _default_scope
    from specroad.model.representation import normal_json_bytes
    current=InspectionSnapshot(root,None).model
    assert current.manifest(current.artifacts,_default_scope()).sha256==model.manifest(model.artifacts,_default_scope()).sha256
    assert (root/'specroad.json').read_bytes()==normal_json_bytes(model.configuration_bytes)
    assert written.as_dict()['result']['outcome']['completion']['current_target_verified']
    assert json.loads(path.read_bytes())==goal
    assert path.read_bytes()==(json.dumps(goal, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()
    with no_write_attempts(): after=execute(['format','--check','--fail-on-change','--project',str(root)],cwd=root).result
    assert after.exit_code==0 and after.as_dict()['result']['changed_paths']==[]


def test_validate_accepts_multiple_explicit_ids_and_configuration(tmp_path):
    root=tmp_path/'project'; model=project(root, artifacts=[domain_value('goal'), domain_value('need')])
    ids=sorted(a['id'] for a in model.artifacts)
    assert len(ids)>=2
    before=inventory(root)
    with no_write_attempts(): result=execute(['validate',*ids,'--format','sarif','--project',str(root)],cwd=root).result
    assert result.exit_code==0,result.as_dict()
    assert inventory(root)==before


@pytest.mark.parametrize('name',['validate','lint'])
def test_changed_only_uses_pinned_git_bytes_and_keeps_empty_selection(tmp_path,name):
    from support.git_objects import GitFixture
    root=tmp_path/'project'; git=GitFixture(root); model=project(root)
    commit=git.commit(dict(model.source_files))
    before=inventory(root)
    argv=[name,'--changed-only','--against',commit,'--project',str(root),'--format','json']
    with no_write_attempts(allow_subprocess=True): unchanged=execute(argv,cwd=root).result
    assert unchanged.exit_code==0,unchanged.as_dict()
    assert unchanged.as_dict()['summary' if name == 'validate' else 'result']['changed_selection']['changed_ids']==[]
    assert inventory(root)==before
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    goal['statement']='Different, explicitly changed native statement.'
    put(root,artifact_path('goal',goal['id'],'SR'),jcs(goal))
    before=inventory(root)
    with no_write_attempts(allow_subprocess=True): changed=execute(argv,cwd=root).result
    assert changed.exit_code==0,changed.as_dict()
    assert changed.as_dict()['summary' if name == 'validate' else 'result']['changed_selection']['changed_ids']==[goal['id']]
    assert inventory(root)==before


@pytest.mark.parametrize('name',['validate','lint'])
@pytest.mark.parametrize('options',[['--changed-only'],['--against','HEAD']])
def test_changed_selection_rejects_half_a_binding(tmp_path,name,options):
    root=tmp_path/'project';project(root);before=inventory(root)
    with no_write_attempts(): result=execute([name,*options,'--project',str(root)],cwd=root).result
    assert result.exit_code==2 and inventory(root)==before


def test_lint_approved_placeholder_observes_only_explicit_prose_fields(tmp_path):
    goal=domain_value('goal',maturity='approved',statement='TBD',success_criterion='A measurable result.',
        extensions={'example.original':{'text':'FIXME'}})
    root=tmp_path/'project';project(root,artifacts=[goal]);before=inventory(root)
    with no_write_attempts(): result=execute(['lint','--format','sarif','--project',str(root)],cwd=root).result
    assert result.exit_code==1,result.as_dict()
    findings=result.as_dict()['result']['native_findings']
    placeholders=[f for f in findings if f['code']=='SRV033']
    assert [(f['pointer'],f['literal']) for f in placeholders]==[('/statement','TBD')]
    assert inventory(root)==before


def test_bad_verification_descriptor_never_becomes_a_coverage_success(tmp_path):
    root=tmp_path/'project';project(root)
    put(root,'evaluation.json',b'{"format_version":"invented","success":true}')
    before=inventory(root)
    with no_write_attempts(): result=execute(['coverage','--evaluation',str(root/'evaluation.json'),
        '--project',str(root)],cwd=root).result
    assert result.exit_code==3,result.as_dict()
    assert inventory(root)==before


@pytest.mark.parametrize('command',['proposal.validate','proposal.check'])
def test_proposal_validation_admits_sarif_and_preserves_original(tmp_path,command,monkeypatch):
    from support.proposal_validation import validation_project
    root=tmp_path/'project';_,original=validation_project(root)
    before=inventory(root)
    from contextlib import nullcontext
    import tempfile
    workspace = tmp_path/'isolated-check'; workspace.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(workspace))
    # Check materializes an isolated native target; validate is purely in memory.
    with (nullcontext() if command == 'proposal.check' else no_write_attempts()):
        result=execute([*command.split('.'),original.binding.proposal_id,
            '--format','sarif','--project',str(root)],cwd=root).result
    assert list(workspace.iterdir()) == []
    assert result.exit_code==0,result.as_dict()
    assert inventory(root)==before


def test_proposal_wrong_base_scope_is_usage_error_without_publication(tmp_path):
    from support.targets import SCOPE
    root=tmp_path/'project';request=example(root,builtin_registry().resolve('proposal.create'))
    put(root,'scope.json',jcs(SCOPE))
    request['options']['--base-scope']=str(root/'scope.json')
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==2,result.as_dict()
    assert inventory(root)==before


def test_format_dry_run_on_normal_bytes_has_no_change_policy_failure(tmp_path):
    root=tmp_path/'project';project(root)
    request=dict(command_id='format',options={'--project':str(root),
        '--actor-type':'human','--actor-id':'normalizer'})
    written=call(request,root,authority=PublicationAuthority('owned-cli-host','1',lambda check:True))
    assert written.exit_code==0,written.as_dict()
    request['options'].update({'--dry-run':True,'--fail-on-change':True})
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    assert not result.as_dict()['result']['outcome']['would_change']
    assert inventory(root)==before


def test_proposal_change_publication_preserves_inner_target_and_conflict_boundary(tmp_path):
    root=tmp_path/'project';request=example(root,builtin_registry().resolve('proposal.change.add'))
    request['options'].pop('--dry-run')
    request['options']['--request-id']='change-once'
    authority=PublicationAuthority('owned-cli-host','1',lambda check:True)
    result=call(request,root,authority=authority)
    assert result.exit_code==0,result.as_dict()
    value=result.as_dict()['result'];record=value['proposal']
    assert record['revision']==2 and record['content_revision']==2
    assert len(record['changes'])==len(record['change_plan']['operations'])==1
    assert value['outcome']['completion']['current_target_verified']
    before=inventory(root)
    with no_write_attempts(): repeated=call(request,root,authority=authority)
    assert repeated.exit_code==0,repeated.as_dict()
    assert repeated.as_dict()['result']['outcome']['replayed']
    assert repeated.as_dict()['result']['proposal']==record and inventory(root)==before
    changed=deepcopy(request);changed['options']['--request-id']='another-edit'
    with no_write_attempts(): conflict=call(changed,root,authority=authority)
    assert conflict.exit_code==6,conflict.as_dict()
    assert inventory(root)==before


def test_unchanged_inner_edit_still_reports_the_new_proposal_draft(tmp_path):
    root=tmp_path/'project';model=project(root)
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    fields=dict(title='Inspect unchanged intent',rationale='An explicit reviewable draft',changes=[dict(
        rationale='Keep the stated value',requirement_or_issue_ids=[],sources=[],assumptions=[],confidence=None)])
    put(root,'proposal-input.json',jcs(fields))
    request=dict(command_id='artifact.update',arguments={'target':goal['id']},options={
        '--project':str(root),'--actor-type':'human','--actor-id':'owned-cli-author',
        '--set':['/statement='+json.dumps(goal['statement'])],'--expected-revision':'1',
        '--dry-run':True,'--fail-on-change':True,'--as-proposal':True,
        '--proposal-input':str(root/'proposal-input.json')})
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==1,result.as_dict()
    outcome=result.as_dict()['result']['outcome']
    assert outcome['would_change'] and outcome['publication_kind']=='proposal_draft'
    assert outcome['proposal']['proposal_status']=='draft' and not outcome['approval_granted']
    assert inventory(root)==before


@pytest.mark.parametrize('name', ('format', 'proposal.create', 'import.apply'))
def test_force_dry_run_retains_the_actual_change_policy_override(tmp_path, name):
    root=tmp_path/'project'
    if name == 'format':
        project(root)
        request=dict(command_id='format',options={'--project':str(root),
            '--actor-type':'human','--actor-id':'normalizer'})
    else:
        request=example(root,builtin_registry().resolve(name))
    request['options'].update({'--dry-run':True,'--fail-on-change':True,'--force':True})
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    document=result.as_dict();value=document['result']
    if name == 'format': value=value['outcome']
    overrides=[v for v in value['force']['overrides'] if v['gate_id']=='schema:fail_on_change']
    assert len(overrides)==1 and overrides[0]['original_decision']=='denied'
    assert overrides[0]['observed_binding']['would_change'] is True
    assert overrides[0]['observed_binding']['plan_sha256']==value['plan_sha256']
    assert overrides[0]['observed_binding']['operations_sha256']==value['operations_sha256']
    assert value['audit']['force']==value['force'] and value['status']=='forced'
    assert value['dry_run'] and value['write_state']=='not_committed' and value['completion'] is None
    validate_result_document(builtin_registry().resolve(name).protocol.result_schema,document['result'])
    assert inventory(root)==before


def test_force_format_dry_run_does_not_invent_a_noop_policy_failure(tmp_path):
    root=tmp_path/'project';project(root)
    request=dict(command_id='format',options={'--project':str(root),
        '--actor-type':'human','--actor-id':'normalizer'})
    written=call(request,root,authority=PublicationAuthority('owned-cli-host','1',lambda check:True))
    assert written.exit_code==0,written.as_dict()
    request['options'].update({'--dry-run':True,'--fail-on-change':True,'--force':True})
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    value=result.as_dict()['result']['outcome']
    assert not any(v['gate_id']=='schema:fail_on_change' for v in value['force']['overrides'])
    assert not value['audit']['plan']['operations'] and inventory(root)==before


def test_validate_checks_native_document_roles_without_writes(tmp_path):
    from support.records import record_value
    root=tmp_path/'project'
    project(root,artifacts=[domain_value('goal'),record_value('document'),
        record_value('document',id='SR-DOC-'+'1'*26)])
    before=inventory(root)
    with no_write_attempts(): result=execute(['validate','--project',str(root)],cwd=root).result
    # A complete semantic check with a finding is the CLI policy failure (1),
    # not a parsing/schema failure (3) or an unavailable service (5).
    assert result.exit_code==1,result.as_dict()
    value=result.as_dict()
    assert value['status']=='failed' and value['summary']['complete'] is True
    assessment=value['result']
    assert assessment['status']=='failed' and assessment['checks_complete'] is True
    assert not assessment['approval_granted'] and not assessment['write_authorized']
    stages={stage['stage']:stage for stage in assessment['source_report']['stages']}
    assert {name for name,stage in stages.items() if stage['status']=='failed'}=={'document_model'}
    assert not any(stage['status'] in ('blocked','unavailable') for stage in stages.values())
    roles=stages['document_model']
    assert roles['checked_ids']==['SR-DOC-'+'0'*26,'SR-DOC-'+'1'*26]
    assert [(d['reason'],d['pointer'],d['severity']) for d in roles['diagnostics']]==[
        ('document_primary_multiple','/document_role','error')]
    assert [(d['code'],d['rationale']) for d in value['diagnostics']]==[
        ('MODEL_VALIDATION','document_primary_multiple')]
    assert inventory(root)==before


def test_validate_rechecks_original_bytes_after_native_specialists(tmp_path,monkeypatch):
    from specroad.bundles import partial_validation
    root=tmp_path/'project';model=project(root)
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    path=root/artifact_path('goal',goal['id'],'SR')
    original=partial_validation.validate_model
    calls=[]
    def raced(*args,**kwargs):
        report=original(*args,**kwargs)
        calls.append(report.complete)
        goal['statement']='Changed after the actual native validation.'
        path.write_bytes(jcs(goal))
        return report
    monkeypatch.setattr(partial_validation,'validate_model',raced)
    result=execute(['validate','--project',str(root)],cwd=root).result
    assert calls==[True]
    assert result.exit_code==6,result.as_dict()
    assert not list((root/'.specroad/receipts').rglob('committed.json'))


@pytest.mark.parametrize('variant',['third_representation','semantic_change'])
def test_format_history_accepts_only_original_or_exact_prepared_normalization(tmp_path,variant):
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.model.errors import ModelError
    from specroad.model.representation import normal_json_bytes
    root=tmp_path/'project';model=project(root)
    sources=AuthoringSources(root)
    target=normal_json_bytes(model.configuration_bytes)
    assert target!=model.configuration_bytes
    # The same history guard is required on both sides of the actual writer.
    sources.verify_history(normalized_configuration=target)
    put(root,'specroad.json',target)
    sources.verify_history(normalized_configuration=target)
    if variant=='third_representation':
        replacement=target+b'\n'
        assert normal_json_bytes(replacement)==target
    else:
        changed=json.loads(target);changed['project_name']='Different semantics'
        replacement=normal_json_bytes(jcs(changed))
        assert normal_json_bytes(replacement)!=target
    put(root,'specroad.json',replacement)
    before=inventory(root)
    with no_write_attempts(),pytest.raises(ModelError):
        sources.verify_history(normalized_configuration=target)
    assert inventory(root)==before


def test_validate_empty_selection_and_live_source_service_keep_their_boundaries(tmp_path):
    from support.git_objects import GitFixture
    from support.records import record_value
    from specroad.qualification.services import QualificationServices
    root=tmp_path/'project';git=GitFixture(root)
    raw=b'Actual source bytes'
    source=record_value('source',content_sha256=sha256(raw).hexdigest())
    model=project(root,artifacts=[source])
    commit=git.commit(dict(model.source_files));before=inventory(root)
    with no_write_attempts(allow_subprocess=True):
        empty=execute(['validate','--changed-only','--against',commit,'--project',str(root)],cwd=root).result
    assert empty.exit_code==0,empty.as_dict()
    assert empty.as_dict()['summary']['changed_selection']['changed_ids']==[]
    request=dict(command_id='validate',options={'--project':str(root)})
    with no_write_attempts(): missing=call(request,root)
    assert missing.exit_code==5,missing.as_dict()
    assert any(d.code=='VALIDATION_UNAVAILABLE' for d in missing.diagnostics)
    responses=[raw,b'Changed actual external bytes'];calls=[]
    def provider(snapshot,record):
        calls.append(record.data['id'])
        return responses.pop(0)
    context=InvocationContextBuilder(restore_services=QualificationServices(source_content=provider))
    with no_write_attempts():
        valid=execute_request(request,cwd=root,context_builder=context).result
        stale=execute_request(request,cwd=root,context_builder=context).result
    assert valid.exit_code==0,valid.as_dict()
    assert stale.exit_code==6,stale.as_dict()
    assert calls==[source['id'],source['id']] and not responses
    assert inventory(root)==before
