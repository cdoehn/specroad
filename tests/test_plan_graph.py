"""21.f.W: native shared edges, inverse traces, reviews and separated statuses."""
import json
from hashlib import sha256
import pytest
from specroad.storage.project import ProjectSource
from specroad.storage.relation_index import build_project_relation_index, read_project_relation_views
from specroad.graph.review_context_values import EndpointReviewContext
from specroad.model.canonical import canonical_json_sha256
from specroad.authoring.project_sources import AuthoringSources
from specroad.authoring.review_status import relation_review_status
from specroad.changes.review_record import review_context
from specroad.query.trace import trace_artifact
from specroad.query.show import show_artifact
from support.plan_graph import project, aid, edge, carrier, put_value
from support.plan_sources import token
from support.native_plan_authoring import call
from support.read_only import inventory, no_write_attempts


def test_shared_inventory_has_exact_stored_edges_and_one_carrier_binding(tmp_path):
    path,tasks,req=project(tmp_path);source=ProjectSource(tmp_path);before=inventory(tmp_path)
    with no_write_attempts():
        index=build_project_relation_index(source)
        rows={(e.source.id,e.relation.type,e.target.id,e.relation.identity.id)
            for e in index.adjacency.references.relations if e.source.artifact_type in ('implementation_plan','plan_entry')}
        assert rows=={(aid('IPLAN',10),'contains',aid('PENTRY',n),'REL-'+token(1000+n)) for n in (1,2)} | {
            (aid('PENTRY',1),'works_on',tasks[0]['id'],'REL-'+token(100)),
            (aid('PENTRY',1),'works_on',tasks[1]['id'],'REL-'+token(101)),
            (aid('PENTRY',1),'scheduled_for',aid('REL',23),'REL-'+token(102)),
            (aid('PENTRY',1),'plans',req['id'],'REL-'+token(103)),
            (aid('PENTRY',2),'works_on',tasks[0]['id'],'REL-'+token(104))}
        assert dict(index.binding.resources)[path]==sha256((tmp_path/path).read_bytes()).hexdigest()
        assert [p for p,_ in index.binding.resources].count(path)==1
        incoming=read_project_relation_views(source,tasks[0]['id'],direction='incoming')
        assert {(e.source.id,e.target.id,e.relation_id,e.inverse) for e in incoming.views}=={
            (tasks[0]['id'],aid('PENTRY',1),'REL-'+token(100),True),
            (tasks[0]['id'],aid('PENTRY',2),'REL-'+token(104),True)}
        assert read_project_relation_views(source,tasks[0]['id'],strategy='scan').views==incoming.views
        assert read_project_relation_views(
            source,tasks[0]['id'],direction='incoming',strategy='scan').views==incoming.views
    assert inventory(tmp_path)==before


def test_public_show_and_both_trace_directions_include_markdown_and_json(tmp_path):
    path,tasks,req=project(tmp_path);before=inventory(tmp_path)
    with no_write_attempts():
        shown=show_artifact(tmp_path,aid('PENTRY',1))
        assert shown.exit_code==0
        assert shown.result['artifact']['id']==aid('PENTRY',1)
        assert {r['type'] for r in shown.result['outgoing']}=={'plans','works_on','scheduled_for'}
        forward=trace_artifact(tmp_path,aid('IPLAN',10),direction='out',depth=3)
        backward=trace_artifact(tmp_path,tasks[0]['id'],direction='in',depth=3)
        assert forward.exit_code==backward.exit_code==0
        assert {n['id'] for n in forward.result['nodes']}=={
            aid('IPLAN',10),aid('PENTRY',1),aid('PENTRY',2),tasks[0]['id'],tasks[1]['id'],req['id'],aid('REL',23)}
        assert {n['id'] for n in backward.result['nodes']}=={
            aid('IPLAN',10),aid('PENTRY',1),aid('PENTRY',2),tasks[0]['id']}
    assert inventory(tmp_path)==before


def test_checkbox_publishes_only_plan_status_and_keeps_task_requirement_bytes(tmp_path):
    path,tasks,req=project(tmp_path)
    originals={p:p.read_bytes() for p in tmp_path.rglob('*.json') if p.name!='specroad.json'}
    result=call(tmp_path,'plan.entry.check',target=aid('PENTRY',1),request_id='graph-check')
    assert result['write_state']=='committed'
    assert all(p.read_bytes()==raw for p,raw in originals.items())
    assert next(p.data for p in ProjectSource(tmp_path).read_plan(path).projections
        if p.data['id']==aid('PENTRY',1))['implemented'] is True
    assert all(json.loads(raw).get('implementation_status')=='not_started'
        for p,raw in originals.items() if json.loads(raw).get('id') in {v['id'] for v in [*tasks,req]})


@pytest.mark.parametrize('source_id,relation_number',[(aid('IPLAN',10),1001),(aid('PENTRY',1),100),(aid('PENTRY',1),103)])
def test_native_review_context_and_status_include_derived_and_task_edges(tmp_path,source_id,relation_number):
    project(tmp_path);sources=AuthoringSources(tmp_path);model=sources.model
    before=inventory(tmp_path)
    with no_write_attempts():
        context=review_context(model.artifacts,source_id,'REL-'+token(relation_number))
        observation=relation_review_status(model,source_id,'REL-'+token(relation_number))
        assert observation['status']=='unreviewed' and observation['approval_granted'] is False
        assert context.source.artifact_id==source_id and context.relation_id=='REL-'+token(relation_number)
        value=next(v for v in model.artifacts if v['id']==source_id)
        assert context.source.artifact_sha256==canonical_json_sha256(value)
        assert context.source.context_sha256==canonical_json_sha256({k:v for k,v in value.items()
            if k not in __import__('specroad.graph.review_contexts',fromlist=['CONTEXT_EXCLUDED_FIELDS']).CONTEXT_EXCLUDED_FIELDS})
    assert inventory(tmp_path)==before
