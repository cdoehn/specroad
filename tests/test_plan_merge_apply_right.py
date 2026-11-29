"""21.n.R: native reobservation, whole-model refusals, Force and Work parity."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from specroad.merge import resolve_merge_conflicts, read_merge_resolutions, apply_merge_publication
from specroad.merge.preparation import prepare_merge
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.errors import ModelError
from specroad.security import SafetyViolation
from support.plan_merge import PLAN, ENTRY, PATH, bind, metadata, projections, versions, child
from support.plan_merge_apply import target, publication
from support.merge_resolution import PLAN_ID, ACTOR, WHEN
from support.merge_publication import normative, tree
from support.plan_sources import token
from support.read_only import inventory
from support.merge_matrix import recorded


@pytest.mark.parametrize('role',('base','ours','theirs'))
def test_decision_rejects_changed_original_source_before_any_write(tmp_path,role):
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound
    path=Path(getattr(sources,role).source_root)/PATH
    path.write_bytes(path.read_bytes().replace(b'Keep entry prose.',b'Changed source prose.'))
    before=inventory(tmp_path)
    with pytest.raises((ModelError,SafetyViolation)):
        resolve_merge_conflicts(plan.canonical_bytes,sources,history=history,expected_plan_sha256=plan.sha256,
            decisions=[{'conflict_id':r['conflict_id'],'take':'ours'} for r in plan.conflicts],actor=ACTOR,resolved_at=WHEN)
    assert inventory(tmp_path)==before


def test_normal_publication_refuses_changed_current_markdown(tmp_path):
    old,left,right=versions();right[ENTRY]['title']='Selected target'
    bound=bind(tmp_path,(old,left,right));root,plan,args,_,_=publication(tmp_path,bound)
    path=root/PATH;path.write_bytes(path.read_bytes().replace(b'Keep entry prose.',b'New live edit.'))
    before=tree(root)
    with pytest.raises((ModelError,SafetyViolation)):
        apply_merge_publication(root,plan.source_bytes,**args)
    assert tree(root)==before


def test_new_global_dependency_cycle_fails_whole_target_without_changing_sources(tmp_path):
    old,left,right=versions();second=child(3)
    for value in (old,left,right):
        value[second['id']]=deepcopy(second);value[PLAN]['children'].append(second['id'])
    left[ENTRY]['prerequisites']=[{'plan_id':PLAN,'entry_id':second['id'],'relation_id':'REL-'+token(2000)}]
    right[second['id']]['prerequisites']=[{'plan_id':PLAN,'entry_id':ENTRY,'relation_id':'REL-'+token(2001)}]
    bound=bind(tmp_path,(old,left,right));before=inventory(tmp_path)
    assert not bound[2].conflicts
    candidate,checked=target(bound)
    assert not checked.target_validated
    assert 'plan_prerequisite_cycle' in jcs(checked.data).decode()
    assert inventory(tmp_path)==before


def test_new_spec_requirement_is_validated_in_the_same_complete_merge_target(tmp_path):
    from support.plan_coverage import requirement,binding
    from specroad.model.paths import artifact_path
    req=requirement(838)
    old,left,right=versions();right[ENTRY]['requirement_bindings']=[binding(req,838)]
    def add_spec(role,files):
        if role=='theirs':files[artifact_path('requirement',req['id'],'SR')]=jcs(req)
    bound=bind(tmp_path,(old,left,right),mutate_files=add_spec)
    candidate,checked=target(bound)
    assert checked.target_validated,checked.data
    assert projections(candidate)[ENTRY]['requirement_bindings']==[binding(req,838)]
    assert json.loads(candidate.files[artifact_path('requirement',req['id'],'SR')])==req


def test_deleted_plan_target_does_not_silently_remove_an_external_reference(tmp_path):
    old,left,right=versions();other=child(3)
    for value in (old,left,right):
        value[other['id']]=deepcopy(other);value[PLAN]['children'].append(other['id'])
    del left[ENTRY];left[PLAN]['children'].remove(ENTRY)
    right[other['id']]['prerequisites']=[{'plan_id':PLAN,'entry_id':ENTRY,'relation_id':'REL-'+token(2000)}]
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts;before=inventory(tmp_path)
    candidate,checked=target(bound)
    assert not checked.target_validated
    selected=projections(candidate)
    assert ENTRY not in selected
    assert selected[other['id']]['prerequisites']==right[other['id']]['prerequisites']
    # The complete source graph rejects the dangling derived edge before
    # later Plan-specific checks; no target or publication authority survives.
    assert [(c['stage'],c['reason'],c['path'],c['pointer']) for c in checked.data['conflicts']]==[
        ('native_project','missing_relation_target',PATH,'/relations/0/target')]
    with pytest.raises(ModelError,match='merge_target_not_validated'):
        _=checked.files
    assert checked.data['validation'] is None
    assert checked.data['pending_gates']==['target_validation','publication']
    assert checked.data['write_authorized'] is False
    assert inventory(tmp_path)==before


def test_explicit_force_uses_recorded_target_and_retains_its_negative_gate(tmp_path):
    old,left,right=versions();left[ENTRY]['implemented']=True;right[ENTRY]['title']='Explicit selected target'
    bound=bind(tmp_path,(old,left,right));root,plan,args,candidate,_=publication(tmp_path,bound)
    args.update(force=True,force_reason='Explicit selected Plan target',expected_plan_sha256='0'*64)
    result=apply_merge_publication(root,plan.source_bytes,**args)
    assert result['status']=='forced' and result['approval_granted'] is False
    assert normative(root)==candidate.files
    assert any(row['gate_id']=='hash:saved_plan' for row in result['force']['overrides'])
    assert result['audit']['plan']['native_intent']['intent']['plan']==plan.data
    before=tree(root);again=apply_merge_publication(root,plan.source_bytes,**args)
    assert again['replayed'] and tree(root)==before


def test_normal_request_replay_preserves_actual_receipts_and_carriers(tmp_path):
    old,left,right=versions();right[ENTRY]['implemented']=True
    bound=bind(tmp_path,(old,left,right));root,plan,args,candidate,_=publication(tmp_path,bound)
    first=apply_merge_publication(root,plan.source_bytes,**args);before=tree(root)
    replay=apply_merge_publication(root,plan.source_bytes,**args)
    assert first['write_state']=='committed' and replay['replayed']
    assert tree(root)==before and normative(root)==candidate.files


@pytest.mark.parametrize('window',(1,3))
def test_work_resume_reconstructs_exact_selected_plan_and_target(recorded,tmp_path,window):
    # Existing synthetic build fixture admits Work; real native gates still run.
    from support.merge_preparation import store_for,finish
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound
    chosen=resolve_merge_conflicts(plan.canonical_bytes,sources,history=history,expected_plan_sha256=plan.sha256,
        decisions=[{'conflict_id':r['conflict_id'],'take':'theirs'} for r in plan.conflicts],actor=ACTOR,resolved_at=WHEN)
    direct=prepare_merge(sources,plan_id=PLAN_ID,history=history,plan_raw=chosen.canonical_bytes,expected_plan_sha256=chosen.sha256)
    before={r:dict(getattr(sources,r).files) for r in ('base','ours','theirs')}
    store=store_for(tmp_path/'work',sources,history,plan_raw=chosen.canonical_bytes,expected_plan_sha256=chosen.sha256)
    actual,code=finish(store,window)
    assert code==0
    assert actual==direct and actual['target']['target_validated']
    for role,files in before.items():
        assert getattr(sources,role).files==files
        getattr(sources,role).verify_current()
