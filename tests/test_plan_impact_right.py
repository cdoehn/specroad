"""Independent original-byte, native replay and complete-path edge cases."""
from copy import deepcopy
import pytest
from specroad.graph.plan_impact import plan_impacts
from specroad.changes.plan_impact import file_impacts
from specroad.query.plan_impact import read_plan_impacts
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.model.errors import ModelError
from support.plan_impact import native, scenario
from support.native_plan_authoring import call, values, files, ACTOR, ALLOW


def selection(entry):
    return {'binding_ids':[b['relation_id'] for b in entry['requirement_bindings']],
        'reason':'Explicit review of the presently observed requirement'}


def test_removed_edges_keep_the_complete_before_path_and_stored_checkboxes():
    before=scenario();after=deepcopy(before);after[0]['title']='Changed';after[4]['requirement_bindings']=[]
    after[3]['coverage_claims']=[];after[6]['relations']=[]
    result=plan_impacts(after,before=before,mode='expected')
    assert result['plan_impact']['complete']
    assert len(result['plan_impacts'])==4
    for row in result['plan_impacts']:
        assert [p['side'] for p in row['paths']]==['before']
        assert row['paths'][0]['edges'] and row['review_needed']
    assert next(r for r in result['plan_impacts'] if r['entry_id']==before[4]['id'])['stored_completed']


def test_claim_only_connection_is_a_visible_binding_not_a_new_relation():
    before=scenario();before[4]['requirement_bindings']=[];before[6]['relations']=[]
    after=deepcopy(before);after[0]['title']='Changed';owned=deepcopy(after)
    result=plan_impacts(after,before=before)
    assert result['plan_impact']['complete']
    assert {r['entry_id'] for r in result['plan_impacts']}=={None,before[4]['id']}
    root=next(r for r in result['plan_impacts'] if r['entry_id'] is None)
    edge=root['paths'][0]['edges'][0]
    assert edge['relation_id'] is None and edge['claim_id']==before[3]['coverage_claims'][0]['claim_id']
    assert before[0]['relations']==after[0]['relations'] and after==owned


def test_multiple_old_bindings_remain_distinct_and_ties_are_order_independent():
    before=scenario();before[3]['coverage_claims'][0]['requirement_revision']=2
    before[3]['coverage_claims'][0]['requirement_context_sha256']='b'*64
    after=deepcopy(before);after[0]['title']='Changed';after[0]['revision']=3
    report=plan_impacts(after,before=before,mode='expected')
    assert report==plan_impacts(list(reversed(after)),before=list(reversed(before)),mode='expected')
    assert all({b['requirement_revision'] for b in r['old_bindings']}=={1,2} for r in report['plan_impacts'])
    indirect=next(r for r in report['plan_impacts'] if r['entry_id']==before[6]['id'])
    path=indirect['paths'][0]['edges']
    assert path[0]['relation_id']==min(r['relation_id'] for r in before[0]['relations'])


def test_invalid_claim_owner_never_becomes_complete_empty_success():
    before=scenario();after=deepcopy(before);after[0]['title']='Changed'
    after[3]['coverage_claims'][0]['contributors'][0]['plan_id']=after[5]['id']
    result=plan_impacts(after,before=before)
    assert result['plan_impact']['complete'] is False and result['plan_impact']['reason']=='plan_qualified_reference_mismatch'


def test_rebind_replay_preserves_original_binding_audit_without_new_impact(tmp_path):
    root,data,_=native(tmp_path/'project');entry=data[4];fields=selection(entry)
    first=call(root,'plan.rebind',target=entry['id'],fields=fields,request_id='historical-rebind')
    before=files(root)
    second=call(root,'plan.rebind',target=entry['id'],fields=fields,request_id='historical-rebind')
    assert second['replayed'] and files(root)==before
    assert second['audit']['rebindings']==first['audit']['rebindings']
    assert second['completion']['receipts']==first['completion']['receipts']
    assert second['plan_impacts']==[] and not second['plan_impact']['complete']
    assert second['plan_impact']['reason']=='historical_content_inventory_unavailable'
    with pytest.raises(ModelError):
        call(root,'plan.rebind',target=entry['id'],fields={**fields,'reason':'Another review'},request_id='historical-rebind')
    assert files(root)==before


def test_current_noop_is_an_observation_not_a_publication_or_new_receipt(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);before=files(root)
    result=call(root,'plan.rebind',target=data[4]['id'],fields=selection(data[4]),request_id='current-noop')
    assert result['no_change'] and result['completion'] is None and result['write_state']=='not_committed'
    assert result['plan_impact']['mode']=='observed' and result['plan_impact']['complete']
    assert result['plan_impacts']==[] and files(root)==before


def test_saved_rebind_refuses_requirement_bytes_changed_without_revision_increment(tmp_path):
    from specroad.authoring.native_saved import apply_saved
    root,data,_=native(tmp_path/'project');req=data[0];entry=data[4]
    preview=call(root,'plan.rebind',target=entry['id'],fields=selection(entry),request_id='saved-rebind',dry_run=True)
    plan=preview['plan'];intent=plan['operations'][0]['intent']
    assert intent['rebind_targets'][0]['requirement_revision']==req['revision']
    req['title']='Another manual change';(root/artifact_path('requirement',req['id'],'SR')).write_bytes(jcs(req))
    before=files(root)
    with pytest.raises(ModelError) as error:
        apply_saved(root,{'plan_bytes':jcs(plan)},actor=ACTOR,request_id=plan['request_id'],authority=ALLOW)
    assert getattr(error.value,'exit_code',None)==6 and files(root)==before


@pytest.mark.parametrize('internal',['rebind_targets','new_id','parent_relation_id'])
def test_callers_cannot_supply_native_binding_or_allocation_fields(tmp_path,internal):
    root,data,_=native(tmp_path/'project');before=files(root)
    with pytest.raises(ModelError):
        call(root,'plan.rebind',target=data[4]['id'],fields=selection(data[4]),dry_run=True,**{internal:[]})
    assert files(root)==before


def test_multiple_selected_requirements_rebind_together_with_qualified_display_id(tmp_path):
    from support.plan_coverage import requirement, binding
    from support.plan_graph import put_value
    root,data,_=native(tmp_path/'project');entry=data[4];other=requirement(75);put_value(root,other)
    call(root,'plan.entry.update',target=entry['id'],fields={'requirement_bindings':entry['requirement_bindings']+[binding(other,75)]})
    old=values(root);selected=old[entry['id']];old_other=deepcopy(other)
    other['title']='Second manual change';put_value(root,other)
    fields=selection(selected)
    result=call(root,'plan.rebind',target=entry['display_id'],plan_id=entry['plan_id'],fields=fields)
    assert len(result['audit']['rebindings'])==2
    now=values(root)[entry['id']]
    assert all(b['requirement_revision']==1 for b in now['requirement_bindings'])
    assert all(x['requirement_context_sha256']!=y['requirement_context_sha256'] for x,y in zip(selected['requirement_bindings'],now['requirement_bindings']))
    assert now['implemented'] and now['title']==selected['title'] and other['revision']==old_other['revision']


def test_admitted_record_bytes_cannot_replace_another_inventory():
    from specroad.graph.projected_records import from_values
    before=scenario();after=deepcopy(before);after[0]['title']='Changed'
    result=plan_impacts(after,before=before,after_records=from_values(before))
    assert not result['plan_impact']['complete'] and result['plan_impact']['reason']=='plan_impact_record_binding_mismatch'


def test_file_adapter_is_complete_for_current_plans_and_native_migrated_originals(tmp_path):
    from specroad.migration.planning import plan_migration
    from support.migration_plans import mapped_inputs,FIELDS,planned_files
    from support.reference01 import full_project
    from support.plan_sources import block
    from support.plan_coverage import pair,binding
    from specroad.model.paths import artifact_path
    legacy=full_project();migrated=planned_files(legacy,plan_migration(legacy,inputs=mapped_inputs(legacy),**FIELDS).change_plan)
    import json
    cfg=json.loads(migrated['specroad.json']);cfg['schema_version']='0.3.0';migrated['specroad.json']=jcs(cfg)
    req=json.loads(migrated['spec/requirements/SR-REQ-0001.json']);p,e=pair(76,[req],[binding(req,76)])
    migrated[artifact_path('implementation_plan',p['id'],'SR')]=block('# [P76] Plan',p)+block('## [ ] [E76] Work',e)
    after=dict(migrated);req['title']='Changed migrated requirement';after['spec/requirements/SR-REQ-0001.json']=jcs(req)
    report=file_impacts(migrated,after,mode='expected')
    assert report['plan_impact']['complete'] and len(report['plan_impacts'])==2
    for path,raw in migrated.items():
        if path.startswith(('spec/evidence/','spec/baselines/','spec/relation_reviews/','archive/')):assert after[path]==raw


def test_proposal_check_exposes_bound_expected_plan_impact_without_apply(tmp_path):
    from specroad.authoring.native_generic import author_generic
    from specroad.proposals.check import check_proposal_project
    from support.native_plan_authoring import proposal_input
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    proposed=author_generic(root,{'command_id':'artifact.update','target':req['id'],'expected_revision':req['revision'],
        'patch':[{'op':'replace','path':'/title','value':'Proposed requirement'}]},actor=ACTOR,authority=ALLOW,
        request_id='propose-impact',as_proposal=True,proposal_fields=proposal_input())
    before=files(root)
    result=check_proposal_project(root,proposed['proposal']['id']).as_dict()['result']
    assert result['passed'] and result['plan_impact']['complete'] and result['plan_impact']['mode']=='expected', result['audit']['diagnostics']
    assert len(result['plan_impacts'])==4 and files(root)==before
    assert {(r['plan_id'],r['entry_id']) for r in result['plan_impacts']}=={
        (data[3]['id'],None),(data[3]['id'],data[4]['id']),
        (data[5]['id'],None),(data[5]['id'],data[6]['id'])}
    from hashlib import sha256
    carriers={artifact_path('implementation_plan',p['id'],'SR'):(p,e) for p,e in ((data[3],data[4]),(data[5],data[6]))}
    for report in result['checks']['validation'].values():
        assert report['checks_complete'] and report['model_valid'] is True
        assert {p['path'] for p in report['plan_sources']}==set(carriers)
        for source in report['plan_sources']:
            assert source['sha256']==sha256(before[source['path']]).hexdigest()
            assert {p['id'] for p in source['projections']}=={v['id'] for v in carriers[source['path']]}
        assert {v['id'] for v in data}<=set(report['checked_ids'])
    assert set(result['checks']['validation'])=={'basis','target'}
    assert result['full_semantic_validation'] and result['workspace']['cleanup']=='removed'
    assert not result['approval_granted'] and not result['write_authorized']


def test_real_force_rebind_uses_same_explicit_selection_and_reports_actual_impact(tmp_path):
    from specroad.authoring.native_plan import author_plan
    root,data,_=native(tmp_path/'project');entry=data[4]
    result=author_plan(root,{'command_id':'plan.rebind','target':entry['id'],'fields':selection(entry)},
        actor=ACTOR,authority=ALLOW,request_id='forced-rebind',force=True,force_reason='Explicit synthetic force request')
    assert result['plan_impact']['complete'] and result['plan_impact']['mode']=='actual'
    assert values(root)[entry['id']]['implemented'] and not result['approval_granted']
