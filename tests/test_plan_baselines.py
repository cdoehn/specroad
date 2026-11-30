"""21.q.W: whole native carriers, selected variants and additive Release gates."""
from base64 import b64decode
from hashlib import sha256
import json
import pytest
from specroad.archive.project_snapshot import build_project_baseline_manifest
from specroad.archive.verification import verify_baseline_objects
from specroad.archive.objects import SnapshotObject
from specroad.archive.baseline import build_baseline_manifest
from specroad.graph.scope_descriptors import ScopeDescriptor
from specroad.graph.scope_seeds import resolve_scope_seeds
from specroad.graph.scope_closure import resolve_scope_closure
from specroad.model.canonical import canonical_json_bytes
from specroad.planning import resolve_release_scope, project_roadmap, ReleaseReadinessContext, assess_release_readiness
from specroad.planning.plan_coverage import assess_release_plan_coverage
from support.plan_baselines import supplied, bindings, operation, release_case, BASELINE, RELEASE
from support.plan_coverage import pair, requirement
from support.plan_graph import aid, edge
from support.targets import SCOPE
from support.read_only import no_write_attempts
from support.records import record_value, ref
from support.domain import domain_value


def test_whole_project_archives_one_original_carrier_and_reconstructs_every_projection():
    p,e = pair(10, [])
    model = supplied([], [(p,e)])
    with no_write_attempts():
        snap = build_project_baseline_manifest(model, baseline_id=BASELINE)
        op = operation(model)
        proof = verify_baseline_objects(canonical_json_bytes(op['record']),
            [SnapshotObject(b64decode(o['bytes_base64'])) for o in op['objects']])
    rows = snap.data['manifest']
    row, = [r for r in rows if r['role'] == 'plan_source']
    source, = model.plan_sources
    assert row['id'] == p['id'] and row['version'] == 'plan-markdown-v1'
    assert row['source_path'] == row['path'] == source.path
    assert row['sha256'] == sha256(source.source_bytes).hexdigest()
    assert row['size'] == len(source.source_bytes) and row['media_type'] == 'text/markdown'
    assert {x['id'] for x in row['projections']} == {p['id'], e['id']}
    assert not [r for r in rows if r['role'] == 'artifact']
    assert next(o.content for o in snap.objects if o.reference.path == row['object_path']) == source.source_bytes
    assert proof['snapshot_integrity_verified'] and proof['checked_artifacts'] == 2
    assert proof['model_root_sha256'] == model.manifest(model.artifacts, SCOPE).sha256
    assert not proof['release_authorized'] and not proof['full_validation_passed']


def test_entry_scope_keeps_the_complete_carrier_and_separate_seed_selection():
    p,e = pair(10, []); _, sibling = pair(11, [])
    sibling.update(plan_id=p['id'], parent_id=p['id'])
    model = supplied([], [(p,[e,sibling])])
    deps = bindings(model)
    desc = ScopeDescriptor({**SCOPE, 'scope_kind':'explicit',
        'selector': {'artifact_ids':[e['id']], 'resource_ids':[]}})
    seeds = resolve_scope_seeds(desc, deps.inventory)
    closure = resolve_scope_closure(seeds, deps)
    resources = {r.data.get('path') or r.data['id']+'@'+r.data['version']: r for r in model.resources}
    payloads = {}
    for key in closure.resource_ids:
        resource = resources[key]
        path = resource.data.get('path') or next(d.path for d in model.resource_files
            if json.loads(d.content).get('profile_id') == resource.data['id'])
        payloads[key] = (path, model.source_files[path])
    with no_write_attempts():
        snap = build_baseline_manifest(model.configuration, model.binding, closure, deps,
            baseline_kind='working', effective_profile=model.profile,
            resource_payloads=payloads, attachment_payloads={})
    assert seeds.artifact_ids == (e['id'],)
    assert set(closure.artifact_ids) == {p['id'],e['id'],sibling['id']}
    assert snap.data['scope_descriptor'] == desc.data
    row, = [r for r in snap.data['manifest'] if r['role'] == 'plan_source']
    assert len(row['projections']) == 3
    assert next(o.content for o in snap.objects if o.reference.path == row['object_path']) == model.plan_sources[0].source_bytes


def test_configured_project_preserves_original_plan_and_native_selected_requirements():
    from test_configuration_scope import condition, configuration
    cfg = configuration()
    linux, windows = requirement(1), requirement(2)
    linux['applicability'], windows['applicability'] = condition('linux'), condition('windows')
    p,e = pair(10, [])
    model = supplied([cfg,linux,windows], [(p,e)])
    snap = build_project_baseline_manifest(model, baseline_id=BASELINE, configuration_id=cfg['id'])
    assert {r['id'] for r in snap.data['manifest'] if r['role']=='artifact'} == {cfg['id'],linux['id']}
    row, = [r for r in snap.data['manifest'] if r['role']=='plan_source']
    assert next(o.content for o in snap.objects if o.reference.path==row['object_path']) == model.plan_sources[0].source_bytes
    op = operation(model, configuration_id=cfg['id'])
    proof = verify_baseline_objects(canonical_json_bytes(op['record']),
        [SnapshotObject(b64decode(o['bytes_base64'])) for o in op['objects']])
    assert proof['snapshot_integrity_verified'] and proof['configuration_binding']['configuration_id'] == cfg['id']


def test_plan_scheduling_has_multiple_direct_release_and_milestone_links():
    one,two,milestone = ref('REL'),ref('REL','2'),ref('MS')
    p,e = pair(10, [])
    p['relations'] = [edge(8000,'scheduled_for',one),edge(8001,'scheduled_for',two)]
    e['relations'] = [edge(8002,'scheduled_for',milestone)]
    values = [domain_value('release',id=one),domain_value('release',id=two),
        domain_value('milestone',id=milestone,relations=[edge(8003,'part_of',one)])]
    model = supplied(values,[(p,e)])
    with no_write_attempts():
        report = project_roadmap(model).data
        scope = resolve_release_scope(model,one,scope_bindings=bindings(model)).data
    items = {r['artifact_id']:r for r in report['items']}
    assert items[p['id']]['scheduled_for_ids'] == sorted([one,two])
    assert items[e['id']]['scheduled_for_ids'] == [milestone]
    assert items[e['id']]['plan_source']['byte_sha256'] == model.plan_sources[0].file_sha256
    assert {p['id'],e['id']} <= set(scope['seed_artifact_ids'])
    assert {p['id'],e['id'],one,two,milestone} == set(scope['artifact_ids'])
    assert not scope['release_readiness_evaluated'] and not report['approval_granted']


@pytest.mark.parametrize('mode', ['current_full','implemented_full'])
def test_explicit_plan_coverage_uses_native_current_paths_without_release_authority(mode):
    model,req,p,e = release_case(mode=mode)
    policy = next(v for v in model.artifacts if v['id']==RELEASE)['readiness_policy']
    observation = assess_release_plan_coverage(model,policy,[RELEASE,req['id'],p['id'],e['id']])
    assert observation['planning_satisfied'] and observation['findings']==[]
    assert observation['required_requirement_ids']==[req['id']]
    assert observation['observation']['counts'][mode]==1
    assert not observation['release_authorized'] and not observation['verification_evaluated']
    assert assess_release_plan_coverage(model,{'format_version':'1.0.0','blocker_decisions':[]},[req['id']]) is None


def test_all_checked_entries_do_not_supply_missing_release_verification_or_approval():
    model,req,p,e = release_case(mode='implemented_full')
    context = ReleaseReadinessContext(model,RELEASE,scope_bindings=bindings(model),
        evaluated_at='2026-11-29T00:00:00Z')
    assert context.data['scope_error'] is None
    report = assess_release_readiness(context).data
    assert not report['ready']
    gates = {g['gate_id']:g for g in report['gates']}
    observation, = [r['planning_coverage'] for r in gates['coverage']['evidence_bindings'] if 'planning_coverage' in r]
    assert observation['planning_satisfied']
    assert gates['verification']['status'] != 'passed' and gates['approval']['status'] != 'passed'
    assert {v['id']:v for v in model.artifacts}[e['id']]['implemented'] is True


def test_working_baseline_publishes_and_materializes_native_original_without_json_shadow(tmp_path):
    from test_baseline_creation import project, plan_for, apply
    from specroad.changes import TargetModel
    from specroad.model.paths import artifact_path
    from support.model import put
    from specroad.archive.materialization import _snapshot
    from specroad.security import ProjectBoundary
    root = tmp_path / 'project'
    original = project(root)
    p,e = pair(10, [])
    source = supplied([], [(p,e)]).plan_sources[0]
    model = TargetModel(canonical_json_bytes({**original.configuration.data, 'schema_version':'0.3.0'}),
        original.binding, original.documents, profile=original.profile,
        resource_files=original.resource_files, plan_sources=[source])
    for path,raw in model.source_files.items():
        put(root,path,raw)
    before = model.source_files
    plan = plan_for(model)
    result = apply(plan,model)
    assert result['write_state'] == 'committed' and result['completion']['current_target_verified']
    record = plan.data['operations'][0]['record']
    assert (root / artifact_path('baseline',BASELINE,'SR')).read_bytes() == canonical_json_bytes(record)
    assert all((root/path).read_bytes() == raw for path,raw in before.items())
    row, = [r for r in record['manifest'] if r['role']=='plan_source']
    assert (root/row['object_path']).read_bytes() == source.source_bytes
    assert {r['id'] for r in record['manifest'] if r['role']=='artifact'} == {original.artifacts[0]['id']}
    snapshot = _snapshot(ProjectBoundary(root), canonical_json_bytes(record),
                         default_locale='und', generated_path='generated')
    assert snapshot[2][source.path] == source.source_bytes
