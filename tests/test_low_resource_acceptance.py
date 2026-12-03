"""20.j: actual portable calls on tiny complete inputs; no reference timing pass."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from build_core import build_core
from dev.final_preparation import low_resource as low
from dev.final_preparation.files import digest, encoded, inventory
from dev.final_preparation.fixtures import PRESETS, generate, identity
from dev.final_preparation.performance_cases import WRITE_DRIVER
from dev.final_preparation.performance_results import complete_result


@pytest.fixture(scope='module')
def low_workspace(tmp_path_factory):
    root=tmp_path_factory.mktemp('low-resource')
    build_core(Path(__file__).resolve().parents[1]/'src',root/'distribution')
    generate(root/'fixture',artifacts=4,relations=1,normative_bytes=0,plans=2,depth=2,overlap=2)
    return root


def distribution(root,kind):
    return root/'distribution'/('module' if kind=='module' else 'specroad.pyz')


def invoke(command,**kwargs):
    result=subprocess.run([sys.executable,'-I','-B',*map(str,command)],capture_output=True,check=False,**kwargs)
    if result.returncode:
        pytest.fail('native child failed ('+str(result.returncode)+')\n'
            +result.stdout.decode('utf-8',errors='replace')+'\n'
            +result.stderr.decode('utf-8',errors='replace'), pytrace=False)
    return result.stdout


@pytest.mark.parametrize('kind',['module','pyz'])
@pytest.mark.parametrize('profile',['constrained','standard'])
def test_full_validation_selects_real_profile_and_complete_native_result(low_workspace,kind,profile):
    before=inventory(low_workspace)
    raw=invoke([distribution(low_workspace,kind),'validate','--project',low_workspace/'fixture/project',
        '--resource-profile',profile,'--metrics','--format','json'])
    value=complete_result(raw);runtime=value['summary']['runtime']
    assert value['command']=='validate' and value['summary']['complete'] and value['result'] is not None
    assert runtime['profile']==profile
    assert runtime['effective_budgets']['memory']['value']==(256 if profile=='constrained' else 1024)*1024**2
    assert runtime['observation_scope']=='parsed_command_through_result_assembly'
    assert not runtime['includes_interpreter_start'] and not runtime['includes_result_delivery']
    assert inventory(low_workspace)==before


@pytest.mark.parametrize('kind',['module','pyz'])
def test_profile_reaches_native_plan_write_and_retains_publication(low_workspace,tmp_path,kind):
    before=inventory(low_workspace)
    scratch=tmp_path/'scratch';scratch.mkdir();project=scratch/'project'
    shutil.copytree(low_workspace/'fixture/project',project)
    fields=scratch/'fields.json';fields.write_bytes(encoded(dict(title='Constrained native write')))
    value=complete_result(invoke(['-c',WRITE_DRIVER,distribution(low_workspace,kind),project,
        'plan','update',identity('IPLAN',1),'--project',project,'--input',fields,
        '--actor-type','human','--actor-id','synthetic-test','--resource-profile','constrained','--metrics','--format','json'],cwd=scratch))
    assert value['result']['outcome']['audit']['write_state']=='committed'
    assert value['summary']['runtime']['profile']=='constrained'
    from specroad.storage.plan_markdown import parse_plan
    path='spec/implementation-plans/'+identity('IPLAN',1)+'.md'
    plan=parse_plan((project/path).read_bytes(),path=path).projections[0].data
    assert plan['title']=='Constrained native write' and plan['revision']==2
    assert inventory(low_workspace)==before


@pytest.mark.parametrize('kind',['module','pyz'])
@pytest.mark.parametrize('command',list(low.BOOTSTRAP))
def test_cold_bootstrap_in_broken_project_is_read_only(low_workspace,tmp_path,kind,command):
    (tmp_path/'specroad.json').write_bytes(b'invalid project')
    (tmp_path/'.specroad/transactions/pending').mkdir(parents=True)
    (tmp_path/'.specroad/transactions/pending/journal.json').write_bytes(b'pending')
    before=inventory(tmp_path)
    raw=invoke([distribution(low_workspace,kind),*low.BOOTSTRAP[command]],cwd=tmp_path)
    if command!='help':assert complete_result(raw)['command']==command
    assert inventory(tmp_path)==before


@pytest.mark.parametrize('kind',['module','pyz'])
def test_internal_native_preflight_observes_no_history_or_model(low_workspace,tmp_path,kind):
    project=tmp_path/'project';project.mkdir()
    (project/'specroad.json').write_bytes((low_workspace/'fixture/project/specroad.json').read_bytes())
    receipts=project/'.specroad/transactions/receipts';receipts.mkdir(parents=True)
    for i in range(3):(receipts/(str(i)+'.json')).write_bytes(b'inaccessible history')
    for name in ('spec','attachments','archive','.specroad/cache'):
        (project/name).mkdir(parents=True);(project/name/'not-opened').write_bytes(b'not metadata')
    before=inventory(project)
    raw=invoke([Path(low.__file__).with_name('preflight_probe.py'),distribution(low_workspace,kind),project])
    value=json.loads(raw);case=next(c for c in low.cases() if c['kind']=='preflight')
    metrics=low.output_metrics(case,raw,dict(cpu_seconds=0,wall_ns=0,maxrss_bytes=0))
    assert value['preflight']['preflight_passed'] and value['handler_executed'] is False
    assert value['cpu_ns']>0 and value['wall_ns']>0
    assert metrics['maxrss_bytes']==value['additional_rss_bytes']
    assert all('receipts' not in path.split('/') for _,path in value['accesses'])
    assert inventory(project)==before and not value['release_accepted']


def test_preparation_keeps_full_reference_dimensions_but_tiny_behavior_fixture(tmp_path,monkeypatch):
    assert PRESETS['standard-small']==dict(artifacts=1000,relations=5000,normative_bytes=10*1024**2)
    assert low.HISTORY_COUNTS==(0,100000)
    monkeypatch.setitem(PRESETS,'standard-small',dict(artifacts=4,relations=1,normative_bytes=0))
    monkeypatch.setattr(low,'HISTORY_COUNTS',(0,3))
    plan=low.prepare_low_resource(Path(__file__).resolve().parents[1],tmp_path/'prepared')
    checked,recipe,binding=low.check_plan(tmp_path/'prepared')
    assert checked==plan and binding==digest((tmp_path/'prepared/low-resource.json').read_bytes())
    assert checked['final_acceptance']=='pending' and checked['measurement_status']=='not_run'
    assert recipe['distributions']==['module','pyz'] and recipe['runtimes']==['3.10','3.11','3.12','3.13','3.14']
    assert next(c for c in checked['cases'] if c['case_id']=='validate')['limits']==dict(cpu_seconds=2,wall_ns=3_000_000_000,rss_bytes=256*1024**2)
    (tmp_path/'prepared/history/3/.specroad/transactions/receipts/1.json').write_bytes(b'changed')
    with pytest.raises(ValueError):low.check_plan(tmp_path/'prepared')
