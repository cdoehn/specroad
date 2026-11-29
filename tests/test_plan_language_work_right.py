"""v3 persistence, original preservation and old construction compatibility."""
from copy import deepcopy
from hashlib import sha256

import pytest

from specroad.cli.application import dispatch_result
from specroad.cli.commands import builtin_registry
from specroad.cli.results import thaw
from specroad.work.analyzer import checked,resume_analyzer_work
from specroad.work._analyzer_request import command_binding
from specroad.work._analyzer_checkpoint import _capture
from specroad.work._data_contract import WorkManifestError
from support.plan_language import project,PLAN,ENTRY,PATH
from support.read_only import inventory
from test_analyzer_work import recorded,early,finish,store_at
from test_analyzer_cli import BUILTIN


def begun(tmp_path,name='request',*,entry_changes=None):
    root=tmp_path/'project';project(root,entry_changes=entry_changes)
    result=early([name,'--project',str(root),'--analyzer',BUILTIN,'--subject',ENTRY,
        '--work-dir',str(tmp_path/'work')],tmp_path)
    assert result.exit_code==8, result.as_dict()
    return root,store_at(result.continuation.claim.work_dir)


def test_early_plan_source_update_is_captured_before_first_seal(tmp_path):
    root,store=begun(tmp_path)
    path=root/PATH;path.write_bytes(b'<!-- before seal -->\n'+path.read_bytes())
    snapshot=resume_analyzer_work(store);_,request,_=checked(snapshot)
    assert request.data['context']['resources'][0]['value']['byte_sha256']==sha256(path.read_bytes()).hexdigest()
    assert finish(tmp_path/'work',tmp_path).exit_code==0


def test_sealed_plan_work_exports_restores_and_finishes_without_live_source(tmp_path):
    root,store=begun(tmp_path)
    resume_analyzer_work(store)
    saved=store.read();_,request,_=checked(saved)
    packages=tmp_path/'packages';packages.mkdir();zip_path=packages/'work.zip'
    result=dispatch_result(['work','export',str(tmp_path/'work'),'--output',str(zip_path)],cwd=tmp_path)
    assert result.exit_code==0,result.as_dict()
    root.rename(tmp_path/'old-project')
    result=dispatch_result(['work','restore',str(zip_path),'--output',str(tmp_path/'restored')],cwd=tmp_path)
    assert result.exit_code==0,result.as_dict()
    assert store_at(tmp_path/'restored').read().raw==saved.raw
    result=finish(tmp_path/'restored',tmp_path)
    assert result.exit_code==0 and thaw(result.result)['data']==request.data


def test_unavailable_run_keeps_all_plan_subjects_and_never_repeats_finished_units(tmp_path,monkeypatch):
    # T.7 abstains on the short original title before checking model availability.
    _assert_unavailable_work(tmp_path,monkeypatch,entry_changes=None,
        run_status='partial',expected={
            '/title':('undetermined','undetermined','insufficient_text'),
            '/description':('open','unavailable','analyzer_model_unavailable')})


def test_unavailable_run_with_two_long_plan_fields_keeps_both_units_open(tmp_path,monkeypatch):
    _assert_unavailable_work(tmp_path,monkeypatch,
        entry_changes={'title':'Preserve the complete implementation history'},
        run_status='unavailable',expected={
            '/title':('open','unavailable','analyzer_model_unavailable'),
            '/description':('open','unavailable','analyzer_model_unavailable')})


def _assert_unavailable_work(tmp_path,monkeypatch,*,entry_changes,run_status,expected):
    from specroad.analyzers._work_worker import WorkWorker
    root,store=begun(tmp_path,'run',entry_changes=entry_changes);before=inventory(root)
    calls=[];original=WorkWorker.subject
    def observed(self,request,pair):
        calls.append(pair['subject_key']);return original(self,request,pair)
    # Observe the real isolated Core worker; no replacement scores or results.
    monkeypatch.setattr(WorkWorker,'subject',observed)
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==5,result.as_dict()
    package=thaw(result.result)['data'];report=package['reports'][0]
    request=package['request'];subjects=report['subjects']
    assert len(subjects)==len(request['subjects'])==2
    originals={s['subject_key']:s for s in request['subjects']}
    assert {s['field_pointer'] for s in subjects}==set(expected)
    assert report['run_status']==run_status
    coverage={name:[] for name in ('expected','done','undetermined','failed','open')}
    for subject in subjects:
        key=subject['subject_key'];status,decision_status,reason=expected[subject['field_pointer']]
        assert subject['status']==status and subject['artifact_id']==ENTRY
        assert all(subject[k]==v for k,v in originals[key].items() if k!='value')
        decision=subject['payload']['specroad.language_detection']['decision']
        assert decision['status']==decision_status and decision['reason']==reason
        assert decision['language'] is None and decision['scores']==[]
        assert subject['payload']['specroad.language_detection']['comparison'] is None
        coverage['expected'].append(key);coverage[status].append(key)
    coverage={name:sorted(keys) for name,keys in coverage.items()}
    coverage['counts']={name:len(keys) for name,keys in coverage.items()}
    assert report['coverage']==coverage
    assert report['coverage']['counts']['done']==report['coverage']['counts']['failed']==0
    source=request['context']['resources'][0]['value']
    assert source['artifact_ids']==[ENTRY]
    assert source['byte_sha256']==sha256((root/PATH).read_bytes()).hexdigest()
    assert sorted(calls)==coverage['expected'] and len(calls)==len(set(calls))==2
    saved=store.read().raw
    repeated=dispatch_result(['work','resume',str(tmp_path/'work')],cwd=tmp_path)
    assert repeated.exit_code==5 and repeated.result==result.result
    assert len(calls)==2 and store.read().raw==saved and inventory(root)==before


@pytest.mark.parametrize('version',['analyzer-work-request-v1','analyzer-work-request-v2'])
def test_old_plan_construction_keeps_explicit_fields_and_original_context_contract(tmp_path,version):
    _,store=begun(tmp_path)
    value=store.read().as_dict();control=deepcopy(value['normalized_arguments']['construction'])
    control['format_version']=version;control['field_pointers']=['/title']
    if version.endswith('v1'):del control['fail_on']
    arguments=dict(analysis_id=value['normalized_arguments']['analysis_id'],construction=control)
    binding=command_binding(builtin_registry(),'analyzer.request',arguments)
    assert binding['normalized_arguments']==arguments
    request=_capture(control,arguments['analysis_id'])
    assert [(s['artifact_id'],s['field_pointer']) for s in request.data['subjects']]==[(ENTRY,'/title')]
    assert request.data['context']['resources']==control['supplied']['context']==[]
    assert control['format_version']==version


def test_v3_requires_plan_selection_and_does_not_reinterpret_requirement_defaults(tmp_path):
    _,store=begun(tmp_path)
    arguments=store.read().as_dict()['normalized_arguments']
    arguments['construction']['subject_ids']=None
    with pytest.raises(WorkManifestError):command_binding(builtin_registry(),'analyzer.request',arguments)
