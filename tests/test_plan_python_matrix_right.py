"""Real relocated/no-pip installs, offered analyzers and fresh-process Work."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

import pytest

from support.analyzer_acceptance import invoke_case
from support.analyzer_runtimes import runtime_factory
from support.plan_language import project as language_project, PLAN, ENTRY
from support.plan_python_matrix import small_project, plan_program, native_program
from support.portable import files_under
from support.processes import run_python
from support.python_matrix import MINORS, runtime_evidence
from test_acceptance_python_matrix import matrix_runtimes, matrix_distribution


@pytest.mark.parametrize('minor', MINORS)
@pytest.mark.parametrize('route', ('module','pyz'))
def test_relocated_unactivated_no_pip_build_keeps_plan_and_force_semantics(tmp_path,matrix_distribution,matrix_runtimes,minor,route,record_property):
    row=matrix_runtimes[minor];original=matrix_distribution[route=='pyz']
    copied=tmp_path/'relocated';shutil.copytree(original.parent,copied)
    source=copied/original.name
    environment=tmp_path/'venv'
    created=run_python(['-I','-S','-B','-c',
        'import venv;venv.EnvBuilder(with_pip=False,symlinks=False).create('+repr(str(environment))+')'],
        tmp_path,python=row['executable'],capture=True)
    assert created.returncode==0,created.stderr
    executable=environment/'bin/python';assert executable.is_file()
    assert not list(environment.glob('lib/python*/site-packages/pip*'))
    unactivated={**row,'executable':str(executable),'sha256':sha256(executable.read_bytes()).hexdigest()}
    root=tmp_path/'project';requirements,plans=small_project(root)
    cwd=tmp_path/'unrelated';cwd.mkdir()
    for name in ('specroad','numpy','py3langid','patchharbor','sitecustomize'):
        (cwd/(name+'.py')).write_text('raise AssertionError("foreign cwd import")\n')
    protected=files_under(copied),files_under(environment)
    actual=native_program(unactivated,minor,source,cwd,plan_program(root,cwd,requirements,plans))
    assert actual['runtime']['runtime']['python_version']==row['version']
    assert actual['progress']==100 and not actual['git_created']
    assert (files_under(copied),files_under(environment))==protected
    record_property('relocated_plan_matrix',json.dumps({'runtime':runtime_evidence(unactivated,minor,source,cwd),
        'result':actual},sort_keys=True))


@pytest.mark.parametrize('minor', MINORS)
@pytest.mark.parametrize('route', ('module','pyz'))
def test_distribution_request_uses_real_offered_language_runtime_without_changing_originals(tmp_path,monkeypatch,matrix_distribution,matrix_runtimes,runtime_factory,minor,route,record_property):
    from specroad.analyzers.requests import AnalyzerRequest
    from specroad.analyzers.evaluation import evaluate_reports
    from specroad.analyzers.file_adapter import default_inputs
    from specroad.model.canonical import canonical_json_bytes
    row=matrix_runtimes[minor];source=matrix_distribution[route=='pyz']
    root=tmp_path/'project';_,_,requirement,_=language_project(root)
    cwd=tmp_path/'request-host';cwd.mkdir();before=files_under(root)
    body=('from specroad.analyzers.subjects import request_from_project\n'
        + 'from specroad.analyzers.file_adapter import default_inputs\n'
        + 'request=request_from_project(Path('+repr(str(root))+'),**default_inputs({}),subject_ids='
        + repr([PLAN,ENTRY,requirement['id']])+',analysis_id="portable-plan-original")\n'
        + 'assert not any(n.split(".")[0] in ("numpy","py3langid","patchharbor") for n in sys.modules)\n'
        + 'print(json.dumps(request.data))\n')
    request=AnalyzerRequest(canonical_json_bytes(native_program(row,minor,source,cwd,body)))
    runtime=runtime_factory(minor)
    package=invoke_case(monkeypatch,runtime,request,protected_paths=(root,))
    report=package.reports[0].data
    assert package.request.canonical_bytes==request.canonical_bytes
    assert report['run_status']=='complete'
    counts=report['coverage']['counts']
    assert counts['expected']==counts['done']+counts['undetermined']==5
    assert counts['open']==counts['failed']==0
    originals={s['subject_key']:s for s in request.data['subjects']}
    assert {s['subject_key'] for s in report['subjects']}==set(originals)
    for subject in report['subjects']:
        assert all(subject[k]==value for k,value in originals[subject['subject_key']].items() if k!='value')
    assert report['engine']['model_sha256']['value']==runtime[2]['model']['sha256']
    assert report['operational']['test_probe']['model_loads']==1
    assert evaluate_reports([package.canonical_bytes],project=root,current_inputs=default_inputs({})).data['all_reports_current']
    assert files_under(root)==before
    record_property('portable_plan_analyzer',json.dumps({'runtime':runtime_evidence(row,minor,source,cwd),
        'request_sha256':sha256(request.canonical_bytes).hexdigest(),
        'package_sha256':sha256(package.canonical_bytes).hexdigest(),'engine':report['engine']},sort_keys=True))


@pytest.mark.parametrize('minor', MINORS)
@pytest.mark.parametrize('route', ('module','pyz'))
def test_plan_work_resumes_full_originals_in_a_new_isolated_process(tmp_path,matrix_distribution,matrix_runtimes,minor,route,record_property):
    row=matrix_runtimes[minor];source=matrix_distribution[route=='pyz']
    root=tmp_path/'project';requirements,plans=small_project(root)
    cwd=tmp_path/'unrelated';cwd.mkdir();work=tmp_path/'work';before=files_under(root)
    bindings='root=Path('+repr(str(root))+')\nwork=Path('+repr(str(work))+')\ntarget='+repr(plans[0][0]['id'])+'\n'
    first=native_program(row,minor,source,cwd,bindings+r'''
from specroad.cli.application import dispatch_result
from specroad.runtime.consumption import CounterSample,WorkConsumption
clock=0
def sample():
    global clock
    clock+=2000000
    return CounterSample(clock,clock,1)
result=dispatch_result(['plan','coverage',target,'--project',str(root),
    '--work-dir',str(work),'--step-wall-ms','1'],cwd=Path.cwd(),consumption=WorkConsumption(sampler=sample))
assert result.exit_code==8 and result.result is None,result.as_dict()
assert result.continuation.claim.completed_units>0
print(json.dumps(result.as_dict()))
''')
    assert first['summary']['complete'] is False and files_under(root)==before
    continued=native_program(row,minor,source,cwd,bindings+r'''
from specroad.cli.application import dispatch_result
from specroad.cli.results import thaw
from specroad.query.plan_coverage import read_plan_coverage
from specroad.work.open_existing import open_existing_work
from specroad.cli.commands import builtin_registry
store=open_existing_work(work,registry=builtin_registry())
initial=store.read().as_dict()
assert initial['progress']['completed_units']>0
previous=initial['progress']['completed_units']
resume_progress=[]
# A fresh process has another work window, not a guarantee of completion.
# Keep the real policy and require durable progress for every continuation.
while True:
    result=dispatch_result(['work','resume',str(work)],cwd=Path.cwd())
    state=store.read().as_dict()
    progress=state['progress']['completed_units']
    assert state['work_id']==initial['work_id'] and progress>=previous
    resume_progress.append(state['progress'])
    if result.exit_code!=8:
        break
    assert progress>previous and state['state']=='running',result.as_dict()
    assert not result.complete and result.result is None and result.result_ref is None
    assert result.continuation.claim.completed_units==progress
    previous=progress
assert result.exit_code==0,result.as_dict()
assert result.complete and state['state']=='completed'
assert progress==state['progress']['total_units']
if result.result_ref is not None:
    result.result_ref.verify();value=json.loads(Path(result.result_ref.path).read_bytes())
else:value=thaw(result.result)
assert value['data']['observation']==read_plan_coverage(root,[target])
assert value['data']['observation']['total_requirements']==2
print(json.dumps({'runtime':sys.version.split()[0],'result':value,'resume_progress':resume_progress,
    'work':open_existing_work(work,registry=builtin_registry()).read().as_dict()}))
''')
    assert continued['runtime']==row['version'] and files_under(root)==before
    record_property('portable_plan_work',json.dumps({'runtime':runtime_evidence(row,minor,source,cwd),
        'initial':first,'continued':continued},sort_keys=True))
