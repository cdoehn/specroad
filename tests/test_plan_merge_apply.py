"""21.n.W: selected Plan targets, audited choices and actual native receipts."""
from hashlib import sha256
import json
import pytest
from specroad.merge import resolve_merge_conflict, resolve_merge_conflicts, apply_merge_publication
from specroad.merge.preparation import prepare_merge
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.errors import ModelError
from specroad.changes.receipt_values import transaction_receipt_path
from support.plan_merge import PLAN, ENTRY, PATH, bind, metadata, projections, versions
from support.plan_merge_apply import target, publication
from support.merge_resolution import PLAN_ID, ACTOR, WHEN
from support.merge_publication import normative
from support.read_only import inventory


def test_explicit_individual_choice_builds_the_exact_requested_target(tmp_path):
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound;before=inventory(tmp_path)
    conflict=next(r for r in plan.conflicts if r['pointer']=='/title')
    chosen=resolve_merge_conflict(plan.canonical_bytes,sources,history=history,
        expected_plan_sha256=plan.sha256,conflict_id=conflict['conflict_id'],actor=ACTOR,resolved_at=WHEN,take='theirs')
    candidate,checked=target(bound,chosen)
    assert checked.target_validated,checked.data
    value=projections(candidate)[ENTRY]
    assert value['title']=='Right' and value['revision']==2 and value['updated_by']==ACTOR
    event=chosen.data['resolutions'][0]
    assert event['value']==conflict['values']['theirs'] and event['actor']==ACTOR
    assert inventory(tmp_path)==before


def test_bulk_resolution_records_each_explicit_choice_in_order(tmp_path):
    old,left,right=versions()
    left[ENTRY].update(title='Left',description='Left body\n');right[ENTRY].update(title='Right',description='Right body\n')
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound
    rows={r['pointer']:r for r in plan.conflicts}
    decisions=[{'conflict_id':rows['/title']['conflict_id'],'take':'ours'},
               {'conflict_id':rows['/description']['conflict_id'],'value':'Explicit body\n'}]
    chosen=resolve_merge_conflicts(plan.canonical_bytes,sources,history=history,
        expected_plan_sha256=plan.sha256,decisions=decisions,actor=ACTOR,resolved_at=WHEN)
    assert [r['conflict_id'] for r in chosen.data['resolutions']]==[r['conflict_id'] for r in decisions]
    assert chosen.data['unresolved_conflict_ids']==[]
    candidate,checked=target(bound,chosen);assert checked.target_validated,checked.data
    value=projections(candidate)[ENTRY]
    assert value['title']=='Left' and value['description']=='Explicit body\n' and value['revision']==2
    assert projections(candidate)[PLAN]==old[PLAN]


def test_mixed_spec_and_plan_changes_publish_once_with_original_receipts(tmp_path):
    old,left,right=versions();left[ENTRY]['implemented']=True;right[ENTRY]['title']='Merged task'
    def spec_change(role,files):
        if role=='theirs':
            path=next(p for p in files if p.startswith('spec/goals/'))
            value=json.loads(files[path]);value['statement']='Shared mixed target';files[path]=jcs(value)
    bound=bind(tmp_path,(old,left,right),mutate_files=spec_change)
    source_before={r:dict(getattr(bound[0],r).files) for r in ('base','theirs')}
    root,plan,args,candidate,checked=publication(tmp_path,bound)
    assert PLAN not in plan.data['operations'][0]['result_ids']
    assert ENTRY in plan.data['operations'][0]['result_ids']
    result=apply_merge_publication(root,plan.source_bytes,**args)
    assert result['write_state']=='committed' and result['format_version']=='merge-transaction-v2'
    assert normative(root)==candidate.files
    assert result['target_model_root_sha256']==checked.data['expected_target_model_root_sha256']
    receipt=root/transaction_receipt_path(args['transaction_id'])
    assert sha256(receipt.read_bytes()).hexdigest()==result['receipts']['transaction']['sha256']
    for role,files in source_before.items():
        assert getattr(bound[0],role).files==files
        getattr(bound[0],role).verify_current()


def test_explicit_absent_take_removes_only_the_selected_plan_entry(tmp_path):
    old,left,right=versions();del left[ENTRY];left[PLAN]['children']=[];right[ENTRY]['title']='Changed'
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound
    row=next(r for r in plan.conflicts if r['identity']['id']==ENTRY)
    chosen=resolve_merge_conflict(plan.canonical_bytes,sources,history=history,expected_plan_sha256=plan.sha256,
        conflict_id=row['conflict_id'],actor=ACTOR,resolved_at=WHEN,take='ours')
    candidate,checked=target(bound,chosen)
    assert checked.target_validated,checked.data
    assert set(projections(candidate))=={PLAN}
    assert chosen.data['resolutions'][0]['value']=={'state':'absent'}


def test_failed_batch_returns_no_partial_resolution_or_project_write(tmp_path):
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));sources,history,plan=bound;before=inventory(tmp_path)
    row=next(r for r in plan.conflicts if r['pointer']=='/title')
    with pytest.raises(ModelError,match='merge_resolution_decisions_invalid'):
        resolve_merge_conflicts(plan.canonical_bytes,sources,history=history,expected_plan_sha256=plan.sha256,
            decisions=[{'conflict_id':row['conflict_id'],'take':'ours'}]*2,actor=ACTOR,resolved_at=WHEN)
    assert inventory(tmp_path)==before and not hasattr(plan,'resolutions')


def test_preparation_retains_unresolved_conflicts_and_never_invents_a_target(tmp_path):
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));before=inventory(tmp_path)
    result=prepare_merge(bound[0],plan_id=PLAN_ID,history=bound[1])
    assert result['target']['target_validated'] is False and result['target_files']==[]
    assert result['changed'] is None and result['project_writes_performed'] is False
    assert inventory(tmp_path)==before
