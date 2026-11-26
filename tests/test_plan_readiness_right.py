"""21.g.R: transitive paths, explicit optional work and invalid whole graphs."""
import pytest
from specroad.graph.plan_readiness import plan_readiness
from specroad.query.plan_readiness import read_plan_readiness
from specroad.model.errors import ModelError
from support.plan_readiness import project,ref,values
from support.plan_graph import aid,carrier
from support.plan_models import plan,entry
from support.plan_sources import token
from support.native_plan_authoring import call
from support.read_only import inventory,no_write_attempts


def test_transitive_plan_prerequisites_explain_every_path_to_same_open_target(tmp_path):
    project(tmp_path,completed=(2,5))
    carrier(tmp_path,10,[{'n':2,'implemented':True},{'n':5,'implemented':True}],prerequisites=[ref(110,11,13)])
    result=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not result['ready'] and not result['invalid_graph']
    assert {r['artifact_id'] for r in result['blockers']}=={aid('PENTRY',13)}
    assert {tuple(r['path']) for r in result['blockers']}=={
        (aid('PENTRY',21),aid('IPLAN',12),aid('PENTRY',13)),
        *( (aid('PENTRY',21),aid('IPLAN',12),aid('PENTRY',n),aid('IPLAN',10),aid('PENTRY',13)) for n in (2,5))}
    assert all(r['relation_ids'] for r in result['blockers'])


@pytest.mark.parametrize('required',[True,False])
def test_explicit_optional_target_is_mandatory_even_when_parent_count_omits_it(tmp_path,required):
    project(tmp_path)
    carrier(tmp_path,10,[{'n':2,'required':required},{'n':5,'implemented':True}])
    result=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not result['ready'] and {b['artifact_id'] for b in result['blockers']}=={aid('PENTRY',2)}
    call(tmp_path,'plan.entry.check',target=aid('PENTRY',2),request_id='explicit-optional')
    assert read_plan_readiness(tmp_path,aid('PENTRY',21))['ready']


@pytest.mark.parametrize('rows',[[{'n':2,'entry_kind':'stage','implemented':True},{'n':5,'implemented':True}],
    [{'n':2,'entry_kind':'stage','implemented':True},{'n':3,'level':3,'required':False,'implemented':True},{'n':5,'implemented':True}]])
def test_parent_without_countable_required_work_never_synthesizes_completion(tmp_path,rows):
    project(tmp_path);carrier(tmp_path,10,rows)
    result=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not result['ready'] and [(r['artifact_id'],r['reason']) for r in result['blockers']]==[
        (aid('PENTRY',2),'no_required_work')]


def test_all_missing_and_wrong_owner_targets_are_retained_as_invalid_blockers(tmp_path):
    project(tmp_path);v=values(tmp_path)
    c=next(row for row in v if row['id']==aid('IPLAN',12))
    c['prerequisites']=[ref(101,10,90),ref(102,10,91),ref(103,11,2)]
    result=plan_readiness(v,aid('PENTRY',21))
    assert result['invalid_graph'] and not result['ready']
    assert {(b['artifact_id'],b['reason']) for b in result['blockers']}=={
        (aid('PENTRY',90),'plan_prerequisite_missing'),(aid('PENTRY',91),'plan_prerequisite_missing'),
        (aid('PENTRY',2),'plan_qualified_reference_mismatch')}
    assert all(b['path'][0]==aid('IPLAN',12) and len(b['relation_ids'])==1 for b in result['blockers'])


@pytest.mark.parametrize('case',['self','cross_plan','parent','ambiguous'])
def test_cycles_self_links_parent_dependencies_and_ambiguous_identities_cannot_be_ready(tmp_path,case):
    project(tmp_path);v=values(tmp_path);a=next(row for row in v if row['id']==aid('PENTRY',2))
    if case=='self':a['prerequisites']=[ref(110,10,2)]
    elif case=='cross_plan':a['prerequisites']=[ref(110,12,21)]
    elif case=='parent':
        carrier(tmp_path,10,[{'n':2,'entry_kind':'stage'}, {'n':3,'level':3,'prerequisites':[ref(110,10,2)]},{'n':5,'implemented':True}]);v=values(tmp_path)
    else: v.append(dict(a))
    result=plan_readiness(v,aid('PENTRY',21))
    assert not result['ready'] and result['invalid_graph'] and result['blockers']
    if case!='ambiguous':
        cycles=[b for b in result['blockers'] if b['reason']=='plan_prerequisite_cycle']
        assert cycles and all(b['path'][0]==b['path'][-1] and b['relation_ids'] for b in cycles)


def test_deep_required_tree_uses_iterative_completion_and_keeps_full_blocker_path():
    p=plan();p.update(id=aid('IPLAN',10),display_id='P10',children=[aid('PENTRY',1)])
    rows=[p]
    for n in range(1,1101):
        e=entry();e.update(id=aid('PENTRY',n),display_id=str(n),plan_id=p['id'],
            parent_id=p['id'] if n==1 else aid('PENTRY',n-1),parent_relation_id='REL-'+token(10000+n),
            children=[aid('PENTRY',n+1)] if n<1100 else [],implemented=n<1100)
        rows.append(e)
    other=plan();other.update(id=aid('IPLAN',11),display_id='other',children=[],prerequisites=[ref(999,10,1)])
    rows.append(other)
    result=plan_readiness(rows,other['id'])
    assert not result['ready'] and not result['invalid_graph']
    assert len(result['blockers'])==1 and result['blockers'][0]['path']==[other['id']]+[aid('PENTRY',n) for n in range(1,1101)]
    rows[-2]['implemented']=True
    assert plan_readiness(rows,other['id'])['ready']


def test_manual_contradiction_can_be_explicitly_unchecked_without_touching_dependencies(tmp_path):
    paths=project(tmp_path,completed=())
    carrier(tmp_path,12,[{'n':21,'implemented':True}],prerequisites=[ref(101,10,2)])
    originals={p:(tmp_path/p).read_bytes() for p in paths[:2]}
    result=call(tmp_path,'plan.entry.uncheck',target=aid('PENTRY',21),request_id='correct-manual-checkbox')
    assert result['write_state']=='committed' and all((tmp_path/p).read_bytes()==raw for p,raw in originals.items())
    current=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not current['ready'] and not current['contradiction'] and current['stored_completed'] is False
