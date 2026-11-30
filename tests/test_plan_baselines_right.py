"""21.q.R: archive corruption, alternative paths and current native evidence."""
from base64 import b64decode
from hashlib import sha256
import pytest
from specroad.archive.objects import SnapshotObject
from specroad.archive.verification import verify_baseline_objects, verify_baseline_snapshot
from specroad.archive.project_snapshot import build_project_baseline_manifest
from specroad.changes import TargetModel
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.planning import ReleaseReadinessContext, assess_release_readiness, resolve_release_scope
from specroad.planning.plan_coverage import assess_release_plan_coverage
from specroad.planning.readiness_work import resume_release_readiness_context
from specroad.storage.plan_markdown import parse_plan
from specroad.validation import validate_model
from support.plan_baselines import supplied, bindings, operation, release_case, RELEASE, BASELINE
from support.plan_coverage import pair, requirement, binding
from support.plan_graph import aid, edge
from support.domain import domain_value
from support.read_only import no_write_attempts
from support.records import ref


def archived(model):
    op=operation(model)
    return op['record'], [SnapshotObject(b64decode(o['bytes_base64'])) for o in op['objects']]


@pytest.mark.parametrize('change', ['projection_missing','projection_hash','projection_id',
    'version','source_path','path','media_type','owner','extra_field','duplicate_carrier'])
def test_archive_reader_rejects_unbound_or_incomplete_carrier_metadata(change):
    model=supplied([], [pair(10,[])])
    record,objects=archived(model)
    row=next(r for r in record['manifest'] if r['role']=='plan_source')
    if change=='projection_missing': row['projections'].pop()
    elif change=='projection_hash': row['projections'][0]['sha256']='0'*64
    elif change=='projection_id': row['projections'][0]['id']=aid('IPLAN',99)
    elif change=='version': row['version']='plan-markdown-v2'
    elif change=='source_path': row['source_path']='plans/SR-IPLAN-'+ '0'*26 +'.md'
    elif change=='path': row['path']='other.md'
    elif change=='media_type': row['media_type']='application/json'
    elif change=='owner': row['id']=aid('IPLAN',99)
    elif change=='extra_field': row['current']=True
    else: record['manifest'].append(dict(row))
    with no_write_attempts(), pytest.raises(ModelError):
        verify_baseline_objects(canonical_json_bytes(record),objects)


def test_archive_reader_requires_original_bytes_even_when_projection_values_are_unchanged():
    model=supplied([], [pair(10,[])])
    record,objects=archived(model)
    row=next(r for r in record['manifest'] if r['role']=='plan_source')
    # Different legal whitespace preserves semantic projection values but is
    # still a different carrier. It cannot satisfy the recorded object address.
    changed=[SnapshotObject(o.content+b'\n') if o.reference.path==row['object_path'] else o for o in objects]
    with no_write_attempts(), pytest.raises(ModelError,match='snapshot_referenced_object_missing'):
        verify_baseline_objects(canonical_json_bytes(record),changed)
    assert verify_baseline_objects(canonical_json_bytes(record),objects)['snapshot_integrity_verified']


def test_changed_archived_carrier_cannot_use_the_live_original_as_fallback(tmp_path):
    from support.model import put
    from specroad.security import ProjectBoundary
    root=tmp_path/'archive';root.mkdir()
    model=supplied([], [pair(10,[])])
    record,objects=archived(model)
    for item in objects: put(root,item.reference.path,item.content)
    source=model.plan_sources[0];put(root,source.path,source.source_bytes)
    row=next(r for r in record['manifest'] if r['role']=='plan_source')
    (root/row['object_path']).write_bytes(b'not the archived original')
    with pytest.raises(ModelError):
        verify_baseline_snapshot(ProjectBoundary(root),canonical_json_bytes(record))
    assert (root/source.path).read_bytes()==source.source_bytes


def test_alternative_full_path_satisfies_release_while_another_path_is_stale():
    req=requirement(1)
    p,e=pair(10,[req],[binding(req,1,full=True)],implemented=True)
    q,f=pair(11,[req],[binding(req,2,full=True)],implemented=True)
    f['requirement_bindings'][0]['requirement_context_sha256']='0'*64
    model=supplied([req],[(p,e),(q,f)])
    policy={'format_version':'1.1.0','blocker_decisions':[],
        'planning_coverage':{'plan_ids':[q['id'],p['id']],'mode':'implemented_full'}}
    observed=assess_release_plan_coverage(model,policy,[req['id']])
    assert observed['planning_satisfied'] and observed['findings']==[]
    assert observed['observation']['counts']['review_needed']==1
    assert len(observed['observation']['full_paths'])==2
    assert observed['observation']['counts']['implemented_full']==1
    assert not observed['release_authorized']


@pytest.mark.parametrize('change,mode', [('unchecked','implemented_full'),
    ('stale_revision','current_full'),('stale_context','current_full'),('unassigned','current_full')])
def test_checked_or_claimed_coverage_cannot_replace_current_full_paths(change,mode):
    req=requirement(1)
    p,e=pair(10,[req],[binding(req,1,full=True)],implemented=True)
    if change=='unchecked': e['implemented']=False
    elif change=='stale_revision': req['revision']+=1
    elif change=='stale_context': req['statement']='Changed normative requirement'
    else: e['requirement_bindings']=[]
    model=supplied([req],[(p,e)])
    policy={'format_version':'1.1.0','blocker_decisions':[],
        'planning_coverage':{'plan_ids':[p['id']],'mode':mode}}
    report=assess_release_plan_coverage(model,policy,[req['id']])
    assert not report['planning_satisfied']
    assert {'artifact_id':req['id'],'reason':'planning_'+mode+'_missing'} in report['findings']


def test_release_obligations_are_distinct_from_larger_explicit_plan_scope():
    one,two=requirement(1),requirement(2)
    p,e=pair(10,[one,two],[binding(one,1,full=True)],implemented=True)
    policy={'format_version':'1.1.0','blocker_decisions':[],
        'planning_coverage':{'plan_ids':[p['id']],'mode':'implemented_full'}}
    report=assess_release_plan_coverage(supplied([one,two],[(p,e)]),policy,[one['id']])
    assert report['planning_satisfied']
    assert report['required_requirement_ids']==[one['id']]
    assert report['observation']['current_full_percent']==50
    assert report['observation']['requirement_sets']['unassigned']==[two['id']]
    empty=supplied([], [pair(10,[])])
    observed=assess_release_plan_coverage(empty,policy,[])
    assert observed['observation']['current_full_percent'] is None
    assert observed['required_requirement_ids']==[] and not observed['release_authorized']


@pytest.mark.parametrize('change', ['old_version','duplicate','missing','mode','unknown','legacy'])
def test_planning_policy_is_explicit_versioned_and_closed(change):
    model,req,p,e=release_case(mode='current_full')
    policy=next(v for v in model.artifacts if v['id']==RELEASE)['readiness_policy']
    if change=='old_version':policy['format_version']='1.0.0'
    elif change=='duplicate':policy['planning_coverage']['plan_ids']*=2
    elif change=='missing':policy['planning_coverage']['plan_ids']=[]
    elif change=='mode':policy['planning_coverage']['mode']='checkbox_percent'
    elif change=='unknown':policy['planning_coverage']['passed']=True
    else:policy.pop('format_version')
    with no_write_attempts(),pytest.raises(ModelError):
        assess_release_plan_coverage(model,policy,[req['id']])


def test_selected_missing_plan_is_an_explicit_negative_observation():
    req=requirement(1)
    policy={'format_version':'1.1.0','blocker_decisions':[],
        'planning_coverage':{'plan_ids':[aid('IPLAN',99)],'mode':'current_full'}}
    observed=assess_release_plan_coverage(supplied([req]),policy,[req['id']])
    assert not observed['planning_satisfied'] and observed['findings']
    assert observed['observation'] is None


def test_native_configuration_dependency_failure_is_not_hidden_by_archival_carrier_copy():
    from test_configuration_scope import configuration,condition
    cfg=configuration();req=requirement(1);req['applicability']=condition('windows')
    p,e=pair(10,[req],[binding(req,1,full=True)])
    model=supplied([cfg,req],[(p,e)])
    with no_write_attempts(),pytest.raises(ModelError,match='baseline_configuration_dependency_excluded'):
        build_project_baseline_manifest(model,baseline_id=BASELINE,configuration_id=cfg['id'])


def test_configured_validation_includes_original_plan_projections_and_source_hash():
    from test_configuration_scope import configuration
    cfg=configuration();p,e=pair(10,[]);model=supplied([cfg],[(p,e)])
    report=validate_model(model.documents,plan_sources=model.plan_sources,
        profile=model.profile,configuration_id=cfg['id']).data
    assert report['selected_configuration']['configuration_id']==cfg['id']
    assert {p['id'],e['id'],cfg['id']}==set(report['identified_ids'])
    assert report['plan_sources'][0]['sha256']==model.plan_sources[0].file_sha256
    assert not report['approval_granted']


def test_saved_readiness_rechecks_plan_original_and_rejects_changed_carrier():
    model,req,p,e=release_case(mode='implemented_full')
    context=ReleaseReadinessContext(model,RELEASE,scope_bindings=bindings(model),
        evaluated_at='2026-11-29T00:00:00Z')
    raw=context.work_input;digest=sha256(raw).hexdigest()
    restored=resume_release_readiness_context(model,raw,expected_sha256=digest,scope_bindings=bindings(model))
    assert restored.input_sha256==context.input_sha256
    assert not assess_release_readiness(restored).data['ready']
    source=model.plan_sources[0]
    changed=TargetModel(model.configuration_bytes,model.binding,model.documents,profile=model.profile,
        resource_files=model.resource_files,plan_sources=[parse_plan(source.source_bytes+b'\n',path=source.path)])
    with pytest.raises(ModelError,match='readiness_work_observation_changed'):
        resume_release_readiness_context(changed,raw,expected_sha256=digest,scope_bindings=bindings(changed))


def test_stale_scope_provider_is_rejected_after_original_plan_changes():
    model,req,p,e=release_case(mode='current_full');old=bindings(model)
    source=model.plan_sources[0]
    changed=TargetModel(model.configuration_bytes,model.binding,model.documents,profile=model.profile,
        resource_files=model.resource_files,plan_sources=[parse_plan(source.source_bytes+b'\n',path=source.path)])
    with no_write_attempts(),pytest.raises(ModelError,match='verification_scope_source_binding_mismatch'):
        resolve_release_scope(changed,RELEASE,scope_bindings=old)


def test_all_checked_plan_keeps_unimplemented_task_and_missing_verification_negative():
    model,req,p,e=release_case(mode='implemented_full')
    release=next(v for v in model.artifacts if v['id']==RELEASE)
    task=domain_value('task',id=ref('TASK'))
    req['relations'].append(edge(7200,'implemented_by',task['id']))
    e['requirement_bindings']=[binding(req,1,full=True)]
    model=supplied([release,req,task],[(p,e)])
    context=ReleaseReadinessContext(model,RELEASE,scope_bindings=bindings(model),
        evaluated_at='2026-11-29T00:00:00Z')
    assert task['id'] in context.data['binding']['release_scope']['artifact_ids']
    report=assess_release_readiness(context).data
    gates={g['gate_id']:g for g in report['gates']}
    assert not report['ready'] and len(gates)==8
    assert gates['implementation']['status']!='passed'
    assert gates['verification']['status']!='passed'
    planning=[b['planning_coverage'] for b in gates['coverage']['evidence_bindings'] if 'planning_coverage' in b]
    assert planning[0]['planning_satisfied'] and not planning[0]['release_authorized']


def test_entry_selection_keeps_weak_boundary_hash_beside_complete_plan_carrier():
    import json
    from specroad.graph.scope_descriptors import ScopeDescriptor
    from specroad.graph.scope_seeds import resolve_scope_seeds
    from specroad.graph.scope_closure import resolve_scope_closure
    from specroad.archive.baseline import build_baseline_manifest
    from specroad.model.canonical import canonical_json_sha256
    from support.targets import SCOPE
    outside=requirement(1);p,e=pair(10,[])
    e['relations']=[edge(7300,'conflicts_with',outside['id'])]
    model=supplied([outside],[(p,e)]);deps=bindings(model)
    desc=ScopeDescriptor({**SCOPE,'scope_kind':'explicit','boundary_policy':'partial',
        'selector':{'artifact_ids':[e['id']],'resource_ids':[]}})
    seeds=resolve_scope_seeds(desc,deps.inventory);closure=resolve_scope_closure(seeds,deps)
    assert set(closure.artifact_ids)=={p['id'],e['id']}
    boundary,=closure.boundary_references
    assert boundary.data['source_id']==e['id'] and boundary.data['target_id']==outside['id']
    assert boundary.data['origin_target_sha256']==canonical_json_sha256(outside)
    resources={r.data.get('path') or r.data['id']+'@'+r.data['version']:r for r in model.resources}
    payloads={}
    for key in closure.resource_ids:
        data=resources[key].data
        path=data.get('path') or next(d.path for d in model.resource_files
            if json.loads(d.content).get('profile_id')==data['id'])
        payloads[key]=(path,model.source_files[path])
    with no_write_attempts():
        snapshot=build_baseline_manifest(model.configuration,model.binding,closure,deps,
            baseline_kind='working',effective_profile=model.profile,
            resource_payloads=payloads,attachment_payloads={})
    assert snapshot.data['boundary_references']==[boundary.data]
    row,=[r for r in snapshot.data['manifest'] if r['role']=='plan_source']
    assert {v['id'] for v in row['projections']}=={p['id'],e['id']}
    assert not any(r.get('id')==outside['id'] for r in snapshot.data['manifest'])


def test_roadmap_explanation_returns_plan_scheduling_and_exact_original_binding():
    from specroad.planning.explanation import explain_roadmap
    model,req,p,e=release_case()
    model=TargetModel(canonical_json_bytes({**model.configuration.data,
        'resource_limits':{'trace_depth':8}}),model.binding,model.documents,
        profile=model.profile,resource_files=model.resource_files,plan_sources=model.plan_sources)
    with no_write_attempts():
        data=explain_roadmap(model,e['id']).data
    entry=next(r for r in data['artifacts'] if r['artifact_id']==e['id'])
    assert entry['plan_source']['byte_sha256']==model.plan_sources[0].file_sha256
    assert entry['stored']['implemented'] is True
    assert any(r['type']=='scheduled_for' and r['target_id']==RELEASE for r in data['relations'])
    assert not data['verification_evaluated'] and not data['approval_granted']
