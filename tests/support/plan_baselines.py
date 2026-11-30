"""Small native archive/Release fixtures; no simulated validation success."""
from specroad.changes import TargetModel
from specroad.model.canonical import canonical_json_bytes
from specroad.model.paths import artifact_path
from specroad.storage.plan_markdown import parse_plan
from specroad.graph.closure_inputs import ClosureBindings, artifact_node, resource_node
from specroad.graph.plan_sources import records as plan_records
from specroad.graph.review_status import RelationReviewStatuses
from specroad.graph.scope_inputs import ScopeSeedInputs, ScopeResource
from specroad.migration.model_inputs import records
from support.plan_sources import block
from support.model import configuration_value
from support.targets import model, ACTOR, TIME, SCOPE
from support.plan_coverage import pair, binding, requirement
from support.plan_graph import aid, edge
from support.records import ref
from support.domain import domain_value

BASELINE = ref('BASE')
RELEASE = ref('REL')


def supplied(values=(), pairs=(), *, root_binding=None):
    base = model(values, config=configuration_value(schema_version='0.3.0'), binding=root_binding)
    sources = []
    for p, entries in pairs:
        entries = [entries] if type(entries) is dict else entries
        raw = block('# ['+p['display_id']+'] Delivery', p, 'Exact original prose.\n\n')
        for e in entries:
            raw += block('## ['+('x' if e['implemented'] else ' ')+'] ['+e['display_id']+'] Work', e,
                         'Exact entry prose.\n\n')
        sources.append(parse_plan(raw, path=artifact_path('implementation_plan', p['id'], 'SR')))
    return TargetModel(base.configuration_bytes, base.binding, base.documents,
        profile=base.profile, resource_files=base.resource_files, plan_sources=sources)


def bindings(model):
    sources = records(model)
    resources = [ScopeResource(r.data.get('path') or r.data['id']+'@'+r.data['version'],
        r.data['kind'], r.data['sha256'],
        r.data.get('version') if r.data['kind'] in ('profile', 'rule', 'mapping') else None,
        active=r.data['kind'] == 'profile') for r in model.resources]
    inventory = ScopeSeedInputs(model.configuration, sources, resources)
    active = {resource_node(r.resource_id) for r in resources if r.active}
    uses = {artifact_node(r.identity.id): set(active) for r in sources}
    uses.update({resource_node(r.resource_id): set() for r in resources})
    for source in model.plan_sources:
        node = resource_node(source.path)
        members = {artifact_node(p.data['id']) for p in source.projections}
        uses[node] = members
        for member in members:
            uses[member].add(node)
    reviews = RelationReviewStatuses(sources)
    return ClosureBindings(inventory, uses={k: tuple(v) for k,v in uses.items()},
        current_reviews={r.relation_id: r.matching_review_ids for r in reviews.statuses}, attachments={})


def operation(model, **options):
    from specroad.changes.baselines import prepare_baseline_operation
    return prepare_baseline_operation(model, baseline_id=BASELINE, name='Native Plan snapshot',
        actor=ACTOR, planned_at=TIME, **options)


def release_case(*, mode=None, implemented=True):
    req = requirement(1)
    req['relations'] = [edge(7100, 'scheduled_for', RELEASE)]
    p,e = pair(10, [req], [binding(req, 1, full=True)], implemented=implemented)
    # Plan and entry have independent stored Release memberships.
    e['relations'] = [edge(7101, 'scheduled_for', RELEASE)]
    policy = {'format_version': '1.0.0', 'blocker_decisions': []}
    if mode is not None:
        policy = {**policy, 'format_version': '1.1.0',
                  'planning_coverage': {'plan_ids': [p['id']], 'mode': mode}}
    release = domain_value('release', id=RELEASE, readiness_policy=policy,
        scope_descriptor={**SCOPE, 'scope_kind': 'release', 'selector': {'release_id': RELEASE}})
    return supplied([release, req], [(p,e)]), req, p, e
