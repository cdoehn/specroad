"""Deterministic native benchmark inputs, separate from ordinary test fixtures."""
from specroad.authoring._initial_content import distribution_content, project_configuration, initial_directories
from specroad.graph.plan_bindings import requirement_contexts
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.storage.plan_authoring_edits import render_plan_sources
from specroad.storage.record_artifact import RecordArtifact
from specroad.storage.requirement import RequirementArtifact

from .files import destination, digest, encoded, inventory, require, write


PRESETS = {
    'standard-small': dict(artifacts=1000, relations=5000, normative_bytes=10 * 1024**2),
    'standard-large': dict(artifacts=10000, relations=50000, normative_bytes=100 * 1024**2),
    'plans-many': dict(artifacts=129, relations=0, normative_bytes=0, plans=256, depth=4, overlap=16),
    'plans-deep': dict(artifacts=9, relations=0, normative_bytes=0, plans=2, depth=1100, overlap=4),
    'plans-overlap': dict(artifacts=1001, relations=0, normative_bytes=0, plans=2, depth=2, overlap=50),
}
from .fixture_records import token, identity, common, records


def plan_groups(requirements, plans, depth, overlap):
    require(all(type(n) is int and n >= 0 for n in (plans, depth, overlap))
            and (not plans or depth > 0 and 0 < overlap <= len(requirements)), 'invalid_plan_dimensions')
    contexts = requirement_contexts(requirements)
    groups = []
    for p in range(plans):
        plan = common('implementation_plan', 'IPLAN', p+1)
        plan.update(display_id='P'+str(p+1), description='Synthetic plan.\n', format='plan-markdown-v1',
            scope=dict(scope_version='scope-v1', scope_kind='explicit',
                       selector=dict(artifact_ids=sorted(r['id'] for r in requirements),resource_ids=[]), configuration_id=None,
                       closure_profile='core-closure-v1', boundary_policy='closed'),
            children=[identity('PENTRY', p*depth+1)], prerequisites=[], coverage_claims=[])
        group = [plan]
        for d in range(depth):
            n = p*depth+d+1
            entry = common('plan_entry', 'PENTRY', n)
            entry.update(display_id='E'+str(n), description='Synthetic work.\n', plan_id=plan['id'],
                parent_id=plan['id'] if d == 0 else identity('PENTRY', n-1),
                parent_relation_id='REL-'+token(10**9+n), implemented=False,
                entry_kind='stage' if d < depth-1 else 'commit', work_kind='implementation',
                children=[identity('PENTRY',n+1)] if d < depth-1 else [], prerequisites=[], requirement_bindings=[])
            if d == depth-1:
                for i, req in enumerate(requirements[:overlap]):
                    context = contexts[req['id']][0]
                    entry['requirement_bindings'].append(dict(relation_id='REL-'+token(2*10**9+p*overlap+i),
                        requirement_id=req['id'], requirement_revision=context.revision,
                        requirement_context_sha256=context.context_sha256, contribution='partial'))
                if p:
                    entry['prerequisites'] = [dict(relation_id='REL-'+token(3*10**9+p),
                        plan_id=identity('IPLAN',p), entry_id=identity('PENTRY',p*depth))]
            group.append(entry)
        groups.append(group)
    return groups


def generate(output, *, artifacts, relations, normative_bytes, plans=0, depth=0, overlap=0):
    """Publish a new deterministic fixture; no tests, measurement or approval."""
    values = records(artifacts, relations, normative_bytes)
    groups = plan_groups(values[1:], plans, depth, overlap)
    registry, _, packages, resources = distribution_content()
    config = project_configuration('Synthetic benchmark', 'specroad-benchmark-v1', registry, packages,
                                   schema_version='0.3.0' if plans else '0.2.0').data
    dimensions = dict(artifacts=artifacts, relations=relations, normative_bytes=normative_bytes,
                      plans=plans, depth=depth, overlap=overlap)
    with destination(output) as stage:
        project = stage / 'project'
        project.mkdir()
        for name in sorted(initial_directories()):
            (project/name).mkdir(parents=True,exist_ok=True)
        write(project, 'specroad.json', jcs(config))
        for name, raw in sorted(resources.items()):
            write(project, name, raw)
        for value in values:
            path = artifact_path(value['artifact_type'], value['id'], 'SR')
            raw = jcs(value)
            if value['artifact_type'] == 'requirement':
                RequirementArtifact(raw, path=path)
            else:
                RecordArtifact(raw, expected_type=value['artifact_type'], path=path)
            write(project, path, raw)
        for source in render_plan_sources((), groups, id_prefix='SR'):
            write(project, source.path, source.source_bytes)
        files = inventory(project)
        manifest = dict(format_version=1, kind='specroad-benchmark-fixture', generator='native-v1',
            dimensions=dimensions, record_count=len(values), plan_projection_count=plans*(depth+1),
            normative_bytes=sum(v['size'] for p,v in files.items() if p.startswith('spec/')),
            files=files, fixture_sha256=digest(encoded(files)), synthetic=True, release_accepted=False)
        write(stage, 'fixture.json', encoded(manifest))
    return manifest
