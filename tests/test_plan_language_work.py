"""Native durable Plan request construction, distinct from normative writes."""
from pathlib import Path

import pytest

from specroad.cli.results import thaw
from specroad.work.analyzer import checked
from support.plan_language import project, PLAN, ENTRY
from support.read_only import inventory
from test_analyzer_work import recorded, early, finish, store_at
from test_analyzer_cli import BUILTIN


@pytest.mark.parametrize('fields',[[],['--field','/title']])
def test_early_v3_plan_request_reopens_and_seals_every_selected_subject(tmp_path,fields):
    root=tmp_path/'project'; _,_,r,_=project(root);before=inventory(root)
    result=early(['request','--project',str(root),'--analyzer',BUILTIN,'--subject',PLAN,
        '--subject',ENTRY,'--subject',r['id'],'--work-dir',str(tmp_path/'work'),*fields],tmp_path)
    assert result.exit_code==8, result.as_dict()
    path=Path(result.continuation.claim.work_dir)
    control,request,_=checked(store_at(path).read())
    assert request is None and control['format_version']=='analyzer-work-request-v3'
    assert control['field_pointers']==(['/title'] if fields else None)
    complete=finish(path,tmp_path)
    assert complete.exit_code==0, complete.as_dict()
    data=thaw(complete.result)['data']
    assert [(s['artifact_id'],s['field_pointer']) for s in data['subjects']]==(
        [(identity,'/title') for identity in (PLAN,ENTRY,r['id'])] if fields else
        [(PLAN,'/description'),(PLAN,'/title'),(ENTRY,'/description'),(ENTRY,'/title'),(r['id'],'/statement')])
    assert data['context']['resources'][0]['value']['artifact_ids']==[PLAN,ENTRY]
    assert checked(store_at(path).read())[1].data==data
    assert inventory(root)==before


def test_new_requirement_only_work_remains_v2_even_with_plans_in_project(tmp_path):
    root=tmp_path/'project'; project(root)
    result=early(['request','--project',str(root),'--analyzer',BUILTIN,
        '--work-dir',str(tmp_path/'work')],tmp_path)
    assert result.exit_code==8
    control,_,_=checked(store_at(result.continuation.claim.work_dir).read())
    assert control['format_version']=='analyzer-work-request-v2' and control['field_pointers']==['/statement']
    complete=finish(result.continuation.claim.work_dir,tmp_path)
    assert complete.exit_code==0 and thaw(complete.result)['data']['context']['resources']==[]
