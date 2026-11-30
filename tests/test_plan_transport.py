"""21.s.W: actual public native roundtrip, then separately authorized local apply."""
import pytest
from build_core import build_core
from specroad.changes import PublicationAuthority
from specroad.proposals import ProposalContext, ProposalOriginal
from specroad.proposals.context import specification_manifest
from specroad.proposals.review_start import review_start_project
from specroad.proposals.check import check_proposal_project
from specroad.model.errors import ModelError
from support.plan_bundles import snapshot
from support.plan_proposals import PlanProposalCase
from support.plan_transport import returned
from support.transport_outbound import ROOT
from support.transport_receive import receive, diagnostic


@pytest.fixture(scope='module')
def distribution(tmp_path_factory):
    return build_core(ROOT/'src',tmp_path_factory.mktemp('plan-transport-core')/'build')


@pytest.mark.parametrize('route',[0,1],ids=['module','pyz'])
@pytest.mark.parametrize('subproject',[False,True])
def test_actual_mixed_plan_roundtrip_then_explicit_local_review_and_atomic_apply(tmp_path,distribution,route,subproject):
    handoff,package,proposal,target=returned(tmp_path,distribution,route=route,subproject=subproject)
    root=handoff['origin'];before=snapshot(root)
    result=receive(handoff,package,distribution[route])
    assert result['status']=='proposal_received' and result['patchharbor']['success'],diagnostic(result)
    assert not result['applied'] and not result['approval_granted']
    now=snapshot(root)
    assert {k:v for k,v in now.source_files.items() if k!=proposal.original.path}==before.source_files
    original=ProposalOriginal(now.source_files[proposal.original.path],path=proposal.original.path)
    assert original.data['proposal_status']==original.data['maturity']=='draft'
    assert original.data['reviews']==original.data['control_history']==[]
    case=PlanProposalCase.__new__(PlanProposalCase)
    case.root=root;case.originals=[original];case.contexts=[ProposalContext(original,now)]
    case.reviews=[];case.controls=[];case.current_decisions=True;case.requests=[]
    case.authority=PublicationAuthority('synthetic-plan-transport-review','1',lambda request:True)
    assert check_proposal_project(root,original.data['id']).exit_code==0
    with pytest.raises(ModelError):case.apply()
    assert snapshot(root).source_files==now.source_files
    review_start_project(root,original.data['id'],expected_revision=1,
        actor={'actor_type':'human','actor_id':'synthetic-author'},planned_at='2026-11-11T01:00:00Z',
        change_plan_id='transport-start',transaction_id='transport-start',authority=case.authority)
    case.capture(start=True);case.decide();case.before=snapshot(root)
    applied=case.apply();assert applied['proposal_status']=='applied' and applied['completion'] is not None
    final=snapshot(root)
    for path,raw in target.source_files.items():assert final.source_files[path]==raw
    assert specification_manifest(final).sha256==proposal.data['change_plan']['expected_result']['model_root_sha256']
    assert len(final.plan_sources)==len(before.plan_sources)==1
