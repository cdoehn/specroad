"""Actual source codecs, native target transactions and original input guards."""
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from test_work_archive import foreign_zip
import pytest
from specroad.changes import PublicationAuthority
from specroad.cli.application import execute_request
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.mappings import ExchangeMapping
from support.acceptance_cli import csv_inputs, import_apply_request
from support.read_only import inventory, no_write_attempts
from support.model import put
from support.exchange_mappings import mapping_value, registry_value


def call(request,root,*,authorize=None):
    return execute_request(request,cwd=root,context_builder=InvocationContextBuilder(
        publication_authority=None if authorize is None else PublicationAuthority('owned-import-test','1',authorize))).result


@pytest.mark.parametrize('strategy',['skip','error','update_if_unchanged','create_new_revision'])
def test_csv_plan_reads_real_fields_and_does_not_publish(tmp_path,strategy):
    root=tmp_path/'project';request,metadata,template=csv_inputs(root)
    metadata['strategy']=strategy;put(root,'import-request.json',jcs(metadata))
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    plan=result.as_dict()['result']['plan']
    assert plan['input_parsed'] and plan['plan_valid']
    rows=plan['change_plan']['result_artifacts']
    after=next(row['artifact'] for row in rows if row['artifact']['id']==template['id'])
    assert after['statement']=='Actual CSV statement.'
    assert after['external_identities'][0]['external_id']=='supplier-new'
    assert inventory(root)==before and not (root/artifact_path('goal',template['id'],'SR')).exists()


def test_csv_publication_has_actual_completion_and_exact_repeat(tmp_path):
    root=tmp_path/'project';request,metadata,template=import_apply_request(root)
    before=inventory(root)
    with no_write_attempts(): denied=call(request,root)
    assert denied.exit_code==7 and inventory(root)==before
    result=call(request,root,authorize=lambda check: True)
    assert result.exit_code==0,result.as_dict()
    value=result.as_dict()['result'];outcome=value['outcome']
    assert value['import_completed'] and not value['historical_completion']
    assert outcome['completion']['current_target_verified'] and outcome['completion']['cleanup_completed']
    path=root/artifact_path('goal',template['id'],'SR')
    assert json.loads(path.read_bytes())['statement']=='Actual CSV statement.'
    before=inventory(root)
    with no_write_attempts(): repeated=call(request,root,authorize=lambda check: pytest.fail('must use confirmed receipt'))
    assert repeated.exit_code==0,repeated.as_dict()
    value=repeated.as_dict()['result']
    assert value['historical_completion'] and value['outcome']['replayed']
    assert value['outcome']['completion']['receipts']==outcome['completion']['receipts']
    assert not value['outcome']['completion']['current_target_verified']
    assert inventory(root)==before


@pytest.mark.parametrize('target',['supplier.csv','import-request.json','import-plan.json'])
def test_apply_rejects_changed_original_source_metadata_and_saved_report(tmp_path,target):
    root=tmp_path/'project';request,_,_=import_apply_request(root)
    path=root/target; path.write_bytes(path.read_bytes()+b'\n')
    before=inventory(root)
    with no_write_attempts(): result=call(request,root,authorize=lambda check: pytest.fail('changed input must not authorize'))
    assert result.exit_code==6,result.as_dict()
    assert inventory(root)==before


def test_input_replacement_during_real_authorization_cannot_commit(tmp_path):
    root=tmp_path/'project';request,_,template=import_apply_request(root)
    original=(root/'supplier.csv').read_bytes()
    def replace(check):
        put(root,'supplier.csv',original+b'changed,after-observation\r\n')
        return True
    result=call(request,root,authorize=replace)
    assert result.exit_code==6,result.as_dict()
    assert not (root/artifact_path('goal',template['id'],'SR')).exists()
    assert not list((root/'.specroad/receipts').rglob('committed.json'))


def test_import_dry_run_never_claims_completion_and_honors_fail_on_change(tmp_path):
    root=tmp_path/'project';request,_,_=import_apply_request(root,dry_run=True)
    request['options']['--fail-on-change']=True;before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==1,result.as_dict()
    assert not result.as_dict()['result']['import_completed']
    assert inventory(root)==before


@pytest.mark.parametrize('fault',['unknown_metadata','wrong_mapping','missing_template','unmapped_column','duplicate_id'])
def test_invalid_or_lossy_sources_never_produce_a_valid_import_plan(tmp_path,fault):
    root=tmp_path/'project';request,metadata,_=csv_inputs(root)
    if fault=='unknown_metadata': metadata['trusted']=True
    elif fault=='wrong_mapping': metadata['mapping']['sha256']='0'*64
    elif fault=='missing_template': metadata['new_artifacts']={}
    elif fault=='unmapped_column':put(root,'supplier.csv',b'ID,Text,Other\r\nsupplier-new,value,lost\r\n')
    else:put(root,'supplier.csv',b'ID,Text\r\nsupplier-new,a\r\nsupplier-new,b\r\n')
    put(root,'import-request.json',jcs(metadata));before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==3,result.as_dict()
    assert inventory(root)==before


def exchange_input(root,kind):
    request,metadata,template=csv_inputs(root)
    (root/'mappings/csv.json').unlink();(root/'mappings/supplier.json').unlink()
    external_type='goal' if kind=='ndjson' else 'type'
    field='statement' if kind=='ndjson' else 'field'
    resource=ExchangeMapping(jcs(mapping_value(source_format='reqif' if kind=='reqifz' else kind,
        types=[dict(external_type=external_type,artifact_type='goal')],
        fields=[dict(external_type=external_type,external_field=field,target_field='statement',value_map=None)],
        relations=[],hierarchies=[])))
    put(root,'mappings/source.json',resource.source_bytes)
    metadata.update(mapping=dict(key=resource.key,sha256=resource.sha256),csv_profile=None)
    if kind=='ndjson':
        from specroad.exchange.ndjson import encode_ndjson
        from support.domain import domain_value
        source=domain_value('goal',statement='Actual native NDJSON statement.',extensions={'example.supplier':{'keep':[1,None]}})
        raw=encode_ndjson([dict(format_version='1.0.0',object_kind='artifact',object=source)])
        metadata['new_artifacts']={source['id']:template}
    else:
        from support.reqif_objects import one,LIMITS
        raw=one(literal='Actual XML statement.')
        metadata.update(new_artifacts={'object':template}, xml_limits=asdict(LIMITS),
            preservation_owner=template['id'],registry=dict(path='mappings/identities.json',
            expected_byte_sha256=None,record=registry_value(resource,entries=[])))
        if kind=='reqifz':
            raw=foreign_zip([('source.reqif',raw)])
            metadata['reqifz_documents']=['source.reqif'];metadata['max_archive_bytes']=1024*1024
    put(root,'supplier.input',raw);put(root,'import-request.json',jcs(metadata))
    request['arguments']=dict(import_format=kind,input=str(root/'supplier.input'))
    return request,metadata,template,raw


@pytest.mark.parametrize('kind',['ndjson','reqif','reqifz'])
def test_real_codec_target_keeps_original_data_and_can_publish(tmp_path,kind):
    root=tmp_path/'project';request,metadata,template,raw=exchange_input(root,kind)
    before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    saved=jcs(result.as_dict()['result']['plan'])
    plan=json.loads(saved)
    assert plan['plan_valid'] and plan['raw_request_sha256']==sha256(jcs(metadata)).hexdigest()
    assert inventory(root)==before
    put(root,'import-plan.json',saved)
    request['command_id']='import.apply';request['options'].update({'--plan':str(root/'import-plan.json'),
        '--expected-plan-sha256':sha256(saved).hexdigest(),'--actor-type':metadata['actor']['actor_type'],
        '--actor-id':metadata['actor']['actor_id'],'--request-id':metadata['request_id']})
    applied=call(request,root,authorize=lambda check: True)
    assert applied.exit_code==0,applied.as_dict()
    actual=json.loads((root/artifact_path('goal',template['id'],'SR')).read_bytes())
    assert actual['statement']==('Actual native NDJSON statement.' if kind=='ndjson' else 'Actual XML statement.')
    if kind=='ndjson':
        kept=actual['extensions']['specroad.ndjson.original']
        assert kept['source_sha256']==sha256(raw).hexdigest()
        assert kept['object']['extensions']=={'example.supplier':{'keep':[1,None]}}
    else:
        assert 'specroad.reqif' in actual['extensions']
        registry=json.loads((root/'mappings/identities.json').read_bytes())
        assert {e['external_id'] for e in registry['entries']}=={'dt','type'}
    assert applied.as_dict()['result']['outcome']['completion']['current_target_verified']


def test_explicit_force_retains_wrong_report_hash_as_override(tmp_path):
    root=tmp_path/'project';request,_,template=import_apply_request(root)
    request['options'].update({'--expected-plan-sha256':'0'*64,'--force':True,'--force-reason':'Owned negative binding case'})
    result=call(request,root,authorize=lambda check: True)
    assert result.exit_code==0,result.as_dict()
    assert result.force['used'] and result.force['overrides']
    assert json.loads((root/artifact_path('goal',template['id'],'SR')).read_bytes())['statement']=='Actual CSV statement.'


def test_raw_import_redirect_creates_only_a_reviewable_draft_and_replays(tmp_path):
    root=tmp_path/'project';request,_,template=import_apply_request(root)
    fields=dict(title='Explicit supplier update',rationale='Inspect before importing',changes=[dict(
        rationale='Imported source fields',requirement_or_issue_ids=[],sources=[],assumptions=[],confidence=None)])
    put(root,'proposal-input.json',jcs(fields))
    request['options'].update({'--as-proposal':True,'--proposal-input':str(root/'proposal-input.json')})
    result=call(request,root,authorize=lambda check:True)
    assert result.exit_code==0,result.as_dict()
    value=result.as_dict()['result'];outcome=value['outcome']
    assert not value['import_completed']
    assert outcome['proposal']['proposal_status']=='draft' and not outcome['approval_granted']
    assert not (root/artifact_path('goal',template['id'],'SR')).exists()
    assert (root/artifact_path('proposal',outcome['proposal']['id'],'SR')).is_file()
    before=inventory(root)
    with no_write_attempts():repeated=call(request,root,authorize=lambda check:pytest.fail('receipt replay'))
    assert repeated.exit_code==0,repeated.as_dict()
    assert repeated.as_dict()['result']['outcome']['proposal']==outcome['proposal']
    assert inventory(root)==before


@pytest.mark.parametrize('kind',['ndjson','csv','reqif'])
def test_inapplicable_metadata_never_disappears_silently(tmp_path,kind):
    root=tmp_path/'project'
    if kind=='csv': request,metadata,_=csv_inputs(root)
    else: request,metadata,_,_=exchange_input(root,kind)
    metadata['expected_plan_sources']={}
    put(root,'import-request.json',jcs(metadata));before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==3,result.as_dict()
    assert inventory(root)==before


def test_ndjson_native_plan_keeps_exact_operations_and_preconditions(tmp_path):
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.changes.target import prepare_change_target
    from specroad.changes.target_model import _default_scope
    from specroad.changes import TargetPolicy
    from specroad.exchange.ndjson import encode_ndjson
    from support.folds import edit
    root=tmp_path/'project';request,metadata,_,_=exchange_input(root,'ndjson')
    model=AuthoringSources(root).model
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    original=prepare_change_target(model,[edit(goal,'An explicit saved-plan change.')],
        change_plan_id='original-native',request_id=metadata['request_id'],
        actor=metadata['actor'],planned_at=metadata['planned_at'],
        scope_descriptor=_default_scope(),metadata_policy_version='change-metadata-v1',
        policy=TargetPolicy('fixture.native-plan','1',())).plan
    raw=encode_ndjson([dict(format_version='1.0.0',object_kind='change_plan',object=original.data)])
    metadata['new_artifacts']={}
    put(root,'supplier.input',raw);put(root,'import-request.json',jcs(metadata));before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==0,result.as_dict()
    saved=result.as_dict()['result']['plan']
    assert saved['plan_valid']
    assert saved['change_plan']['operations']==original.data['operations']
    assert saved['change_plan']['preconditions']==original.data['preconditions']
    assert saved['target_model_root_sha256']==original.data['expected_result']['model_root_sha256']
    assert inventory(root)==before


@pytest.mark.parametrize('extra_member',[False,True])
def test_reqifz_publishes_actual_referenced_attachment_or_reports_unused_member(tmp_path,extra_member):
    from support.reqif_structure import xdocument,attachment
    root=tmp_path/'project';request,metadata,template,_=exchange_input(root,'reqifz')
    item=attachment()
    xml=xdocument('<p>Attached source <object data="pictures/a.png" type="image/png">image</object></p>')
    members={'source.reqif':xml,'pictures/a.png':item.content}
    if extra_member:members['unmapped.bin']=b'preserve this original too'
    raw=foreign_zip(sorted(members.items(),key=lambda row:row[0].encode('utf-8')))
    metadata['attachments']=[dict(reference=item.reference,source_path='pictures/a.png',
        descriptor=item.descriptor.data,owner_id=template['id'])]
    put(root,'supplier.input',raw);put(root,'import-request.json',jcs(metadata));before=inventory(root)
    with no_write_attempts(): result=call(request,root)
    assert result.exit_code==(3 if extra_member else 0),result.as_dict()
    assert inventory(root)==before
    report=result.as_dict()['result']['plan']
    if extra_member:
        assert any(row['reason']=='untransported_container_member' and not row['accepted'] for row in report['losses'])
        assert not report['plan_valid']
        return
    saved=jcs(report);put(root,'import-plan.json',saved)
    request['command_id']='import.apply';request['options'].update({'--plan':str(root/'import-plan.json'),
        '--expected-plan-sha256':sha256(saved).hexdigest(),'--actor-type':metadata['actor']['actor_type'],
        '--actor-id':metadata['actor']['actor_id'],'--request-id':metadata['request_id']})
    result=call(request,root,authorize=lambda check:True)
    assert result.exit_code==0,result.as_dict()
    assert (root/item.descriptor.path).read_bytes()==item.content
    actual=json.loads((root/artifact_path('goal',template['id'],'SR')).read_bytes())
    assert actual['attachments']==[item.descriptor.data]
    assert item.descriptor.path in actual['statement']
    assert result.as_dict()['result']['import_completed']
