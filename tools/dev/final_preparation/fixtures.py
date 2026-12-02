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
STAMP = '2026-01-01T00:00:00Z'


def token(number):
    alphabet = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
    require(type(number) is int and 0 <= number < 2**128, 'fixture_identity_range')
    digits = ''
    for _ in range(26):
        digits = alphabet[number % 32] + digits
        number //= 32
    return digits


def identity(prefix, number):
    return 'SR-' + prefix + '-' + token(number)


def common(kind, prefix, number):
    actor = dict(actor_type='tool', actor_id='specroad.benchmark.synthetic')
    return dict(schema_version='0.3.0' if kind in ('implementation_plan', 'plan_entry') else '0.2.0',
        id=identity(prefix, number), id_scheme='random128-v1', artifact_type=kind,
        title='Synthetic benchmark ' + str(number), maturity='draft', revision=1,
        created_at=STAMP, updated_at=STAMP, created_by=actor, updated_by=actor,
        relations=[], extensions={}, language='de-DE')


def records(artifacts, relations, normative_bytes):
    require(all(type(v) is int and v >= 0 for v in (artifacts, relations, normative_bytes))
            and artifacts >= 2, 'invalid_fixture_dimensions')
    count = artifacts - 1
    require(relations <= count * (count - 1) // 2, 'insufficient_distinct_acyclic_edges')
    document = common('document', 'DOC', 0)
    document.update(purpose='Synthetic performance fixture', audience='Measurement operators',
                    document_role='primary_specification', render_policy={})
    values = [document]
    for n in range(1, count + 1):
        value = common('requirement', 'REQ', n)
        value.update(requirement_kind='functional', normative_force='must', statement='Das System speichert Daten.',
            priority='mandatory', criticality='normal', implementation_status='not_started',
            verification_plan_status='not_planned')
        values.append(value)
    # Short acyclic edges first, with exact cardinality and no quadratic scan.
    remaining = relations
    for distance in range(1, count):
        if not remaining:
            break
        for n in range(distance + 1, count + 1):
            if not remaining:
                break
            values[n]['relations'].append(dict(relation_id='REL-' + token(relations - remaining + 1),
                id_scheme='random128-v1', type='refines', target=identity('REQ', n-distance),
                external_identities=[], extensions={}))
            remaining -= 1
    base = sum(len(jcs(v)) for v in values)
    require(normative_bytes == 0 or normative_bytes >= base, 'normative_byte_target_too_small')
    padding, extra = divmod(max(0, normative_bytes-base), count)
    for i, value in enumerate(values[1:]):
        value['statement'] += 'x' * (padding + (i < extra))
    return values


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
    config = project_configuration('Synthetic benchmark', 'specroad-benchmark-v1', registry, packages).data
    if plans:
        config['schema_version'] = '0.3.0'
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
