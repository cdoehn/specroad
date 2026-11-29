"""Complete large/variant/partial observations and explicit failed boundaries."""
from hashlib import sha256
import json
import pytest

from specroad.documents import resolve_view, resolve_diagram, resolve_table_block, ViewError
from specroad.documents.type_fallback import resolve_type_fallback
from specroad.model.errors import ModelError
from specroad.srx.errors import SrxError
from specroad.model.canonical import canonical_json_bytes
from specroad.migration.model_inputs import records
from specroad.query import NormalizedQuery, query_records
from support.plan_views import supplied, carrier, view, column, document_values, PLAN, PARENT, DONE, OPEN, OPTIONAL, PATH
from support.plan_graph import aid, edge
from support.plan_sources import token
from support.records import ref, record_value
from support.read_only import no_write_attempts
from support.srx import expression_document, literal, binary, field
from support.targets import SCOPE
from test_configuration_evaluation import configuration, condition


def test_full_large_view_and_long_graph_have_no_default_page_or_hidden_depth_cap():
    count = 137
    raw = carrier(rows=[{'n':n,'relations':[edge(4000+n,'references',aid('PENTRY',n+1))]
        if n<count else [],'implemented':n%2==0} for n in range(1,count+1)])
    declaration = view(columns=[column('/id')]); declaration['filter'] = expression_document(
        binary('eq',field('/artifact_type'),literal('plan_entry')))
    model = supplied([declaration],raw=raw); before = model.source_files
    with no_write_attempts():
        data = resolve_view(model,ref('VIEW')).data
        graph = resolve_diagram(model,'trace',start_id=PARENT,direction='outgoing',max_depth=1000,
            max_nodes=count,max_edges=count-1,relation_types=['references']).data
    expected = [aid('PENTRY',n) for n in range(1,count+1)]
    assert [r['artifact_id'] for r in data['rows']] == expected
    assert data['query_result']['total'] == data['row_count'] == count
    assert not data['query_result']['truncated']
    assert [n['artifact_id'] for n in graph['nodes']] == expected
    assert graph['edge_count'] == count-1 and graph['nodes'][-1]['distance'] == count-1
    assert model.source_files == before


def test_selected_variant_hides_rows_but_never_rewrites_parent_progress_or_sources():
    cfg = configuration()
    raw = carrier(rows=[{'n':1,'implemented':True}, {'n':2,'level':3,'implemented':True},
        {'n':3,'level':3,'applicability':condition('windows')}])
    declaration = view(projections=[{'id':'children','direction':'outgoing','types':['contains'],
        'max_depth':10,'aggregation':'ids'}])
    model = supplied([cfg,declaration],raw=raw); before = model.source_files
    with no_write_attempts(): data = resolve_view(model,ref('VIEW'),configuration_id=cfg['id']).data
    row, = data['rows']
    assert row['cells'] == [{'type':'boolean','value':True},{'type':'number','value':50},
                             {'type':'boolean','value':False}]
    assert row['relation_projections'] == {'children':[DONE]}
    assert data['query_binding']['configuration_binding']['configuration_id'] == cfg['id']
    assert model.source_files == before


def test_srx_plan_relations_use_owned_projection_even_when_cached_edges_are_forged():
    model = supplied(); sources = records(model)
    for source in sources:
        object.__setattr__(source,'relations',())
    predicate = expression_document({'op':'has_relation','direction':'outgoing',
        'types':['contains'],'target_id':DONE})
    with no_write_attempts(): page = query_records(sources,NormalizedQuery(srx_filters=[predicate],limit=20),
                                                    project=model.configuration.data).data
    assert [r['id'] for r in page['items']] == [PARENT]


@pytest.mark.parametrize('rows,required,optional', [([],0,0),([{'n':1,'required':False}],0,1)])
def test_empty_and_optional_only_plans_report_null_not_false_success(rows,required,optional):
    declaration = view(target=PLAN,columns=[column('/percent','plan_progress','null'),
        column('/reason','plan_progress'), column('/total_optional','plan_progress','number')])
    model = supplied([declaration],raw=carrier(rows=rows))
    row, = resolve_view(model,ref('VIEW')).data['rows']
    assert row['cells'] == [{'type':'null','value':None},{'type':'string','value':'no_required_work'},
                            {'type':'number','value':optional}]


@pytest.mark.parametrize('missing',['error','preserve'])
def test_progress_on_non_plan_is_missing_never_a_guessed_zero(missing):
    declaration = view(target=ref('DOC'),columns=[column('/percent','plan_progress','number',missing)])
    model = supplied([record_value('document',document_role='supporting'),declaration])
    if missing=='error':
        with pytest.raises(ViewError) as caught: resolve_view(model,ref('VIEW'))
        assert caught.value.reason == 'view_column_value_missing'
    else:
        assert resolve_view(model,ref('VIEW')).data['rows'][0]['cells'] == [{'type':'missing'}]


@pytest.mark.parametrize('pointer',['','/~2','/not_present'])
def test_progress_pointer_errors_are_explicit_and_do_not_modify_model(pointer):
    model = supplied([view(columns=[column(pointer,'plan_progress','number')])]); before = model.source_files
    with no_write_attempts(), pytest.raises(ModelError): resolve_view(model,ref('VIEW'))
    assert model.source_files == before


def test_table_and_language_annotation_keep_computed_cells_separate_from_stored_records():
    from specroad.documents.table_presentation import resolve_table_presentation
    values = document_values(); values[-1]['payload']['columns'] = [
        column('/implemented',data_type='boolean'),column('/percent','plan_progress','number')]
    # Optional-only entries have null percentage, so this query selects the parent.
    values[-1]['payload']['query'] = NormalizedQuery(srx_filters=[expression_document(
        binary('eq',field('/id'),literal(PARENT)))],limit=20).data
    model = supplied(values)
    result = resolve_table_presentation(model,ref('BLOCK','2')).data
    assert result['projection']['rows'][0]['cells'] == [
        {'type':'boolean','value':True},{'type':'number','value':50}]
    assert result['rows'][0]['source']['plan_source'] == {'plan_id':PLAN,'path':PATH,
        'byte_sha256':sha256(model.source_files[PATH]).hexdigest()}
    assert next(v for v in model.artifacts if v['id']==PARENT)['implemented'] is True


def test_partial_fallback_owns_whole_carrier_and_only_supplied_document_membership():
    model = supplied(document_values()); before = model.source_files
    descriptor = {**SCOPE,'scope_kind':'document','selector':{'document_id':ref('DOC')},'boundary_policy':'partial'}
    with no_write_attempts(): result = resolve_type_fallback(model.documents,source_kind='partial',
        scope_descriptor=descriptor,plan_sources=model.plan_sources)
    assert set(result.data['artifact_ids']) == {ref('DOC'),ref('SEC'),ref('BLOCK','1'),ref('BLOCK','2'),
                                                PLAN,PARENT,DONE,OPEN,OPTIONAL}
    assert result.source_files[PATH] == before[PATH]
    assert result.data['records'][PARENT]['record']['implemented'] is True
    assert result.data['records'][PARENT]['plan_source']['byte_sha256'] == sha256(before[PATH]).hexdigest()
    assert not result.data['origin_hashes_verified'] and result.data['model_root_sha256'] is None
    assert model.source_files == before


def test_incomplete_prerequisite_and_requirement_context_never_yield_ready_or_approved():
    # The supplied native Plan is complete; external artifacts are deliberately absent.
    raw = carrier(rows=[{'n':1,'prerequisites':[{'relation_id':'REL-'+token(720),
        'plan_id':aid('IPLAN',80),'entry_id':aid('PENTRY',81)}],
        'requirement_bindings':[{'relation_id':'REL-'+token(721),'requirement_id':aid('REQ',82),
        'requirement_revision':1,'requirement_context_sha256':'a'*64}]}])
    from specroad.graph.plan_progress import plan_progress
    from specroad.storage.plan_markdown import parse_plan
    progress = plan_progress([p.data for p in parse_plan(raw,path=PATH).projections],PARENT)
    assert progress['readiness']['ready'] is False and progress['readiness']['invalid_graph'] is True
    assert progress['review_needed'] and progress['review_reasons'][0]['reason'] == 'requirement_missing'
    assert not progress['approval_granted']
    # A full View/diagram is not allowed to invent those omitted endpoints.
    model = supplied([view()],raw=raw)
    before = model.source_files
    with no_write_attempts(), pytest.raises(SrxError) as view_error:
        resolve_view(model,ref('VIEW'))
    assert (view_error.value.reason, view_error.value.actual, view_error.value.pointer,
            view_error.value.subject, view_error.value.rule_id, view_error.value.code) == (
        'graph_model_invalid', 'missing_relation_target', '/graph', 'context', 'query', 'SRV110')
    assert model.source_files == before
    with no_write_attempts(), pytest.raises(SrxError) as diagram_error:
        resolve_diagram(model, 'trace', start_id=PARENT, direction='outgoing',
                        max_depth=10, max_nodes=10, max_edges=10)
    assert (diagram_error.value.reason, diagram_error.value.actual, diagram_error.value.pointer,
            diagram_error.value.subject, diagram_error.value.rule_id, diagram_error.value.code) == (
        'graph_model_invalid', 'missing_relation_target', '/graph', 'context', 'document-diagram', 'SRV110')
    assert model.source_files == before


@pytest.mark.parametrize('change',['plan_id','path','byte_sha256','removed'])
def test_retained_table_evidence_rejects_rehashed_false_original_binding(change):
    from specroad.documents._work_inputs import capture
    from specroad.documents._work_evidence import DocumentEvidence
    from specroad.documents.blocks import ContentBlock
    from specroad.work.resume import WorkResumeError
    model = supplied(document_values()); _,context,inputs = capture(model,ref('DOC'))
    evidence = DocumentEvidence(context,{(i['root_id'],i['path']):i['raw'] for i in inputs})
    row = resolve_table_block(model,ref('BLOCK','2')).data
    binding = row['rows'][0]['plan_source']
    if change=='removed': row['rows'][0].pop('plan_source')
    else: binding[change] = {'plan_id':aid('IPLAN',90),'path':'foreign.md','byte_sha256':'f'*64}[change]
    source = next(d for d in model.documents if json.loads(d.content)['id']==ref('BLOCK','2'))
    with no_write_attempts(),pytest.raises(WorkResumeError): evidence.table(ContentBlock(source.content,path=source.path),row)


@pytest.mark.parametrize('target', [PLAN, PARENT])
@pytest.mark.parametrize('mode', ['summary', 'full', 'link'])
def test_artifact_reference_preserves_both_native_plan_types_and_original_binding(target, mode):
    from hashlib import sha256
    from specroad.documents import compose_document, resolve_artifact_reference
    from support.plan_views import document_values
    values = document_values()
    block = next(v for v in values if v['id'] == ref('BLOCK', '1'))
    block['payload']['render_mode'] = mode
    next(r for r in block['relations'] if r['type'] == 'references')['target'] = target
    model = supplied(values)
    before = model.source_files
    with no_write_attempts():
        composition = compose_document(model, ref('DOC')).data
        data = resolve_artifact_reference(model, block['id']).data
    assert [o['artifact_id'] for o in composition['occurrences']] == [
        ref('DOC'), ref('SEC'), ref('BLOCK', '1'), ref('BLOCK', '2')]
    assert data['target']['artifact_id'] == target
    assert data['target']['record']['artifact_type'] == (
        'implementation_plan' if target == PLAN else 'plan_entry')
    assert data['target']['plan_source'] == {
        'plan_id': PLAN, 'path': PATH, 'byte_sha256': sha256(before[PATH]).hexdigest()}
    assert model.source_files == before and not data['write_authorized']
