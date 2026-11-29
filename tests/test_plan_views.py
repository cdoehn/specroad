"""21.p.W: stored values, complete derived edges and source-bound document data."""
from hashlib import sha256
import json

import pytest

from specroad.documents import (resolve_view, resolve_diagram, resolve_artifact_reference,
    resolve_table_block, compose_document, resolve_builtin_view)
from specroad.migration.model_inputs import records
from specroad.query import NormalizedQuery, query_records
from specroad.model.canonical import canonical_json_sha256
from support.plan_views import supplied, carrier, view, column, document_values, PLAN, PARENT, DONE, OPEN, OPTIONAL, PATH
from support.plan_graph import aid, edge
from support.plan_sources import token
from support.read_only import no_write_attempts, inventory
from support.records import ref
from test_work_resume import recorded


def test_view_reports_stored_parent_checkbox_separately_from_finest_progress():
    model = supplied([view()]); before = model.source_files
    with no_write_attempts(): result = resolve_view(model, ref('VIEW'))
    row, = result.data['rows']
    assert row['artifact_id'] == PARENT
    assert row['cells'] == [{'type':'boolean', 'value':True}, {'type':'number', 'value':50},
                            {'type':'boolean', 'value':False}]
    assert row['plan_source'] == {'plan_id':PLAN, 'path':PATH, 'byte_sha256':sha256(before[PATH]).hexdigest()}
    stored = next(r for r in records(model) if r.identity.id == PARENT)
    assert row['source_sha256'] == sha256(stored.source_bytes).hexdigest()
    assert row['record_sha256'] == canonical_json_sha256(stored.data)
    assert model.source_files == before
    assert not result.data['write_authorized'] and not result.data['approval_granted']


@pytest.mark.parametrize('direction,target,expected', [
    ('outgoing',PLAN,[PARENT,DONE,OPEN,OPTIONAL]), ('incoming',DONE,[PLAN,PARENT]),
    ('both',PARENT,[PLAN,DONE,OPEN,OPTIONAL])])
def test_view_ownership_projection_uses_the_same_derived_graph(direction,target,expected):
    declaration = view(target=target, columns=[column('/id')], projections=[
        {'id':'owners','direction':direction,'types':['contains'],'max_depth':10,'aggregation':'ids'}])
    row, = resolve_view(supplied([declaration]), ref('VIEW')).data['rows']
    assert row['relation_projections'] == {'owners':sorted(expected)}


@pytest.mark.parametrize('kind,expected', [('implementation_plan',[PLAN]), ('plan_entry',[PARENT,DONE,OPEN,OPTIONAL])])
def test_query_keeps_both_types_and_exact_stored_boolean_values(kind,expected):
    model = supplied()
    with no_write_attempts():
        page = query_records(records(model), NormalizedQuery(filters={'type':[kind]},
            select=['/implemented'], limit=20), project=model.configuration.data).data
    assert [r['id'] for r in page['items']] == expected
    assert page['returned'] == len(expected) and not page['truncated']
    if kind == 'plan_entry':
        assert [r['values']['/implemented'] for r in page['items']] == [True,True,False,False]


@pytest.mark.parametrize('relation,expected', [('contains',[PLAN,PARENT,DONE,OPEN]), ('plans',[DONE]),
    ('requires_entry',[DONE,OPEN]), ('works_on',[DONE]), ('scheduled_for',[DONE]), ('references',[DONE])])
def test_query_relation_filters_include_every_plan_relation(relation,expected):
    from support.domain import domain_value
    task, requirement, release = [domain_value(k,id=aid(p,n)) for k,p,n in
                                 [('task','TASK',20),('requirement','REQ',21),('release','REL',22)]]
    raw = carrier(rows=[{'n':1}, {'n':2,'level':3,'implemented':True,
        'requirement_bindings':[{'relation_id':'REL-'+token(301),'requirement_id':requirement['id'],
            'requirement_revision':1,'requirement_context_sha256':'a'*64}],
        'relations':[edge(302,'works_on',task['id']),edge(303,'scheduled_for',release['id']),
                     edge(304,'references',requirement['id'])]},
        {'n':3,'level':3,'prerequisites':[{'relation_id':'REL-'+token(305),'plan_id':PLAN,'entry_id':DONE}]}])
    model = supplied([task,requirement,release],raw=raw)
    page = query_records(records(model), NormalizedQuery(filters={
        'type':['implementation_plan','plan_entry'],'has_relation':[relation]},limit=20),
        project=model.configuration.data).data
    # has_relation observes both native directions with one stored edge identity.
    assert [r['id'] for r in page['items']] == expected


def test_diagram_selection_does_not_change_the_whole_plan_progress_denominator():
    model = supplied(); before = model.source_files
    with no_write_attempts(): data = resolve_diagram(model,'trace',start_id=PARENT,
        direction='outgoing',max_depth=1,max_nodes=2,max_edges=1,artifact_ids=[PARENT,DONE]).data
    assert {n['artifact_id'] for n in data['nodes']} == {PARENT,DONE}
    assert [r['relation_id'] for r in data['edges']] == ['REL-'+token(1002)]
    parent = next(n for n in data['nodes'] if n['artifact_id'] == PARENT)
    progress = parent['plan_progress']
    assert progress['required_ids'] == [DONE,OPEN] and progress['percent'] == 50
    assert progress['stored_completed'] is True and progress['derived_completed'] is False
    assert progress['diagnostics'] == [{'code':'SRV203','artifact_id':PARENT,
        'stored_completed':True,'derived_completed':False}]
    assert not progress['git_status_evaluated'] and model.source_files == before


def test_document_reference_query_and_composition_share_original_plan_bindings():
    model = supplied(document_values()); before = model.source_files
    with no_write_attempts():
        composition = compose_document(model,ref('DOC')).data
        reference = resolve_artifact_reference(model,ref('BLOCK','1')).data
        query = resolve_table_block(model,ref('BLOCK','2')).data
    assert [o['artifact_id'] for o in composition['occurrences']] == [ref('DOC'),ref('SEC'),ref('BLOCK','1'),ref('BLOCK','2')]
    assert reference['target']['artifact_id'] == PARENT and reference['target']['record']['implemented'] is True
    expected = {'plan_id':PLAN,'path':PATH,'byte_sha256':sha256(before[PATH]).hexdigest()}
    assert reference['target']['plan_source'] == expected
    assert [r['artifact_id'] for r in query['rows']] == [PARENT,DONE,OPEN,OPTIONAL]
    assert [r['cells'][1]['value'] for r in query['rows']] == [True,True,False,False]
    assert all(r['plan_source'] == expected for r in query['rows'])
    assert model.source_files == before


def test_traceability_reports_assignment_without_claiming_coverage_or_readiness():
    from support.domain import domain_value
    requirement = domain_value('requirement',id=aid('REQ',50))
    raw = carrier(rows=[{'n':1,'requirement_bindings':[{'relation_id':'REL-'+token(501),
        'requirement_id':requirement['id'],'requirement_revision':1,'requirement_context_sha256':'a'*64}]}])
    model = supplied([requirement],raw=raw)
    data = resolve_builtin_view(model,'traceability').data
    row, = data['rows']
    assert row['planning'] == {'artifact_ids':[PARENT],'relation_ids':['REL-'+token(501)]}
    assert row['verification_result'] is None and row['release_readiness'] is None
    assert data['relations']['REL-'+token(501)]['pointer'] == '/requirement_bindings/0'
    assert not data['approval_granted']


@pytest.mark.parametrize('size', [1, 100])
def test_document_work_retains_original_carrier_through_saved_resume(recorded,tmp_path,size):
    from specroad.documents.work import prepare_document_work, finalize_document_work
    from specroad.model.model_manifest import ProjectReadBinding
    from specroad.security import ProjectBoundary
    from specroad.work.root import WorkDirectory
    from specroad.work.checkpoints import CheckpointStore
    from support.document_work import registry, advance
    project = tmp_path/'project'; project.mkdir(); stat = project.stat()
    model = supplied(document_values(),binding=ProjectReadBinding('sample',str(project),(stat.st_dev,stat.st_ino)))
    for path, raw in model.source_files.items():
        target = project/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(raw)
    before = inventory(project)
    initial = prepare_document_work(registry(),model,ref('DOC'))
    context_entry = next(i for i in initial.entries('inputs') if i['root_id']=='context')
    context = json.loads(initial.objects[context_entry['sha256']])
    assert context['format_version'] == 'document-work-inputs-v2' and context['plan_sources'] == [PATH]
    store = CheckpointStore(WorkDirectory(initial,protected_roots=(ProjectBoundary(project),),directory=tmp_path/'work'),initial)
    store.publish(initial); seen = set()
    while store.read().entries('remaining'):
        step,_ = advance(store,size=size)
        assert step.executed_unit_ids and not seen.intersection(step.executed_unit_ids)
        seen.update(step.executed_unit_ids)
    final = finalize_document_work(store,registry=registry())
    result = json.loads(final.outcome_bytes)['result']
    query = next(b['observation'] for b in result['blocks'] if b['artifact_id']==ref('BLOCK','2'))
    assert [r['artifact_id'] for r in query['rows']] == [PARENT,DONE,OPEN,OPTIONAL]
    assert all(r['plan_source']['byte_sha256'] == sha256(model.source_files[PATH]).hexdigest() for r in query['rows'])
    assert inventory(project) == before and final.command_exit_code == 0
