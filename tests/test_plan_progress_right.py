"""21.h.R: optional ancestry, complete subtree observations and current bytes."""
from copy import deepcopy
from unittest.mock import patch
import pytest
from specroad.graph.plan_progress import plan_progress
from specroad.query.plan_progress import read_plan_progress
from specroad.model.errors import ModelError
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.graph.relations import SourceRelations
from specroad.graph.review_context_values import EndpointReviewContext
from support.plan_graph import aid, carrier, put_value
from support.native_plan_authoring import setup, values
from support.plan_models import plan, entry
from support.plan_sources import token
from support.domain import domain_value
from support.read_only import inventory, no_write_attempts


@pytest.mark.parametrize('selected,required,optional,percent', [(10,1,2,100),(2,0,2,None),(3,0,1,None),(5,1,0,100)])
def test_optional_ancestor_controls_every_selected_subtree(tmp_path,selected,required,optional,percent):
    setup(tmp_path,with_plan=False)
    carrier(tmp_path,10,[{'n':1,'entry_kind':'stage','implemented':True},
        {'n':2,'level':3,'entry_kind':'step','required':False},
        {'n':3,'level':4,'implemented':True},{'n':4,'level':4},
        {'n':5,'level':3,'entry_kind':'step','implemented':True}])
    target=aid('IPLAN' if selected==10 else 'PENTRY',selected)
    result=read_plan_progress(tmp_path,target)
    assert (result['total_required'],result['total_optional'],result['percent'])==(required,optional,percent)
    if required:
        assert result['derived_completed'] is True
    else:
        assert result['derived_completed'] is None and result['reason']=='no_required_work'


def test_all_nested_contradictions_and_two_stored_values_are_reported(tmp_path):
    setup(tmp_path,with_plan=False)
    carrier(tmp_path,10,[{'n':1,'entry_kind':'stage','implemented':False},
        {'n':2,'level':3,'implemented':True},
        {'n':3,'entry_kind':'stage','implemented':True},{'n':4,'level':3}])
    report=read_plan_progress(tmp_path,aid('IPLAN',10))
    assert report['total_required']==2 and report['completed_required']==1
    assert {(d['artifact_id'],d['stored_completed'],d['derived_completed']) for d in report['diagnostics']}=={
        (aid('PENTRY',1),False,True),(aid('PENTRY',3),True,False)}
    assert {r['target_id'] for r in report['entries']}=={aid('IPLAN',10),*(aid('PENTRY',n) for n in range(1,5))}


def test_stale_requirement_and_missing_targets_need_review_without_unchecking(tmp_path):
    setup(tmp_path,with_plan=False)
    requirement=domain_value('requirement',id=aid('REQ',41))
    context=EndpointReviewContext(SourceRelations(jcs(requirement)))
    put_value(tmp_path,{**requirement,'revision':2,'title':'Changed after the saved binding'})
    bindings=[dict(relation_id='REL-'+token(50),requirement_id=requirement['id'],
        requirement_revision=context.revision,requirement_context_sha256=context.context_sha256),
        dict(relation_id='REL-'+token(51),requirement_id=aid('REQ',42),
        requirement_revision=1,requirement_context_sha256='a'*64)]
    carrier(tmp_path,10,[{'n':1,'implemented':True,'requirement_bindings':bindings}])
    before=inventory(tmp_path)
    with no_write_attempts():result=read_plan_progress(tmp_path,aid('PENTRY',1))
    assert result['review_needed'] and {r['reason'] for r in result['review_reasons']}=={
        'requirement_binding_stale','requirement_missing'}
    assert result['stored_completed'] and result['derived_completed'] and result['percent']==100
    assert inventory(tmp_path)==before


def test_deep_tree_remains_iterative_and_inputs_are_owned():
    p=plan();p.update(id=aid('IPLAN',10),display_id='P10',children=[aid('PENTRY',1)])
    rows=[p]
    for n in range(1,1051):
        e=entry();e.update(id=aid('PENTRY',n),display_id=str(n),plan_id=p['id'],
            parent_id=p['id'] if n==1 else aid('PENTRY',n-1),parent_relation_id='REL-'+token(10000+n),
            children=[aid('PENTRY',n+1)] if n<1050 else [],implemented=n==1050)
        rows.append(e)
    before=deepcopy(rows);result=plan_progress(rows,p['id'])
    assert rows==before and (result['total_required'],result['completed_required'],result['percent'])==(1,1,100)
    assert len(result['entries'])==1051


@pytest.mark.parametrize('bad',['missing','duplicate','ownership'])
def test_invalid_target_or_ownership_cannot_return_a_progress_claim(tmp_path,bad):
    setup(tmp_path,with_plan=False);carrier(tmp_path,10,[{'n':1}])
    rows=list(values(tmp_path).values());target=aid('IPLAN',10)
    if bad=='missing':target=aid('PENTRY',99)
    elif bad=='duplicate':rows.append(deepcopy(next(v for v in rows if v['id']==target)))
    else:next(v for v in rows if v['id']==aid('PENTRY',1))['parent_id']=aid('IPLAN',11)
    with pytest.raises(ModelError):plan_progress(rows,target)


def test_reader_rejects_carrier_replacement_during_observation(tmp_path):
    from specroad.query import plan_progress as module
    setup(tmp_path,with_plan=False);path=carrier(tmp_path,10,[{'n':1}])
    calculate=module.plan_progress
    def replace_source(*args,**kwargs):
        result=calculate(*args,**kwargs)
        (tmp_path/path).write_bytes((tmp_path/path).read_bytes()+b'\nChanged\n')
        return result
    with patch.object(module,'plan_progress',replace_source),pytest.raises(ModelError,match='plan_observation_source_changed'):
        read_plan_progress(tmp_path,aid('IPLAN',10))
