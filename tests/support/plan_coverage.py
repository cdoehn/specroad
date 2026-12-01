"""Independent scope/checkbox fixtures; native review hashes bind actual inputs."""
import json
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.graph.relations import SourceRelations
from specroad.graph.review_context_values import EndpointReviewContext
from support.plan_models import plan, entry, SCOPE
from support.plan_graph import aid
from support.plan_sources import token, block, metadata
from support.domain import domain_value
from support.native_plan_authoring import setup
from support.plan_graph import put_value
from support.model import put
from specroad.model.paths import artifact_path


def requirement(n):
    return domain_value('requirement', id=aid('REQ', 100000+n))


def binding(value, n, *, full=False):
    context = EndpointReviewContext(SourceRelations(jcs(value)))
    return dict(relation_id='REL-'+token(200000+n), requirement_id=value['id'],
        requirement_revision=context.revision, requirement_context_sha256=context.context_sha256,
        contribution='full' if full else 'partial')


def pair(n, requirements, bindings=(), *, implemented=False):
    p=plan(); p.update(id=aid('IPLAN',n), display_id='P'+str(n), children=[aid('PENTRY',n)],
        scope={**SCOPE, 'scope_kind':'explicit', 'selector':{
            'artifact_ids':sorted(r['id'] for r in requirements), 'resource_ids':[]}})
    e=entry(); e.update(id=aid('PENTRY',n), display_id='E'+str(n), plan_id=p['id'],
        parent_id=p['id'], parent_relation_id='REL-'+token(300000+n),
        implemented=implemented, requirement_bindings=list(bindings))
    return p,e


def claim(value, n, contributors):
    b=binding(value,n)
    return {k:v for k,v in b.items() if k not in ('relation_id','contribution')} | dict(
        claim_id=token(400000+n), completeness='full',
        contributors=[dict(plan_id=p['id'],entry_id=e['id']) for p,e in contributors])


def project(root, pairs, requirements, *, bundled=True, artifacts=None, compact=False):
    setup(root,with_plan=False,bundled=bundled,artifacts=artifacts)
    for value in requirements:put_value(root,value)
    for p,e in pairs:
        encoded={v['id']:json.dumps(metadata(v),ensure_ascii=False,separators=(',',':'))
                 for v in (p,e)} if compact else {}
        raw=block('# ['+p['display_id']+'] Plan',p,encoded=encoded.get(p['id']))+block(
            '## ['+('x' if e['implemented'] else ' ')+'] ['+e['display_id']+'] Work',e,encoded=encoded.get(e['id']))
        put(root,artifact_path('implementation_plan',p['id'],'SR'),raw)
    return root
