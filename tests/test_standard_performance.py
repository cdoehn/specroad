"""20.i: full native small cases; reference dimensions are not regular fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest
from build_core import build_core
from dev.final_preparation.files import digest, inventory
from dev.final_preparation.fixtures import PRESETS, generate, identity
from dev.final_preparation.performance import (cases_for, command_for, complete_result,
    assess, prepare_performance, check_plan)
from analyzer_benchmark.records import TRIALS
from specroad.model.paths import artifact_path
from specroad.storage.plan_markdown import parse_plan


@pytest.fixture(scope='module')
def performance_workspace(tmp_path_factory):
    root = tmp_path_factory.mktemp('standard-performance')
    build_core(Path(__file__).resolve().parents[1]/'src',root/'distribution')
    generate(root/'fixture',artifacts=4,relations=1,normative_bytes=0,plans=2,depth=2,overlap=2)
    return root


@pytest.mark.parametrize('case_id',[v['case_id'] for v in cases_for('plans-overlap')])
def test_complete_native_operator_and_private_writes(performance_workspace,tmp_path,case_id):
    case = next(v for v in cases_for('plans-overlap') if v['case_id'] == case_id)
    before = inventory(performance_workspace)
    command,cwd = command_for(sys.executable,performance_workspace,'module',case,tmp_path)
    result = subprocess.run(command,cwd=cwd,capture_output=True,check=False)
    assert result.returncode == 0,(result.stdout,result.stderr)
    value = complete_result(result.stdout)
    binding=case['resource_profile']
    if case_id.startswith(('validate-', 'plan-write-')):
        assert binding['effective_profile'] is None and not binding['verified']
    else:
        assert binding['effective_profile'] == 'standard' and binding['verified']
    assert value['summary']['force']['requested'] == case_id.endswith('-force')
    assert value['summary']['complete'] and value['result'] is not None
    if case_id.startswith('query-'):
        query=value['result']
        assert query['total']==query['returned']==3 and query['truncated'] is False
        assert {item['id'] for item in query['items']}=={identity('REQ',n) for n in (1,2,3)}
    if case_id.startswith('plan-coverage-'):
        coverage=value['result']['observation']
        assert coverage['total_requirements']==3 and coverage['counts']['assigned']==2
        assert coverage['current_full_percent']==0 and coverage['invalid_references']==[]
    if case['writes']:
        project = cwd/'project'; path=artifact_path('implementation_plan',identity('IPLAN',1),'SR')
        parsed = parse_plan((project/path).read_bytes(),path=path,id_prefix='SR')
        assert parsed.projections[0].data['title'] == 'Measured synthetic plan write'
        assert parsed.projections[0].data['revision'] == 2
        assert value['result']['outcome']['audit']['write_state'] == 'committed'
    assert inventory(performance_workspace) == before


def rows():
    return [dict(trial=t,exit_code=0,complete=True,invalid_window_reasons=[],
        wall_ns=2_000_000_000,cpu_seconds=1,maxrss_bytes=1024,output_bytes=50) for t in TRIALS]


def test_exact_thresholds_and_full_reference_case_matrix():
    small=next(c for c in cases_for('standard-small') if c['case_id']=='validate-normal')
    large={c['case_id']:c for c in cases_for('standard-large')}
    result=assess(rows(),small['limits'])
    assert result['target_status']=='within_targets' and not result['release_accepted']
    assert result['median_wall_ns']==2_000_000_000 and result['maximum_rss_bytes']==1024
    assert large['validate-normal']['limits']==dict(wall_ns=10_000_000_000,cpu_seconds=10,rss_bytes=1024**3)
    assert {large[n+'-normal']['limits']['wall_ns'] for n in ('query','show','trace','impact')}=={2_000_000_000}
    assert large['trace-normal']['operator'][1:]==[identity('REQ',1),'--direction','both','--depth','3','--format','json']
    assert PRESETS['standard-large']==dict(artifacts=10000,relations=50000,normative_bytes=100*1024**2)
    from dev.final_preparation.invocation import resource_arguments
    from dev.final_preparation.measurement import launch
    for operator in (['validate'], ['plan','update',identity('IPLAN',1)]):
        with pytest.raises(ValueError,match='resource_profile_not_supported'):
            resource_arguments(operator,'constrained')
    with pytest.raises(ValueError,match='resource_profile_not_supported'):
        launch(sys.executable,Path('unused'),'module','constrained',['validate'])
    assert {c['case_id'] for c in cases_for('plans-many')} >= {
        n+'-'+mode for n in ('plan-parse','plan-write','plan-progress','plan-coverage','plan-impact') for mode in ('normal','force')}


def test_single_slow_run_is_not_hidden_by_good_median():
    values=rows();values[-1]['wall_ns']=4_000_000_001
    result=assess(values,dict(wall_ns=2_000_000_000,cpu_seconds=None,rss_bytes=None))
    assert result['median_wall_ns']==2_000_000_000
    assert result['failures']==['individual_wall_ns']


def test_preparation_binds_native_build_complete_inputs_and_future_measurements(tmp_path,monkeypatch):
    monkeypatch.setitem(PRESETS,'test-standard',dict(artifacts=4,relations=1,normative_bytes=0))
    output=tmp_path/'prepared'
    planned=prepare_performance(Path(__file__).resolve().parents[1],output,'test-standard')
    checked,recipe,binding=check_plan(output)
    assert planned==checked and binding==digest((output/'performance.json').read_bytes())
    assert recipe['trials']==list(TRIALS) and recipe['profiles']==['standard']
    assert checked['measurement_status']=='not_run' and not checked['release_accepted']
    assert checked['final_acceptance']=='pending' and len(checked['cases'])==10
    (output/'workspace/fixture/project/specroad.json').write_bytes(b'{}')
    with pytest.raises(ValueError):check_plan(output)
