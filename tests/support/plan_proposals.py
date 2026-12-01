"""Small complete native joint Proposals and real review/write observations."""
from specroad.authoring._inspection_snapshot import InspectionSnapshot
from specroad.changes import PublicationAuthority, prepare_change_plan
from specroad.changes.plan_source_operation import prepare_operation, explanation_targets
from specroad.changes.plan_candidates import prepare, rebuild
from specroad.changes.plan_program import conditions
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.proposals import prepare_proposal_for_model, ProposalContext, ProposalOriginal
from specroad.proposals.context import specification_manifest
from specroad.proposals.review_start import review_start_project
from specroad.proposals._review_control import read_review_start_observations
from specroad.proposals._decision_control import read_review_observations
from support.proposal_apply import ApplyCase
from support.model import put
from support.change_plans import document, result
from support.plan_sources import small_source
from support.plan_models import PLAN, ENTRY
from support.plan_coverage import requirement, binding
from support.domain import domain_value
from support.records import record_value
from test_proposal_basis import project, fields


def snapshot(root):
    return InspectionSnapshot(root,None,include_plan_sources=True).model


def setup(root):
    # Keep the primary document required by native Proposal checks and reviews.
    project(root,artifacts=[record_value('document'), domain_value('goal')])
    import json
    config=json.loads((root/'specroad.json').read_bytes());config['schema_version']='0.3.0'
    config['validation_policy']['minimum_human_proposal_approvals']=1
    put(root,'specroad.json',jcs(config))
    raw,_,_=small_source(description='Preserved prose <!-- keep -->\n\n',entry_body='```python\n# untouched\n```\n')
    put(root,artifact_path('implementation_plan',PLAN,'SR'),raw)
    return snapshot(root)


def program(model, *, mode='mixed', repeat=False):
    supplied=fields(model);value=document([],[])
    common=dict(metadata_policy_version='change-metadata-v1',actor=value['actor'],planned_at=value['planned_at'])
    req=requirement(835)
    req.update(created_by=value['actor'],updated_by=value['actor'],created_at=value['planned_at'],updated_at=value['planned_at'])
    operations=[]
    if mode!='plan':operations.append(dict(op='create',artifact=req,result_id=req['id']))
    if mode!='spec':
        update={'title':'Joint planned work'}
        if mode=='mixed':update['requirement_bindings']=[binding(req,835)]
        operation=prepare_operation(model,dict(command_id='plan.entry.update',target=ENTRY,fields=update),
            actor=value['actor'],planned_at=value['planned_at'])
        operations.append(operation)
        if repeat:
            from specroad.changes.plan_source_operation import sources
            interim=rebuild(model,sources(operation,'after'))
            operations.append(prepare_operation(interim,dict(command_id='plan.entry.update',target=ENTRY,
                fields={'description':'Explicit second edit\n'}),actor=value['actor'],planned_at=value['planned_at']))
    value['operations']=operations;value['base']=supplied['change_plan'].data['base']
    if mode=='spec':
        from specroad.changes.lifecycle import prepare_change_lifecycle
        from test_proposal_basis import put_model
        folded=prepare_change_lifecycle(model.artifacts,operations,source_files=model.source_files,**model.reservations,**common)
        target=put_model(model,*(c.data for c in folded.candidates))
    else:
        value['preconditions']=conditions(operations)
        folded=prepare(model,operations,preconditions=value['preconditions'],**common)
        target=folded.target_model
    value['result_artifacts']=[result(c.data) for c in folded.candidates]
    value['expected_result']['model_root_sha256']=specification_manifest(target).sha256
    supplied['change_plan']=prepare_change_plan(value)
    supplied['changes']=[dict(change_id='CHG-'+str(i+1)*26,
        targets=explanation_targets(op) if op['op']=='plan_edit' else [op['result_id']],
        rationale='Explicit joint change',requirement_or_issue_ids=[],sources=[],assumptions=[],confidence=None)
        for i,op in enumerate(operations)]
    return supplied,target,req


class PlanProposalCase(ApplyCase):
    def __init__(self,root,*,mode='mixed',repeat=False,start=True,approve=True,plan_factory=None):
        self.root=root;model=setup(root)
        supplied,self.target,self.requirement=(program(model,mode=mode,repeat=repeat) if plan_factory is None else plan_factory(model))
        first=prepare_proposal_for_model(model,**supplied).original
        put(root,first.path,first.source_bytes)
        self.originals,self.contexts=[first],[ProposalContext(first,snapshot(root))]
        self.reviews,self.controls=[],[];self.current_decisions=True;self.requests=[]
        def capture(request):self.requests.append(request);return True
        self.authority=PublicationAuthority('synthetic-plan-proposal-host','1',capture)
        if start:
            review_start_project(root,first.data['id'],expected_revision=1,
                actor={'actor_type':'human','actor_id':'synthetic-author'},planned_at='2026-11-11T01:00:00Z',
                change_plan_id='synthetic-start-plan',transaction_id='synthetic-start',authority=self.authority)
            self.capture(start=True)
        if approve:self.decide()
        self.before=snapshot(root)

    def capture(self,*,start=False):
        before=self.original
        current=ProposalOriginal((self.root/before.path).read_bytes(),path=before.path)
        if start:self.controls.extend(read_review_start_observations(current,0,self.contexts[-1]))
        else:
            review,controls=read_review_observations(current,self.contexts[-1])
            self.reviews.append(review);self.controls.extend(controls)
        self.originals.append(current);self.contexts.append(ProposalContext(current,snapshot(self.root)))
