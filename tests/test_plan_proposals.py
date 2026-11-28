"""Joint Spec/Plan behavior through native checks, human reviews and one writer."""
import json
import pytest
from specroad.model.paths import artifact_path
from specroad.proposals.check import check_proposal_project
from specroad.proposals.project_validation import validate_proposal_project
from specroad.model.errors import ModelError
from support.plan_proposals import PlanProposalCase, setup, program
from support.plan_models import PLAN, ENTRY
from support.read_only import inventory, no_write_attempts
from specroad.model.canonical import canonical_json_bytes as jcs


@pytest.mark.parametrize('mode',['spec','plan','mixed'])
def test_native_proposal_cycle_has_one_joint_publication_and_no_implicit_approval(tmp_path,monkeypatch,mode):
    case=PlanProposalCase(tmp_path/'project',mode=mode,approve=False)
    original=case.original
    assert original.data['proposal_status']=='in_review' and not original.data['reviews']
    before=inventory(case.root)
    with no_write_attempts(),pytest.raises(ModelError):case.apply(dry_run=True)
    assert inventory(case.root)==before
    case.decide();case.before=__import__('support.plan_proposals',fromlist=['snapshot']).snapshot(case.root)
    assert case.original.data['proposal_status']=='approved'
    expected=case.target.source_files
    seen=[];published=[]
    from specroad.changes import guarded_write
    native=guarded_write.publish_guarded_change
    def publish(*args,**kwargs):
        completed=native(*args,**kwargs);published.append(completed);return completed
    monkeypatch.setattr(guarded_write,'publish_guarded_change',publish)
    from specroad.changes import PublicationAuthority
    result=case.apply(authority=PublicationAuthority('synthetic-atomic-joint','1',lambda request:seen.append(request) or True))
    assert result['project_writes_performed'] and result['completion'] is not None
    assert len(published)==1 and len({request.plan.sha256 for request in seen})==1
    for path,raw in expected.items():assert (case.root/path).read_bytes()==raw
    final=json.loads((case.root/original.path).read_bytes())
    assert final['proposal_status']=='applied' and final['reviews']==case.original.data['reviews']
    assert final['change_plan']==original.data['change_plan']
    from specroad.changes import read_transaction_completion
    from specroad.storage.project import ProjectSource
    completion=read_transaction_completion(ProjectSource(case.root),'synthetic-apply')
    assert completion.data['state']=='committed'
    assert case.apply()['replayed'] is True


def test_new_requirement_and_plan_binding_are_checked_in_one_virtual_target(tmp_path):
    case=PlanProposalCase(tmp_path/'project',start=False,approve=False)
    before=inventory(case.root)
    validation=validate_proposal_project(case.root,case.original.data['id'])
    checked=check_proposal_project(case.root,case.original.data['id'])
    assert validation.exit_code==checked.exit_code==0,(validation.as_dict(),checked.as_dict())
    assert checked.result['passed'] and not checked.result['approval_granted']
    assert checked.result['checks']['plan_consistency']['semantic_correctness_assessed'] is False
    assert checked.result['checks']['plan_consistency']['planning_completeness_assessed'] is False
    assert checked.result['plan_impact']['mode']=='expected'
    ids=set(checked.result['audit']['created_ids']);assert case.requirement['id'] in ids
    assert ENTRY in checked.result['audit']['changed_ids']
    lint = checked.result['checks']['lint']
    assert {PLAN, ENTRY, case.requirement['id']} <= set(lint['checked_ids'])
    assert lint['core_checks_passed'] and not lint['approval_granted']
    assert case.requirement['id'] in checked.result['checks']['diff']['inventory_delta']['added_ids']
    assert inventory(case.root)==before
    assert not (case.root/artifact_path('requirement',case.requirement['id'],'SR')).exists()


def test_two_plan_intents_stamp_one_final_revision_and_preserve_other_sections(tmp_path):
    model=setup(tmp_path/'project');supplied,target,_=program(model,repeat=True)
    old={v['id']:v for v in model.artifacts};new={v['id']:v for v in target.artifacts}
    assert new[ENTRY]['revision']==old[ENTRY]['revision']+1
    assert new[ENTRY]['title']=='Joint planned work' and new[ENTRY]['description']=='Explicit second edit\n'
    assert new[PLAN]==old[PLAN]
    assert len(supplied['change_plan'].data['operations'])==3
    from specroad.proposals import prepare_proposal_for_model
    proposal=prepare_proposal_for_model(model,**supplied)
    from specroad.proposals.context import ProposalContext,reconstruct_proposal_target
    assert reconstruct_proposal_target(ProposalContext(proposal.original,model)).source_files==target.source_files


def test_plan_only_unplanned_scope_is_not_a_rejection(tmp_path):
    case=PlanProposalCase(tmp_path/'project',mode='plan',start=False,approve=False)
    checked=check_proposal_project(case.root,case.original.data['id'])
    assert checked.exit_code==0 and checked.result['passed']
    assert not checked.result['approval_granted'] and not checked.result['write_authorized']
