"""21.g.W: explicit AND requirements with exact paths and native completion gate."""
import pytest
from specroad.graph.plan_readiness import plan_readiness
from specroad.query.plan_readiness import read_plan_readiness
from specroad.model.errors import ModelError
from support.plan_readiness import project,ref,values
from support.plan_graph import aid,carrier
from support.native_plan_authoring import call
from support.read_only import inventory,no_write_attempts


def test_only_explicit_a2_a5_b3_are_required_and_no_worker_or_file_changes(tmp_path):
    project(tmp_path);before=inventory(tmp_path)
    with no_write_attempts():
        result=read_plan_readiness(tmp_path,aid('PENTRY',21))
        assert result['ready'] and result['blockers']==[]
        assert result['stored_completed'] is False and not result['contradiction']
        assert not result['worker_started'] and not result['approval_granted']
        assert len(result['sources'])==3
    assert inventory(tmp_path)==before
    native=call(tmp_path,'plan.entry.check',target=aid('PENTRY',21),request_id='ready-check')
    assert native['write_state']=='committed'
    by_id={v['id']:v for v in values(tmp_path)}
    assert by_id[aid('PENTRY',21)]['implemented'] is True
    assert not by_id[aid('PENTRY',3)]['implemented'] and not by_id[aid('PENTRY',4)]['implemented']


def test_all_three_incomplete_explicit_targets_are_explained_and_block_native_check(tmp_path):
    paths=project(tmp_path,completed=());result=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not result['ready'] and not result['invalid_graph']
    assert {r['artifact_id'] for r in result['blockers']}=={aid('PENTRY',n) for n in (2,5,13)}
    assert {tuple(r['path']) for r in result['blockers']}=={
        (aid('PENTRY',21),aid('IPLAN',12),aid('PENTRY',n)) for n in (2,5,13)}
    assert {r['reason'] for r in result['blockers']}=={'not_completed'}
    originals={p:(tmp_path/p).read_bytes() for p in paths}
    with pytest.raises(ModelError,match='plan_prerequisite_unmet'):
        call(tmp_path,'plan.entry.check',target=aid('PENTRY',21),request_id='blocked-check')
    assert all((tmp_path/p).read_bytes()==raw for p,raw in originals.items())


def test_parent_target_uses_required_children_and_ignores_parent_checkbox(tmp_path):
    project(tmp_path)
    carrier(tmp_path,10,[{'n':2,'implemented':True,'entry_kind':'stage'},
        {'n':3,'level':3,'implemented':False},{'n':4,'level':3,'required':False},
        {'n':5,'implemented':True}])
    result=read_plan_readiness(tmp_path,aid('PENTRY',21))
    assert not result['ready']
    assert [(r['artifact_id'],r['path']) for r in result['blockers']]==[
        (aid('PENTRY',3),[aid('PENTRY',21),aid('IPLAN',12),aid('PENTRY',2),aid('PENTRY',3)])]
    call(tmp_path,'plan.entry.check',target=aid('PENTRY',3),request_id='complete-required-child')
    assert read_plan_readiness(tmp_path,aid('PENTRY',21))['ready']


def test_manually_checked_contradiction_stays_visible_without_reset(tmp_path):
    project(tmp_path,completed=())
    carrier(tmp_path,12,[{'n':21,'implemented':True}],prerequisites=[ref(101,10,2),ref(102,10,5),ref(103,11,13)])
    before=inventory(tmp_path)
    with no_write_attempts():
        result=read_plan_readiness(tmp_path,aid('PENTRY',21))
        assert result['contradiction'] and result['stored_completed'] is True and not result['ready']
    assert inventory(tmp_path)==before


def test_invalid_forced_style_graph_cannot_report_ready(tmp_path):
    project(tmp_path);v=values(tmp_path)
    next(row for row in v if row['id']==aid('PENTRY',2))['prerequisites']=[ref(110,12,21)]
    result=plan_readiness(v,aid('PENTRY',21))
    assert result['invalid_graph'] and not result['ready'] and result['blockers']
    assert not result['worker_started'] and not result['approval_granted']
