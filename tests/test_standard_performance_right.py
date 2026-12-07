"""Target boundaries, exact originals and failure preservation, never timing claims."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys

import pytest
from analyzer_benchmark.records import TRIALS
from dev.final_preparation import performance as perf
from dev.final_preparation.files import digest,encoded,inventory
from dev.final_preparation.fixtures import PRESETS
from test_standard_performance import rows


@pytest.mark.parametrize('trial',TRIALS)
@pytest.mark.parametrize('field,value,reason',[
    ('maxrss_bytes',1025,'peak_rss'),('wall_ns',4_000_000_001,'individual_wall_ns'),
    ('cpu_seconds',2.01,'individual_cpu_seconds'),('complete',False,'invalid_or_incomplete_observation'),
    ('exit_code',8,'invalid_or_incomplete_observation'),
    ('invalid_window_reasons',['changed_governor'],'invalid_or_incomplete_observation')])
def test_every_observation_including_warmup_keeps_failure(trial,field,value,reason):
    data=rows();data[list(TRIALS).index(trial)][field]=value
    result=perf.assess(data,dict(wall_ns=2_000_000_000,cpu_seconds=1,rss_bytes=1024))
    assert reason in result['failures'] and result['target_status']=='failed'
    assert result['final_acceptance']=='pending' and not result['release_accepted']


@pytest.mark.parametrize('bad',[float('inf'),float('nan'),-1,True,'3',None])
def test_nonfinite_or_untyped_measurements_are_not_a_pass(bad):
    data=rows();data[1]['cpu_seconds']=bad
    with pytest.raises(ValueError):perf.assess(data,dict(wall_ns=2_000_000_000,cpu_seconds=1,rss_bytes=1024))


@pytest.mark.parametrize('variant',['missing','reordered','duplicate','extra'])
def test_cannot_select_favorable_trials(variant):
    data=rows()
    if variant=='missing':data.pop()
    elif variant=='reordered':data.reverse()
    elif variant=='duplicate':data[1]=deepcopy(data[2])
    else:data.append(deepcopy(data[-1]))
    with pytest.raises(ValueError):perf.assess(data,dict(wall_ns=2_000_000_000,cpu_seconds=1,rss_bytes=1024))


@pytest.mark.parametrize('status,complete',[('partial',True),('continuation_required',False),('failed',True),('success',False)])
def test_partial_or_failed_results_cannot_claim_full_measurement(status,complete):
    with pytest.raises(ValueError):perf.complete_result(encoded(dict(summary=dict(complete=complete),status=status,result_ref=None)))


@pytest.fixture(scope='module')
def observation_fixture(tmp_path_factory):
    root=tmp_path_factory.mktemp('performance-observer')
    # One tiny immutable project exercises reads and a private real write.
    # Real explicit runtime profiles still cannot confer release acceptance.
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(PRESETS,'test-observer',dict(artifacts=4,relations=1,normative_bytes=0,plans=2,depth=2,overlap=2))
        original=perf.cases_for
        patch.setattr(perf,'cases_for',lambda preset:[v for v in original(preset) if v['case_id'] in ('query-normal','validate-normal','plan-write-normal')] if preset=='test-observer' else original(preset))
        perf.prepare_performance(Path(__file__).resolve().parents[1],root/'prepared','test-observer')
        before=inventory(root/'prepared')
        plan=digest((root/'prepared/performance.json').read_bytes())
        summary=perf.run_performance(root/'prepared',root/'observed',expected_plan_sha256=plan,python=sys.executable,distribution='pyz')
        # Actual host activity can invalidate the window; this is never hidden.
        assert inventory(root/'prepared')==before and not summary['release_accepted']
        yield root


def test_actual_observer_and_verifier_preserve_originals(observation_fixture):
    root=observation_fixture;before=inventory(root)
    raw=(root/'observed/performance-results.json').read_bytes()
    checked=perf.verify_performance(root/'prepared',root/'observed',expected_results_sha256=digest(raw))
    assert checked['final_acceptance']=='pending' and not checked['release_accepted']
    binding = checked['reference_binding']
    assert (binding['preset'], binding['distribution']) == ('test-observer', 'pyz')
    assert binding['python_minor'] == f'{sys.version_info.major}.{sys.version_info.minor}'
    assert binding['platform_sha256'] == digest((root/'observed/benchmark-platform.json').read_bytes())
    assert inventory(root)==before
    summary=json.loads(raw);reports={r['case_id']:r for r in summary['reports']}
    rows=reports['query-normal']['rows']
    for case in ('validate-normal','plan-write-normal'):
        assert reports[case]['resource_profile']['effective_profile'] == 'standard'
        assert reports[case]['resource_profile']['verified']
        assert all(r['complete'] and r['exit_code']==0 and 'runtime_profile_unverified' not in r['invalid_window_reasons'] for r in reports[case]['rows'])
        if any(r['invalid_window_reasons'] for r in reports[case]['rows']):
            assert case+':invalid_observation' in checked['failures']
    platform=json.loads((root/'observed/benchmark-platform.json').read_bytes())
    assert 'governors' in platform and 'power_supplies' in platform
    assert rows and rows[0]['trial']=='warmup'
    assert all(r['output_bytes']>0 and r['wall_ns']>0 and r['maxrss_bytes']>0 for r in rows)
    assert all((root/'observed/query-normal'/r['trial']/'time.txt').is_file() for r in rows)


@pytest.mark.parametrize('target',['stdout','time.txt','observation.json','environment-samples.json','summary-hash'])
def test_changed_original_measurement_is_rejected(observation_fixture,tmp_path,target):
    root=observation_fixture;source=root/'observed'
    shutil.copytree(source,tmp_path/'results')
    expected=digest((source/'performance-results.json').read_bytes())
    if target=='summary-hash':expected='0'*64
    else:
        path=tmp_path/'results/query-normal/warmup'/target
        path.write_bytes(path.read_bytes()+b' ')
    with pytest.raises(ValueError):perf.verify_performance(root/'prepared',tmp_path/'results',expected_results_sha256=expected)


def test_wrong_plan_refused_before_any_child_or_output(observation_fixture,tmp_path,monkeypatch):
    def forbidden(*args,**kw):raise AssertionError('unbound child started')
    monkeypatch.setattr(perf,'observe_command',forbidden)
    with pytest.raises(ValueError):perf.run_performance(observation_fixture/'prepared',tmp_path/'result',expected_plan_sha256='0'*64,python=sys.executable,distribution='module')
    assert not (tmp_path/'result').exists()


def test_failed_median_and_exact_double_boundary_are_separate():
    data=rows()
    for row in data[1:4]:row['cpu_seconds']=1.5
    limits=dict(wall_ns=2_000_000_000,cpu_seconds=1,rss_bytes=1024)
    checked=perf.assess(data,limits)
    assert checked['failures']==['median_cpu_seconds']
    data=rows();data[-1]['cpu_seconds']=2;data[-1]['wall_ns']=4_000_000_000
    assert perf.assess(data,limits)['failures']==[]
