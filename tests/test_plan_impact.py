"""Independent complete impact/selection and real native write oracles."""
from copy import deepcopy
import pytest
from specroad.graph.plan_impact import plan_impacts
from specroad.query.plan_impact import read_plan_impacts
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.model.errors import ModelError
from support.plan_impact import scenario, native
from support.native_plan_authoring import call, values, files, ACTOR, ALLOW


def test_two_plans_all_places_including_completed_commit_and_indirect_tasks():
    before=scenario();after=deepcopy(before);after[0]['title']='Changed'
    result=plan_impacts(after,before=before,mode='expected')
    req,t,u,p,a,q,b=before
    assert result['plan_impact']['complete'] and result['plan_impact']['mode']=='expected'
    rows=result['plan_impacts']
    assert {(r['plan_id'],r['entry_id']) for r in rows} == {(p['id'],None),(p['id'],a['id']),(q['id'],None),(q['id'],b['id'])}
    direct=next(r for r in rows if r['entry_id']==a['id'])
    indirect=next(r for r in rows if r['entry_id']==b['id'])
    assert direct['stored_completed'] is True and indirect['stored_completed'] is False
    assert len(direct['paths'][0]['edges'])==1 and len(indirect['paths'][0]['edges'])==2
    assert direct['old_bindings'][0]['requirement_revision']==direct['new_binding']['requirement_revision']
    assert direct['old_bindings'][0]['requirement_context_sha256']!=direct['new_binding']['requirement_context_sha256']
    assert all(r['review_needed'] for r in rows)
    assert before[1:]==after[1:]


def test_current_bindings_empty_and_manual_hash_change_is_observed_without_writes(tmp_path):
    root,data,old=native(tmp_path/'project',stale=False);req,t,u,p,a,q,b=data
    assert read_plan_impacts(root,p['id'])['plan_impacts']==[]
    path=root/artifact_path('requirement',req['id'],'SR')
    req['title']='External changed bytes';path.write_bytes(jcs(req));before=files(root)
    result=read_plan_impacts(root,p['id'])
    assert result['plan_impact']['mode']=='observed' and not result['plan_impact']['comparison_basis']
    assert {r['entry_id'] for r in result['plan_impacts']}=={None,a['id']}
    assert all('requirement_binding_stale' in r['reasons'] for r in result['plan_impacts'])
    assert files(root)==before


def test_rebind_selected_entry_changes_only_binding_and_audit_then_noop(tmp_path):
    root,data,original=native(tmp_path/'project');req,t,u,p,a,q,b=data
    before=files(root);old=values(root)
    fields={'binding_ids':[a['requirement_bindings'][0]['relation_id']],'reason':'Reviewed explicit binding'}
    preview=call(root,'plan.rebind',target=a['id'],fields=fields,dry_run=True,authority=None)
    assert files(root)==before and preview['plan_impact']['mode']=='expected'
    result=call(root,'plan.rebind',target=a['id'],fields=fields,request_id='selected-rebind')
    now=values(root)
    assert result['write_state']=='committed' and result['plan_impact']['mode']=='actual'
    assert result['plan_impact']['complete'] and result['audit']['rebindings'][0]['reason']==fields['reason']
    assert result['audit']['rebindings'][0]['old_binding']['requirement_context_sha256']!=result['audit']['rebindings'][0]['new_binding']['requirement_context_sha256']
    assert now[a['id']]['implemented'] is True
    changed={k for k in old[a['id']] if old[a['id']][k]!=now[a['id']][k]}
    assert changed <= {'requirement_bindings','revision','updated_by','updated_at'}
    assert all(now[i]==v for i,v in old.items() if i!=a['id'])
    assert b['id'] in now and now[t['id']]==t and now[u['id']]==u
    after=files(root)
    noop=call(root,'plan.rebind',target=a['id'],fields=fields,request_id='rebind-noop')
    assert noop['no_change'] and files(root)==after
    assert any(r['review_needed'] for r in read_plan_impacts(root,p['id'])['plan_impacts']) # unselected claim


def test_rebind_claim_is_independent_of_entry_binding(tmp_path):
    root,data,old=native(tmp_path/'project');req,t,u,p,a,q,b=data
    before=values(root)
    result=call(root,'plan.rebind',target=p['id'],fields={'binding_ids':[p['coverage_claims'][0]['claim_id']],
        'reason':'Explicit claim review'},request_id='claim-rebind')
    now=values(root)
    assert now[a['id']]==before[a['id']] and now[p['id']]['coverage_claims']!=before[p['id']]['coverage_claims']
    assert result['audit']['rebindings'][0]['target']==p['id'] and not result['approval_granted']


@pytest.mark.parametrize('fields',[{}, {'binding_ids':[],'reason':'x'}, {'binding_ids':['unknown'],'reason':'x'},
    {'binding_ids':['unknown','unknown'],'reason':'x'}, {'binding_ids':['unknown'],'reason':' '},
    {'binding_ids':['unknown'],'reason':'x','hash':'a'*64}])
def test_invalid_rebind_selection_cannot_change_project(tmp_path,fields):
    root,data,_=native(tmp_path/'project');before=files(root)
    with pytest.raises(ModelError):call(root,'plan.rebind',target=data[4]['id'],fields=fields,dry_run=True)
    assert files(root)==before


def test_regular_requirement_authoring_reports_expected_then_actual_without_plan_writes(tmp_path):
    from specroad.authoring.native_generic import author_generic
    root,data,_=native(tmp_path/'project',stale=False);req,t,u,p,a,q,b=data
    intent={'command_id':'artifact.update','target':req['id'],'expected_revision':req['revision'],
        'patch':[{'op':'replace','path':'/title','value':'Explicit changed title'}]}
    before=files(root)
    preview=author_generic(root,intent,actor=ACTOR,dry_run=True)
    assert preview['plan_impact']['complete'] and preview['plan_impact']['mode']=='expected'
    assert len(preview['plan_impacts'])==4 and files(root)==before
    result=author_generic(root,intent,actor=ACTOR,authority=ALLOW,request_id='requirement-impact')
    assert result['plan_impact']['mode']=='actual' and result['plan_impacts']==preview['plan_impacts']
    for path,raw in before.items():
        if path.endswith('.md') or '/tasks/' in path:assert files(root)[path]==raw


def test_incomplete_inventory_is_not_empty_complete_success():
    data=scenario()
    outcome=plan_impacts(data,complete=False)
    assert outcome['plan_impacts']==[] and outcome['plan_impact']['complete'] is False
    assert outcome['plan_impact']['reason']=='plan_inventory_incomplete'


def test_cli_impact_and_rebind_use_real_request_contract(tmp_path):
    from specroad.cli.application import execute_request
    root,data,_=native(tmp_path/'project');a=data[4]
    before=files(root)
    result=execute_request({'command_id':'plan.impact','arguments':{'target':a['id']},
        'options':{'--project':str(root),'--format':'json'}},cwd=root).result
    assert result.exit_code==0
    observation=result.result['observation']
    assert len(observation['plan_impacts'])==1 and observation['plan_impact']['complete']
    assert files(root)==before
