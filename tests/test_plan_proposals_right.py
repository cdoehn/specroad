"""Joint-program guards, stale review and explicit force retain actual evidence."""
from copy import deepcopy
import json
import pytest
from specroad.changes import prepare_change_plan
from specroad.changes.plan_source_operation import prepare_operation, sources
from specroad.changes.plan_program import conditions
from specroad.changes.plan_candidates import prepare,rebuild
from specroad.model.canonical import canonical_json_bytes as jcs,canonical_json_sha256 as digest
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.proposals.check import check_proposal_project
from support.plan_proposals import setup,program,PlanProposalCase,snapshot
from support.plan_models import PLAN,ENTRY
from support.read_only import inventory


@pytest.mark.parametrize('change',['chain','result','precondition','extra-result'])
def test_resealed_joint_program_rejects_changed_native_bindings(tmp_path,change):
    model=setup(tmp_path/'project');supplied,_,_=program(model,repeat=True)
    data=supplied['change_plan'].data;data.pop('change_plan_sha256')
    if change=='chain':data['operations'][-1]=deepcopy(data['operations'][-2])
    elif change=='precondition':data['preconditions']=[]
    elif change=='extra-result':data['result_artifacts'].append(deepcopy(data['result_artifacts'][0]))
    else:
        row=next(r for r in data['result_artifacts'] if r['artifact']['id']==ENTRY)
        row['artifact']['title']='Forged final value';row['sha256']=digest(row['artifact'])
    before=inventory(tmp_path)
    with pytest.raises(ModelError):prepare_change_plan(data)
    assert inventory(tmp_path)==before


def test_two_native_edits_returning_to_original_keep_original_bytes_and_revision(tmp_path):
    model=setup(tmp_path/'project');time='2026-11-11T00:00:00Z';actor={'actor_type':'human','actor_id':'synthetic-author'}
    old=next(v for v in model.artifacts if v['id']==ENTRY)
    first=prepare_operation(model,dict(command_id='plan.entry.update',target=ENTRY,fields={'title':'Transient'}),actor=actor,planned_at=time)
    interim=rebuild(model,sources(first,'after'))
    second=prepare_operation(interim,dict(command_id='plan.entry.update',target=ENTRY,fields={'title':old['title']}),actor=actor,planned_at=time)
    result=prepare(model,[first,second],metadata_policy_version='change-metadata-v1',actor=actor,planned_at=time,preconditions=conditions([first,second]))
    assert result.target_model.source_files==model.source_files
    assert [c.data for c in result.candidates]==[old]
    assert result.candidates[0].disposition=='unchanged'


@pytest.mark.parametrize('change',['basis','quorum','revision'])
def test_stale_joint_approval_fails_without_product_write(tmp_path,change):
    case=PlanProposalCase(tmp_path/'project')
    args={}
    if change=='quorum':case.current_decisions=False
    elif change=='revision':args['expected_revision']=1
    else:
        path=artifact_path('implementation_plan',PLAN,'SR')
        (case.root/path).write_bytes((case.root/path).read_bytes()+b'\n')
    before=inventory(case.root)
    with pytest.raises(ModelError):case.apply(dry_run=True,**args)
    assert inventory(case.root)==before
    assert (case.root/case.original.path).read_bytes()==case.original.source_bytes


def test_force_joint_target_preserves_negative_review_findings_and_original_reviews(tmp_path):
    case=PlanProposalCase(tmp_path/'project',approve=False)
    old=case.original;before=old.data
    with pytest.raises(ModelError):case.apply(dry_run=True)
    result=case.apply(force=True,force_reason='Explicit synthetic operator choice',request_id='forced-joint')
    assert result['write_state']=='committed' and result['force']['requested'] is True
    assert result['force']['used'] and result['force']['overrides']
    assert result['approval_granted'] is False
    for path,raw in case.target.source_files.items():assert (case.root/path).read_bytes()==raw
    after=json.loads((case.root/old.path).read_bytes())
    assert after['reviews']==before['reviews'] and after['control_history']==before['control_history']
    assert after['proposal_status']=='applied'
    assert result['plan_impact']['mode']=='actual'
    assert result['plan_impact']['complete']
    assert result['plan_impact']['sources']['before']!=result['plan_impact']['sources']['after']


def test_same_joint_write_has_expected_preview_and_actual_postwrite_impact(tmp_path):
    from hashlib import sha256
    from specroad.authoring._inspection_snapshot import InspectionSnapshot
    case=PlanProposalCase(tmp_path/'project')
    before=inventory(case.root)
    original=InspectionSnapshot(case.root,None,include_archive_objects=True,include_plan_sources=True)
    preview=case.apply(dry_run=True)
    assert preview['plan_impact']['mode']=='expected' and inventory(case.root)==before
    assert preview['plan_impact']['complete'] and preview['plan_impact']['comparison_basis']
    actual=case.apply()
    published=InspectionSnapshot(case.root,None,include_archive_objects=True,include_plan_sources=True)
    assert actual['plan_impact']['mode']=='actual' and actual['plan_impact']['complete']
    assert actual['plan_impact']['comparison_basis']
    # Both reports bind the semantic graph. Only the completed writer also
    # reports its full physical-source inventory; these are different hashes.
    expected_inputs={side:digest(sorted(observation.model.artifacts,key=lambda value:value['id']))
        for side,observation in (('before',original),('after',published))}
    assert preview['plan_impact']['inputs']==actual['plan_impact']['inputs']==expected_inputs
    assert expected_inputs['before']!=expected_inputs['after']
    expected_sources={side:digest([dict(path=path,sha256=sha256(raw).hexdigest())
        for path,raw in sorted(observation.raw.items())])
        for side,observation in (('before',original),('after',published))}
    assert actual['plan_impact']['sources']==expected_sources
    assert expected_sources['before']!=expected_sources['after']
    assert actual['plan_impacts']==preview['plan_impacts']
    assert {(row['requirement_id'],row['plan_id'],row['entry_id']) for row in actual['plan_impacts']}=={
        (case.requirement['id'],PLAN,None),(case.requirement['id'],PLAN,ENTRY)}


@pytest.mark.parametrize('change',['foreign-id','ownership','duplicate-id','cycle','missing-reference'])
def test_invalid_joint_plan_stays_unpublishable(tmp_path,change):
    from specroad.proposals import prepare_proposal_for_model
    from specroad.proposals.context import specification_manifest
    from support.change_plans import document,result
    from test_proposal_basis import fields
    from support.plan_sources import token
    from support.plan_coverage import binding,requirement
    model=setup(tmp_path/'project');value=document([],[]);args=dict(actor=value['actor'],planned_at=value['planned_at'])
    fields_={'title':'Changed'}
    if change=='foreign-id':fields_['requirement_bindings']=[dict(binding(requirement(44),44),requirement_id='ZZ-REQ-'+token(44))]
    elif change=='ownership':fields_['parent_id']=ENTRY
    elif change=='duplicate-id':fields_['id']=PLAN
    elif change=='cycle':fields_['prerequisites']=[dict(plan_id=PLAN,entry_id=ENTRY,relation_id='REL-'+token(44))]
    else:fields_['requirement_bindings']=[binding(requirement(44),44)]
    before=inventory(tmp_path)
    try:
        op=prepare_operation(model,dict(command_id='plan.entry.update',target=ENTRY,fields=fields_),**args)
        value['operations']=[op];value['preconditions']=conditions([op])
        folded=prepare(model,[op],metadata_policy_version='change-metadata-v1',preconditions=value['preconditions'],**args)
        supplied=fields(model);value['base']=supplied['change_plan'].data['base']
        value['result_artifacts']=[result(c.data) for c in folded.candidates]
        value['expected_result']['model_root_sha256']=specification_manifest(folded.target_model).sha256
        supplied['change_plan']=prepare_change_plan(value)
        supplied['changes']=[dict(change_id='CHG-'+token(44),targets=[ENTRY],rationale='Explicit invalid input',requirement_or_issue_ids=[],sources=[],assumptions=[],confidence=None)]
        proposal=prepare_proposal_for_model(model,**supplied)
    except ModelError:
        assert inventory(tmp_path)==before
    else:
        from support.model import put
        put(tmp_path/'project',proposal.original.path,proposal.original.source_bytes)
        original=inventory(tmp_path)
        checked=check_proposal_project(tmp_path/'project',proposal.data['id'])
        assert checked.exit_code!=0 and not checked.result['passed']
        assert inventory(tmp_path)==original


def test_removed_identity_cannot_be_reintroduced_later_in_joint_program(tmp_path):
    from support.native_plan_authoring import new_entry_fields
    from specroad.changes.plan_program import compile_sources
    from support.plan_sources import token
    model=setup(tmp_path/'project');actor={'actor_type':'human','actor_id':'synthetic-author'};time='2026-11-11T00:00:00Z'
    first=prepare_operation(model,dict(command_id='plan.entry.remove',target=ENTRY),actor=actor,planned_at=time)
    interim=rebuild(model,sources(first,'after'))
    second=prepare_operation(interim,dict(command_id='plan.entry.add',target=PLAN,new_id=ENTRY,
        parent_relation_id='REL-'+token(835),fields=new_entry_fields()),actor=actor,planned_at=time)
    before=inventory(tmp_path)
    with pytest.raises(ModelError) as error:
        compile_sources([first,second],actor=actor,planned_at=time,id_prefix='SR')
    assert error.value.reason=='plan_identity_reserved' and inventory(tmp_path)==before


def test_approved_plan_content_changes_downgrade_once_with_final_audit(tmp_path):
    from support.plan_sources import block
    from specroad.storage.plan_markdown import parse_plan
    model=setup(tmp_path/'project');original={v['id']:v for v in model.artifacts}
    p,e=original[PLAN],original[ENTRY];e['maturity']='approved'
    raw=block('# ['+p['display_id']+'] '+p['title'],p,p['description'])+block(
        '## [ ] ['+e['display_id']+'] '+e['title'],e,e['description'])
    model=rebuild(model,(parse_plan(raw,path=artifact_path('implementation_plan',PLAN,'SR')),))
    _,target,_=program(model,mode='plan',repeat=True)
    final=next(v for v in target.artifacts if v['id']==ENTRY)
    assert final['maturity']=='proposed' and final['revision']==e['revision']+1
    assert final['created_at']==e['created_at'] and final['created_by']==e['created_by']
    assert final['title']=='Joint planned work' and final['description']=='Explicit second edit\n'
    assert final['updated_by']=={'actor_type':'human','actor_id':'synthetic-author'}


@pytest.mark.parametrize('force',[False,True])
def test_whole_plan_removal_is_published_without_retaining_deleted_carrier(tmp_path,force):
    from test_proposal_basis import fields
    from support.change_plans import document,result
    from specroad.proposals.context import specification_manifest
    from specroad.changes.plan_source_operation import explanation_targets
    from support.plan_sources import token
    def removal(model):
        supplied=fields(model);value=document([],[])
        common=dict(actor=value['actor'],planned_at=value['planned_at'])
        operation=prepare_operation(model,dict(command_id='plan.remove',target=PLAN,subtree=True),**common)
        value['operations']=[operation];value['preconditions']=conditions([operation])
        folded=prepare(model,[operation],metadata_policy_version='change-metadata-v1',preconditions=value['preconditions'],**common)
        value['base']=supplied['change_plan'].data['base']
        value['result_artifacts']=[result(c.data) for c in folded.candidates]
        value['expected_result']['model_root_sha256']=specification_manifest(folded.target_model).sha256
        supplied['change_plan']=prepare_change_plan(value)
        supplied['changes']=[dict(change_id='CHG-'+token(836),targets=explanation_targets(operation),
            rationale='Explicit whole-plan removal',requirement_or_issue_ids=[],sources=[],assumptions=[],confidence=None)]
        return supplied,folded.target_model,None
    case=PlanProposalCase(tmp_path/'project',plan_factory=removal)
    path=artifact_path('implementation_plan',PLAN,'SR');assert (case.root/path).is_file()
    result=case.apply(force=force)
    assert result['completion']['commit_completed'] and not (case.root/path).exists()
    for retained,raw in case.target.source_files.items():assert (case.root/retained).read_bytes()==raw
    assert result['plan_impact']['mode']=='actual' and result['plan_impact']['complete']
    assert not result['approval_granted']
    if not force:assert result['audit']['removed_ids']==sorted([PLAN,ENTRY])
