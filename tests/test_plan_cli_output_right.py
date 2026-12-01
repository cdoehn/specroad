"""21.t.R: early failures, real export bytes, large results and preserved Force."""
from dataclasses import replace
from hashlib import sha256
from io import StringIO
import json
import pytest
from specroad.cli import main
from specroad.cli.application import execute,execute_request,CommandResponse
from specroad.cli.results import CommandResult,ResultReference,ResultStatus,serialize_result,thaw
from test_plan_cli_output import forced_result
from support.read_only import inventory


@pytest.mark.parametrize('invalid',[
    {'command_id':'invalid command'}, {'command_id':'help','unexpected':True},
    {'command_id':'help','arguments':{'bad':1}}, {'command_id':'help','force':'yes'},
    {'command_id':'help','force_reason':'orphan'},
])
def test_recognizable_json_survives_rejected_structured_request(invalid):
    response=execute_request({**invalid,'options':{'--format':'json','--quiet':True}})
    assert response.result.exit_code==2 and response.options['--format']=='json'
    assert response.options['--quiet'] is True
    data=json.loads(serialize_result(response.result))
    assert data['status']=='failed' and not data['summary']['complete'] and data['diagnostics']


@pytest.mark.parametrize('arguments,expected',[
    (['missing','--format=json'], 'json'),
    (['missing','--','--format=json'],'pretty'),
    (['missing','--format=json','--format=pretty'],'pretty'),
    (['missing','--format'],'pretty'),
    (['plan','nonesuch','--format','json'],'json'),
])
def test_unknown_commands_use_only_unambiguous_option_controls(arguments,expected):
    response=execute(arguments)
    assert response.result.exit_code==2
    assert response.options.get('--format','pretty')==expected


def test_missing_project_is_structured_before_any_project_load(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);before=inventory(tmp_path);out=StringIO()
    code=main(['plan','show','SR-IPLAN-'+'0'*26,'--format=json','--quiet'],stdout=out,stderr=StringIO())
    data=json.loads(out.getvalue());assert code in (2,3,5) and data['status']=='failed'
    assert data['diagnostics'] and not data['summary']['complete'] and data['project'] is None
    assert inventory(tmp_path)==before


@pytest.mark.parametrize('kind',['export','bundle'])
def test_real_payload_publication_never_shares_stdout_with_json_result(tmp_path,kind):
    from test_project_export import project
    from specroad.bundles import verify_bundle
    root=tmp_path/'project';_,rule=project(root);before=inventory(root)
    output='generated/result.ndjson' if kind=='export' else 'generated/result.zip'
    arguments=(['export','ndjson','--scope','project','--mapping',rule.key,'--mapping-sha256',rule.sha256]
               if kind=='export' else ['bundle','create','--scope','project'])
    out=StringIO();code=main([*arguments,'--project',str(root),'--output',output,'--format=json'],stdout=out,stderr=StringIO())
    result=json.loads(out.getvalue());assert code==0,result
    raw=(root/output).read_bytes()
    if kind=='export':assert result['result']['manifest']['output_sha256']==sha256(raw).hexdigest()
    else:
        assert result['result']['file']['sha256']==sha256(raw).hexdigest()
        assert verify_bundle(raw)['model_root_verified']
    assert result['format_version']=='2.1.0' and result['command'] in ('export','bundle.create')
    assert tuple(r for r in inventory(root) if not r[0].startswith('generated'))==before


@pytest.mark.parametrize('quiet',[False,True])
def test_large_forced_machine_result_is_complete_under_short_writes(monkeypatch,quiet):
    result=replace(forced_result(),result={'plan_impacts':[{'id':str(i),'value':'x'*160} for i in range(4000)]})
    class ShortStream(StringIO):
        def write(self,value):return super().write(value[:37])
    out=ShortStream();err=StringIO()
    monkeypatch.setattr('specroad.cli.execute',lambda *a,**kw:CommandResponse(result,{'--format':'json','--quiet':quiet}))
    code=main(['--format=json'],stdout=out,stderr=err)
    assert code==0 and json.loads(out.getvalue())==result.as_dict()
    assert len(json.loads(out.getvalue())['result']['plan_impacts'])==4000


@pytest.mark.parametrize('fmt',['pretty','json','sarif'])
def test_unavailable_external_result_retains_negative_facts_without_success(tmp_path,monkeypatch,fmt):
    result=forced_result();path=tmp_path/'complete.json';raw=b'{"complete":true}';path.write_bytes(raw)
    reference=ResultReference(str(path),'application/json',len(raw),sha256(raw).hexdigest(),'fixture-v1')
    result=replace(result,result=None,result_ref=reference,details={'plan_impacts':['retained-impact']})
    path.unlink();seen=[]
    class Presenter:
        def __init__(self,*a,**k):pass
        def phase(self,*a):pass
        def finish(self,result):seen.append(result.as_dict())
    monkeypatch.setattr('specroad.cli.PrettyRenderer',Presenter)
    monkeypatch.setattr('specroad.cli.execute',lambda *a,**kw:CommandResponse(result,{'--format':fmt}))
    out=StringIO();code=main(['--format='+fmt],stdout=out,stderr=StringIO())
    data=seen[0] if fmt=='pretty' else json.loads(out.getvalue())
    assert code==5 and data['status']=='failed' and data['result_ref'] is None
    assert not data['summary']['complete'] and data['summary']['validation_status']=='invalid'
    assert data['summary']['force']==thaw(result.force)
    assert data['summary']['plan_impacts']==['retained-impact']
    assert data['summary']['delivery_failure']['original_status']=='forced'
    assert {r['code'] for r in data['diagnostics']}=={'CORE_MODEL','CORE_ENVIRONMENT'}


def test_sarif_keeps_complete_negative_plan_and_force_envelope():
    result=forced_result();data=json.loads(serialize_result(result,'sarif'))
    assert data['runs'][0]['properties']['specroad']==result.as_dict()
    assert data['runs'][0]['results'][0]['level']=='error'
    assert result.status is ResultStatus.FORCED and result.validation_status=='invalid'


def test_text_delivery_rechecks_external_bytes_before_emitting_a_success(tmp_path,monkeypatch):
    from specroad.cli.results import OperationFailure,FailureKind
    from specroad.cli.presentation import PrettyRenderer
    path=tmp_path/'result.json';raw=b'{}';path.write_bytes(raw)
    reference=ResultReference(str(path),'application/json',len(raw),sha256(raw).hexdigest(),'fixture-v1')
    result=replace(forced_result(),result=None,result_ref=reference)
    checks=[];received=[];verify=ResultReference.verify
    def unavailable(self):
        checks.append(self)
        if len(checks)>1:raise OperationFailure(FailureKind.ENVIRONMENT,'Synthetic lost publication')
        verify(self)
    class Presenter(PrettyRenderer):
        def finish(self,outcome):
            received.append(outcome)
            return super().finish(outcome)
    monkeypatch.setattr(ResultReference,'verify',unavailable)
    monkeypatch.setattr('specroad.cli.PrettyRenderer',Presenter)
    monkeypatch.setattr('specroad.cli.execute',lambda *a,**kw:CommandResponse(result,{'--format':'pretty'}))
    code=main([],stdout=StringIO(),stderr=StringIO())
    assert code==5 and len(checks)==2
    assert received[-1].status is ResultStatus.FAILED and received[-1].force==result.force
    assert received[-1].validation_status=='invalid' and not received[-1].complete
