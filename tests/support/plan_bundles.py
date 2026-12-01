"""Independent native carriers in complete and deliberately partial projects."""
import json
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.graph.scope_descriptors import ScopeDescriptor
from specroad.authoring._inspection_snapshot import InspectionSnapshot
from support.plan_sources import small_source, block
from support.plan_coverage import pair
from support.plan_graph import edge
from support.domain import domain_value
from support.model import put
from support.records import ref
from support.targets import SCOPE
from test_proposal_basis import project as ordinary_project


def snapshot(root):
    return InspectionSnapshot(root, None, include_archive_objects=True, include_plan_sources=True).model


def project(root, *, partial=False, reviewed=False, bundled=True, artifacts=None):
    ordinary_project(root, bundled=bundled, artifacts=artifacts)
    config=json.loads((root/'specroad.json').read_bytes()); config['schema_version']='0.3.0'
    config['validation_policy']['minimum_human_proposal_approvals']=1
    put(root,'specroad.json',jcs(config))
    raw,p,e=small_source(description='Exact native <!-- preserved -->\n\n', entry_body='```sh\n# passive example\n```\n')
    if partial:
        release=domain_value('release',id=ref('REL'))
        e['relations']=[edge(8550,'scheduled_for',release['id'])]
        outside,other=pair(855,[])
        # Native LF bodies must terminate before the next heading and EOF.
        outside['description']+='\n\n'
        other['description']+='\n'
        if reviewed:
            e['relations'].insert(0,edge(8551,'duplicates',other['id']))
            from test_relation_review_status import review
            evidence=review(e,other)
            put(root,artifact_path('relation_review',evidence['id'],'SR'),jcs(evidence))
        # Preserve native text/metadata spelling independently of the serializer.
        raw=block('# ['+p['display_id']+'] '+p['title'],p,p['description'])+block(
            '## [ ] ['+e['display_id']+'] '+e['title'],e,e['description'])
        foreign=block('# ['+outside['display_id']+'] '+outside['title'],outside,outside['description'])+block(
            '## [ ] ['+other['display_id']+'] '+other['title'],other,other['description'])
        put(root,artifact_path('implementation_plan',outside['id'],'SR'),foreign)
        put(root,artifact_path('release',release['id'],'SR'),jcs(release))
    put(root,artifact_path('implementation_plan',p['id'],'SR'),raw)
    return snapshot(root)


def selection():
    return ScopeDescriptor({**SCOPE,'scope_kind':'release','selector':{'release_id':ref('REL')},'boundary_policy':'partial'})
