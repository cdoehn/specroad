"""Independent constraints, originals, real continuation and all numeric borders."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from analyzer_benchmark.records import TRIALS
from dev.final_preparation import low_resource as low
from dev.final_preparation.files import digest,encoded,inventory
from dev.final_preparation.fixtures import PRESETS
from test_low_resource_acceptance import low_workspace,distribution,invoke
from test_standard_performance import rows

__all__=['low_workspace']


@pytest.mark.parametrize('kind',['module','pyz'])
def test_constrained_process_completes_every_function_and_real_checkpoint(low_workspace,tmp_path,kind):
    scratch=tmp_path/'scratch';scratch.mkdir()
    shutil.copytree(low_workspace/'fixture/project',scratch/'project')
    before=inventory(low_workspace)
    raw=invoke([Path(low.__file__).with_name('limit_exec.py'),tmp_path/'limits.json',
        sys.executable,'-I','-B',Path(low.__file__).with_name('low_functions.py'),distribution(low_workspace,kind),scratch/'project'],cwd=scratch)
    value=json.loads(raw);limits=json.loads((tmp_path/'limits.json').read_bytes())
    assert value['complete'] and value['requirement_count']==3
    assert len(limits['cpu_affinity'])==1 and limits['address_space_limit_bytes']==[512*1024**2]*2
    assert value['process_limits']=={k:limits[k] for k in ('cpu_affinity','address_space_limit_bytes')}
    assert limits['wall_timeout'] is None and not limits['host_memory_limit_verified']
    commands={r['result']['command'] for r in value['results']}
    assert {'environment.check','validate','query','render','bundle.create','bundle.verify','bundle.extract','work.resume'}<=commands
    from specroad.model.plan_command_ids import COMMANDS
    assert value['plan_write_commands']==sorted(COMMANDS)
    resumed=[r for r in value['results'] if r['checkpoints']]
    assert len(resumed)>=2 and all(r['result']['command']=='work.resume' for r in resumed)
    assert all(r['result']['summary']['complete'] and r['result']['status']=='success' for r in value['results'])
    assert value['final_acceptance']=='pending' and not value['release_accepted']
    assert inventory(low_workspace)==before


def test_actual_hundred_thousand_receipts_remain_unopened(low_workspace,tmp_path):
    root=tmp_path/'project';root.mkdir()
    (root/'specroad.json').write_bytes((low_workspace/'fixture/project/specroad.json').read_bytes())
    receipts=root/'.specroad/transactions/receipts';receipts.mkdir(parents=True)
    args=[Path(low.__file__).with_name('preflight_probe.py'),distribution(low_workspace,'module'),root]
    before=json.loads(invoke(args))
    # One genuine large boundary. Other instrumentation tests need only 3 files.
    # No per-file fsync, full model, durable checkpoint or repeated fixture build.
    for number in range(100000):(receipts/(str(number)+'.json')).write_bytes(b'completed history, never a preflight input\n')
    assert sum(1 for _ in receipts.iterdir())==100000
    after=json.loads(invoke(args))
    assert before['accesses']==after['accesses']
    assert before['preflight']==after['preflight']
    assert all('receipts' not in p.split('/') for _,p in after['accesses'])
    assert after['handler_executed'] is False and not after['release_accepted']


@pytest.mark.parametrize('trial',TRIALS)
@pytest.mark.parametrize('metric,value,failure',[
    ('wall_ns',300_000_001,'individual_wall_ns'),
    ('cpu_seconds',.2000001,'individual_cpu_seconds'),
    ('maxrss_bytes',16*1024**2+1,'peak_rss'),
    ('exit_code',8,'invalid_or_incomplete_observation'),
    ('complete',False,'invalid_or_incomplete_observation')])
def test_preflight_numeric_and_completeness_limits_keep_every_bad_trial(trial,metric,value,failure):
    case=next(c for c in low.cases() if c['kind']=='preflight')
    data=rows()
    for row in data:row.update(wall_ns=150_000_000,cpu_seconds=.1,maxrss_bytes=16*1024**2)
    data[list(TRIALS).index(trial)][metric]=value
    result=low.assess_case(case,data)
    assert failure in result['failures'] and result['target_status']=='failed'
    assert not result['release_accepted']


@pytest.mark.parametrize('kind',['missing','reordered','duplicate','extra'])
def test_low_resource_never_selects_favorable_trial_subset(kind):
    case=next(c for c in low.cases() if c['kind']=='preflight');data=rows()
    if kind=='missing':data.pop()
    elif kind=='reordered':data.reverse()
    elif kind=='duplicate':data[1]=deepcopy(data[2])
    else:data.append(deepcopy(data[-1]))
    if kind=='missing':assert low.assess_case(case,data)['target_status']=='incomplete'
    elif kind=='extra':assert low.assess_case(case,data)['target_status']=='incomplete'
    else:
        with pytest.raises(ValueError):low.assess_case(case,data)


@pytest.mark.parametrize('fault',['history','model','handler','incomplete','baseline','number'])
def test_preflight_observations_cannot_hide_work_or_false_baselines(fault):
    case=next(c for c in low.cases() if c['kind']=='preflight')
    value=dict(format_version=1,kind='specroad-preflight-observation',complete=True,handler_executed=False,
        release_accepted=False,preflight=dict(preflight_passed=True,model_loaded=False,normal_operation_started=False,write_authorized=False),
        accesses=[['open','specroad.json']],cpu_ns=1,wall_ns=2,bootstrap_rss_bytes=10,maxrss_bytes=13,additional_rss_bytes=3)
    if fault=='history':value['accesses'].append(['os.scandir','.specroad/transactions/receipts'])
    elif fault=='model':value['accesses'].append(['open','spec/a.json'])
    elif fault=='handler':value['handler_executed']=True
    elif fault=='incomplete':value['complete']=False
    elif fault=='baseline':value['additional_rss_bytes']=0
    else:value['cpu_ns']=True
    with pytest.raises(ValueError):low.output_metrics(case,encoded(value),dict(cpu_seconds=0,wall_ns=0,maxrss_bytes=0))


@pytest.fixture(scope='module')
def low_observation(tmp_path_factory):
    root=tmp_path_factory.mktemp('low-observer')
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(PRESETS,'standard-small',dict(artifacts=4,relations=1,normative_bytes=0))
        patch.setattr(low,'HISTORY_COUNTS',(0,3))
        original=low.cases
        # Real cold preflight only. Ordinary correctness tests do not run the
        # deferred full reference matrix or six complete CRUD workflows.
        patch.setattr(low,'cases',lambda:[c for c in original() if c['kind']=='preflight'])
        plan=low.prepare_low_resource(Path(__file__).resolve().parents[1],root/'prepared')
        binding=digest((root/'prepared/low-resource.json').read_bytes())
        low.run_low_resource(root/'prepared',root/'observed',expected_plan_sha256=binding,python=sys.executable,distribution='pyz')
        yield root


def test_independent_original_verifier_keeps_actual_host_failures(low_observation):
    root=low_observation;before=inventory(root)
    raw=(root/'observed/low-resource-results.json').read_bytes()
    verified=low.verify_low_resource(root/'prepared',root/'observed',expected_results_sha256=digest(raw))
    assert inventory(root)==before and verified['final_acceptance']=='pending' and not verified['release_accepted']
    binding = verified['reference_binding']
    assert (binding['preset'], binding['distribution']) == ('constrained', 'pyz')
    assert binding['python_minor'] == f'{sys.version_info.major}.{sys.version_info.minor}'
    assert binding['plan_sha256'] == digest((root/'prepared/low-resource.json').read_bytes())
    summary=json.loads(raw)
    assert set(summary['invalid_platform_reasons'])<=set(verified['failures'])
    for report in summary['reports']:
        row=report['rows'][0]
        assert row['complete'] and row['exit_code']==0
        assert row['wall_ns']>0 and row['cpu_seconds']>0
        assert row['process_observation']['maxrss_bytes']>=row['maxrss_bytes']
        if row['invalid_window_reasons']:assert report['case_id']+':invalid_observation' in verified['failures']


@pytest.mark.parametrize('name',['stdout','time.txt','observation.json','environment-samples.json','summary'])
def test_changed_low_resource_original_is_rejected(low_observation,tmp_path,name):
    root=low_observation;shutil.copytree(root/'observed',tmp_path/'changed')
    raw=(root/'observed/low-resource-results.json').read_bytes();binding=digest(raw)
    path=tmp_path/'changed'/('low-resource-results.json' if name=='summary' else 'preflight-0/warmup/'+name)
    path.write_bytes(path.read_bytes()+b' ')
    with pytest.raises(ValueError):low.verify_low_resource(root/'prepared',tmp_path/'changed',expected_results_sha256=binding)


def test_binding_failure_prevents_process_or_output(low_observation,tmp_path,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('unbound process started')
    monkeypatch.setattr(low,'observe_command',forbidden)
    with pytest.raises(ValueError):low.run_low_resource(low_observation/'prepared',tmp_path/'out',expected_plan_sha256='0'*64,python=sys.executable,distribution='pyz')
    assert not (tmp_path/'out').exists()


@pytest.mark.parametrize('fault',['assessment','profile','case-inventory'])
def test_rehashed_summary_cannot_replace_independent_oracles(low_observation,tmp_path,fault):
    root=low_observation;shutil.copytree(root/'observed',tmp_path/'changed')
    path=tmp_path/'changed/low-resource-results.json';value=json.loads(path.read_bytes())
    if fault=='assessment':value['reports'][0]['assessment']['target_status']='forged'
    elif fault=='profile':value['profile']='standard'
    else:value['reports'].pop()
    raw=encoded(value);path.write_bytes(raw)
    with pytest.raises(ValueError):low.verify_low_resource(root/'prepared',tmp_path/'changed',expected_results_sha256=digest(raw))


@pytest.mark.parametrize('options',[['--resource-profile','unknown'],['--memory-budget-mib','0'],['--cpu-budget-ms','-1'],['--step-wall-ms','nan']])
def test_invalid_new_validation_policy_is_usage_failure_without_project_effects(low_workspace,options):
    from specroad.cli.application import dispatch_result
    project=low_workspace/'fixture/project';before=inventory(project)
    result=dispatch_result(['validate','--project',str(project),*options])
    assert result.exit_code==2 and result.result is None
    assert inventory(project)==before
