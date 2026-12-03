"""One actual constrained native workflow in an owned synthetic project copy.

This explicit child driver has no scheduler, timeout or test-runner dependency.
All writes require its private scratch/project root and native publication gates.
"""
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition: raise ValueError(reason)


def exercise(distribution, project):
    sys.path.insert(0,str(distribution))
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.changes import PublicationAuthority, prepare_change_plan
    from specroad.cli.application import dispatch_result
    from specroad.cli.commands import builtin_registry
    from specroad.cli.invocation_context import InvocationContextBuilder
    from specroad.model.canonical import canonical_json_bytes as jcs
    from specroad.model.identity_values import ArtifactIdentity
    from specroad.model.paths import artifact_path
    from specroad.proposals import build_proposal_basis, prepare_proposal_for_model
    from specroad.work.open_existing import open_existing_work
    root=Path(project).resolve(strict=True)
    require(root.name=='project' and root.parent.name=='scratch' and Path.cwd()==root.parent,'owned_scratch_required')
    builder=InvocationContextBuilder(publication_authority=PublicationAuthority('synthetic-low-resource','1',lambda request: True))
    import os,resource
    limits=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),address_space_limit_bytes=list(resource.getrlimit(resource.RLIMIT_AS)))
    require(len(limits['cpu_affinity'])==1 and limits['address_space_limit_bytes']==[512*1024**2]*2,'native_process_limits_required')
    reports=[]
    def call(words, *, work=None, project_required=True):
        arguments=list(words)+['--resource-profile','constrained','--metrics','--format','json']
        if project_required: arguments+=['--project',str(root)]
        if work is not None: arguments+=['--work-dir',str(work)]
        result=dispatch_result(arguments,cwd=root.parent,context_builder=builder)
        checkpoints=[]
        while result.exit_code==8:
            require(work is not None and not result.complete and result.result is None,'unbound_continuation')
            previous=open_existing_work(work,registry=builtin_registry()).read().as_dict()
            checkpoints.append(dict(generation=previous['checkpoint_generation'],completed_units=previous['progress']['completed_units']))
            result=dispatch_result(['work','resume',str(work),'--resource-profile','constrained','--metrics','--format','json'],cwd=root.parent)
            if result.exit_code==8:
                current=open_existing_work(work,registry=builtin_registry()).read().as_dict()
                require(current['checkpoint_generation']>previous['checkpoint_generation']
                    and current['progress']['completed_units']>previous['progress']['completed_units'],'work_did_not_advance')
        document=result.as_dict()
        require(result.exit_code==0 and result.complete, 'native_function_failed:'+str(words)+':'+json.dumps(document))
        payload=document['result']
        if result.result_ref is not None:
            result.result_ref.verify()
            payload=json.loads(Path(result.result_ref.path).read_bytes())
        runtime=document['summary']['runtime']
        require(runtime['profile']=='constrained' and runtime['effective_budgets']['memory']['value']==256*1024**2,'wrong_runtime_profile')
        # Resume has its native wrapper; do not mistake an intermediate work
        # description for the complete original command result.
        delivered=payload['data'] if result.command=='work.resume' else payload
        reports.append(dict(command=words[:2],result=document,delivered=delivered,checkpoints=checkpoints))
        return delivered

    model=AuthoringSources(root).model
    requirements=[v['id'] for v in model.artifacts if v['artifact_type']=='requirement']
    plans=sorted((v for v in model.artifacts if v['artifact_type']=='implementation_plan'),key=lambda v:v['id'])
    document=next(v for v in model.artifacts if v['artifact_type']=='document')
    require(requirements and len(plans)>=2,'full_low_resource_fixture_required')
    call(['environment','check'])
    call(['validate'])
    query=call(['query','--type','requirement','--limit',str(len(requirements))])
    require(query['total']==query['returned']==len(requirements) and not query['truncated']
        and {v['id'] for v in query['items']}==set(requirements),'incomplete_low_resource_query')
    rendered=call(['render',document['id'],'--output-format','markdown'])
    require(rendered['rendered']['size']>0,'empty_native_render')
    for name in ('progress','coverage','impact'):
        value=call(['plan',name,plans[0]['id']],work=root.parent/('work-'+name))
        require('observation' in value,'incomplete_plan_observation')
    request=root.parent/'context.json';request.write_bytes(jcs(dict(format_version='plan-context-request-v1',requirement_ids=requirements)))
    context=call(['plan','context','--input',str(request),'--limit','0','--step-wall-ms','1'],work=root.parent/'plan-work')
    require(set(context['context']['selected_requirement_ids'])==set(requirements),'incomplete_plan_context')
    require(reports[-1]['checkpoints'],'real_plan_continuation_required')

    # A passive no-op Proposal still traverses actual full native target gates,
    # all query/render checks, durable Work and result reconstruction.
    basis=build_proposal_basis(model).data
    plan=dict(format_version='1.2.0',metadata_policy_version='change-metadata-v1',
        change_plan_id='low-resource-proposal',request_id='synthetic:low-resource',
        planned_at='2026-01-01T00:00:00Z',actor=dict(actor_type='human',actor_id='synthetic-low-resource'),
        base=basis,operations=[],preconditions=[],result_artifacts=[],
        expected_result=dict(model_root_sha256=basis['model_root_sha256']))
    proposal=prepare_proposal_for_model(model,identity=ArtifactIdentity('SR-PROP-'+'0'*25+'1','random128-v1','proposal','SR'),
        title='Synthetic constrained check',rationale='Native complete target check',change_plan=prepare_change_plan(plan),changes=[])
    # Work must be outside the protected parent of an external Proposal input.
    inputs=root.parent/'inputs';inputs.mkdir()
    proposal_path=inputs/'proposal.json';proposal_path.write_bytes(proposal.original.source_bytes)
    checked=call(['proposal','check',str(proposal_path)],work=root.parent/'proposal-work')
    require(checked['passed'] and checked['full_semantic_validation']
        and all(v['checks_complete'] and v['model_valid'] for v in checked['checks']['validation'].values())
        and not checked['approval_granted'] and not checked['write_authorized'],'incomplete_proposal_check')

    # Complete native CRUD/rebind/check lifecycle on separate generated identities.
    def write_plan(command, target=None, fields=None, extra=()):
        words=command.split('.')+([target] if target is not None else [])
        if fields is not None:
            path=root.parent/'fields.json';path.write_bytes(jcs(fields));words+=['--input',str(path)]
        words+=list(extra)+['--actor-type','human','--actor-id','synthetic-low-resource']
        outcome=call(words)['outcome']
        require(outcome.get('no_change') or outcome['audit']['write_state']=='committed','plan_write_not_committed')
        return outcome
    created=write_plan('plan.create',fields=dict(title='Private constrained plan',display_id='LOW',language='de-DE',scope=plans[0]['scope']))
    new_plan=next(i for i in created['audit']['created_ids'] if '-IPLAN-' in i)
    write_plan('plan.update',new_plan,dict(title='Updated private plan'))
    added=write_plan('plan.entry.add',new_plan,dict(title='Private work',display_id='LOW.1',entry_kind='commit',work_kind='implementation',language='de-DE'))
    entry=next(i for i in added['audit']['created_ids'] if '-PENTRY-' in i)
    write_plan('plan.entry.update',entry,dict(title='Updated private work'))
    write_plan('plan.entry.move',entry,extra=['--target-plan',new_plan,'--parent',new_plan,'--position','0'])
    write_plan('plan.entry.check',entry);write_plan('plan.entry.uncheck',entry)
    bound=next(v for v in AuthoringSources(root).model.artifacts if v['artifact_type']=='plan_entry' and v['requirement_bindings'])
    write_plan('plan.rebind',bound['id'],dict(binding_ids=[bound['requirement_bindings'][0]['relation_id']],reason='Explicit current native binding'))
    write_plan('plan.entry.remove',entry);write_plan('plan.remove',new_plan)
    current=AuthoringSources(root).model
    require(new_plan not in {v['id'] for v in current.artifacts} and entry not in {v['id'] for v in current.artifacts},'removed_identity_still_present')
    call(['validate'])
    # External publication needs a separate root and a relative output path.
    output=root.parent/'bundle-output';output.mkdir()
    bundle=output/'project.zip'
    call(['bundle','create','--scope','project','--output',bundle.name,'--output-root',str(output)])
    from hashlib import sha256
    expected=sha256(bundle.read_bytes()).hexdigest()
    verified=call(['bundle','verify',str(bundle),'--expected-sha256',expected],project_required=False)
    require(verified['model_root_verified'] and verified['external_hash_verified'],'full_bundle_not_verified')
    target=root.parent/'extracted'
    extracted=call(['bundle','extract',str(bundle),'--expected-sha256',expected,'--output',str(target)],project_required=False)
    require(extracted['bootstrap_state']=='complete','incomplete_extraction')
    from specroad.bundles import prepare_project_bundle
    original=prepare_project_bundle(root);reopened=prepare_project_bundle(target)
    require(original.files==reopened.files and original.manifest['bundle_model_root_sha256']==reopened.manifest['bundle_model_root_sha256'],'lossy_full_bundle_roundtrip')
    return dict(format_version=1,kind='specroad-low-resource-functions',complete=True,
        requirement_count=len(requirements),plan_write_commands=sorted({r['result']['command'] for r in reports if r['result']['command'].startswith('plan.') and r['result']['command'] not in ('plan.context','plan.progress','plan.coverage','plan.impact')}),
        process_limits=limits,results=reports,roundtrip_sha256=expected,host_memory_limit_verified=False,
        final_acceptance='pending',release_accepted=False)


if __name__=='__main__':
    print(json.dumps(exercise(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
