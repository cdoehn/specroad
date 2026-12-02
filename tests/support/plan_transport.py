"""Real public PH roundtrip fixtures; all host setup is test-local."""
from hashlib import sha256
from pathlib import Path
from specroad.proposals import Proposal, prepare_proposal_for_model
from support.plan_bundles import project, snapshot
from support.domain import domain_value
from support.records import record_value
from support.plan_proposals import program
from support.transport_outbound import register, request, run_request
from support.transport_opening import opening_request, offline
from support.transport_return import offline_program, offline_export


def origin(root,distribution,*,route=0,subproject=False,python=None):
    repository=root/'repository';repository.mkdir()
    model=repository/'model' if subproject else repository
    # The returned Proposal qualifies the complete project, including its document.
    project(model,bundled=False,artifacts=[record_value('document'), domain_value('goal')])
    register(root,repository,python=python)
    value=request(root,model,distribution[1])
    response=run_request(root,value,source=distribution[route],python=python);assert response['code']==0,response
    return dict(source=root/'output/handoff.zip',runtime=Path(value['options']['--patchharbor-pyz']),
                origin=model,repository=repository)


def returned(root,distribution,*,route=0,subproject=False,relocate=False,python=None):
    host=root/'host';host.mkdir();handoff=origin(host,distribution,route=route,subproject=subproject,python=python)
    remote=root/'remote';remote.mkdir()
    opened=opening_request(remote,handoff,extract=True)
    result=offline(remote,distribution[route],opened,python=python);assert result['code']==0,result
    sandbox=remote/'sandbox'
    if relocate:
        destination=remote/'relocated';sandbox.rename(destination);sandbox=destination
    supplied,target,requirement=program(snapshot(sandbox/'project'),repeat=True)
    identity=supplied.pop('identity');plan=supplied.pop('change_plan')
    proposal_file=remote/'proposal.json'
    body="""
from specroad.changes import ChangePlan
from specroad.model.identity_values import ArtifactIdentity
from specroad.proposals import prepare_proposal_for_model, ProposalContext
from specroad.proposals.validation import validate_proposal
from specroad.proposals.check import check_proposal_project
from specroad.authoring._inspection_snapshot import InspectionSnapshot
root=Path("""+repr(str(sandbox/'project'))+""")
model=InspectionSnapshot(root,None,include_archive_objects=True,include_plan_sources=True).model
supplied="""+repr(supplied)+"""
supplied['identity']=ArtifactIdentity("""+repr(identity.id)+""",'random128-v1','proposal','SR')
supplied['change_plan']=ChangePlan("""+repr(plan.source_bytes)+""")
proposal=prepare_proposal_for_model(model,**supplied)
validate_proposal(ProposalContext(proposal.original,model))
path=Path("""+repr(str(proposal_file))+""");path.write_bytes(proposal.source_bytes)
checked=check_proposal_project(root,str(path));assert checked.exit_code==0,checked.as_dict()
print(json.dumps({'path':proposal.original.path}))
"""
    prepared=offline_program(remote,distribution[route],body,python=python)
    proposal=Proposal(proposal_file.read_bytes(),path=prepared['path'])
    output=remote/'output';output.mkdir()
    value={'command_id':'bundle.create','options':{'--project':str(sandbox/'project'),
        '--profile':['ai-runtime'],'--direction':'return','--reference':str(sandbox/'reference/outbound.zip'),
        '--expected-sha256':sha256(handoff['source'].read_bytes()).hexdigest(),'--proposal':str(proposal_file),
        '--patchharbor-pyz':str(sandbox/'runtime/patchharbor-1.8.0.pyz'),
        '--patchharbor-pyz-sha256':sha256(handoff['runtime'].read_bytes()).hexdigest(),
        '--output-root':str(output),'--output':'return.zip','--format':'json'}}
    result=offline_export(remote,distribution[route],value,python=python);assert result['code']==0,result
    return handoff,Path(result['outcome']['result']['file']['path']),proposal,target
