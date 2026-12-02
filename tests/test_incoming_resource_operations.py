"""Native attachment/registry targets retain exact inputs and guarded publication."""
from base64 import b64encode
from hashlib import sha256
import json
import pytest
from specroad.changes import PublicationAuthority, TargetPolicy, prepare_change_target
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from specroad.model.errors import ModelError
from specroad.authoring.project_sources import AuthoringSources
from specroad.authoring.native_qualification import publication_gates
from specroad.authoring.execution import _apply_saved_plan
from specroad.changes._target_materialization import materialize_target
from support.acceptance_cli import project
from support.targets import ACTOR, TIME, SCOPE
from support.read_only import inventory,no_write_attempts
from support.domain import domain_value
from support.model import put
from support.exchange_mappings import mapping_value,registry_value,entry_value
from specroad.mappings import ExchangeMapping

POLICY=TargetPolicy('import.apply','raw-import-test-v1',())


def operations(model):
    goal=next(a for a in model.artifacts if a['artifact_type']=='goal')
    raw=b'Owned attachment.\n'
    descriptor=dict(path='attachments/owned.txt',media_type='text/plain',size=len(raw),sha256=sha256(raw).hexdigest())
    return [dict(op='attachment_add',target=goal['id'],attachment=descriptor,
        content_base64=b64encode(raw).decode('ascii'))],raw,goal


def prepare(model,ops,gates=()):
    return prepare_change_target(model,ops,change_plan_id='incoming-test',request_id='incoming-once',
        actor=ACTOR,planned_at=TIME,scope_descriptor=SCOPE,metadata_policy_version='change-metadata-v1',
        policy=POLICY,gates=gates)


def test_incoming_attachment_is_a_native_guarded_effect_and_an_exact_model_declaration(tmp_path):
    root=tmp_path/'project';model=project(root);ops,raw,goal=operations(model)
    sources=AuthoringSources(root);preview=prepare(sources.model,ops)
    target=materialize_target(sources.model,preview.publication_documents)
    assert target.attachment_descriptors[0].data==ops[0]['attachment']
    gates=publication_gates(sources,target,transaction_id='incoming-transaction',request_id='incoming-once')
    ready=prepare(sources.model,ops,gates);ready.require_valid()
    result=_apply_saved_plan(ready.plan,sources.model,command_id='import.apply',
        transaction_id='incoming-transaction',authority=PublicationAuthority('owned-incoming-host','1',lambda check:True),
        gates=gates,bound_policy=POLICY)
    assert result['completion']['current_target_verified']
    assert (root/'attachments/owned.txt').read_bytes()==raw
    stored=json.loads((root/artifact_path('goal',goal['id'],'SR')).read_bytes())
    assert stored['attachments']==[ops[0]['attachment']]
    assert stored['revision']==goal['revision']+1
    assert stored['statement']==goal['statement']
    # The receipt is actually on disk and binds the plan including payload bytes.
    ref=result['completion']['receipts']['transaction'];receipt=json.loads((root/ref['path']).read_bytes())
    assert receipt['write']['operations']==ready.plan.data['operations']


@pytest.mark.parametrize('fault',['content','size','hash','path','existing','immutable'])
def test_incoming_attachment_refuses_unbound_or_protected_targets(tmp_path,fault):
    root=tmp_path/'project';model=project(root);ops,raw,goal=operations(model)
    op=ops[0]
    if fault=='content':op['content_base64']=b64encode(raw+b'wrong').decode()
    elif fault=='size':op['attachment']['size']+=1
    elif fault=='hash':op['attachment']['sha256']='0'*64
    elif fault=='path':op['attachment']['path']='.specroad/owned.txt'
    elif fault=='existing':
        put(root,'attachments/owned.txt',b'Other existing bytes')
        old=b'Other existing bytes'
        old_descriptor={**op['attachment'],'size':len(old),'sha256':sha256(old).hexdigest()}
        put(root,artifact_path('goal',goal['id'],'SR'),jcs({**goal,'attachments':[old_descriptor]}))
        model=AuthoringSources(root).model
    else:
        from support.records import record_value
        evidence=record_value('evidence');model=project(tmp_path/'protected',artifacts=[evidence])
        root=tmp_path/'protected';op['target']=evidence['id']
    before=inventory(root)
    with no_write_attempts(),pytest.raises(ModelError):prepare(model,ops)
    assert inventory(root)==before


def test_registry_resource_cannot_rebind_or_remove_existing_external_identity(tmp_path):
    root=tmp_path/'project';project(root)
    mapping=ExchangeMapping(jcs(mapping_value(types=[],fields=[],relations=[],hierarchies=[])))
    original=registry_value(mapping,entries=[entry_value()])
    put(root,'mappings/source.json',mapping.source_bytes);put(root,'mappings/identities.json',jcs(original))
    source=AuthoringSources(root)
    op=dict(op='external_registry_update',path='mappings/identities.json',
        expected_byte_sha256=sha256(jcs(original)).hexdigest(),record={**original,'entries':[]})
    before=inventory(root)
    with no_write_attempts(),pytest.raises(ModelError,match='external_registry_identity_removed'):
        prepare(source.model,[op])
    assert inventory(root)==before


def test_attachment_remove_keeps_original_payload_bytes(tmp_path):
    root=tmp_path/'project';raw=b'Original payload';descriptor=dict(path='attachments/original.txt',
        media_type='text/plain',size=len(raw),sha256=sha256(raw).hexdigest())
    goal=domain_value('goal')
    project(root,artifacts=[goal]);put(root,descriptor['path'],raw)
    put(root,artifact_path('goal',goal['id'],'SR'),jcs({**goal,'attachments':[descriptor]}))
    model=AuthoringSources(root).model
    op=dict(op='attachment_remove',target=goal['id'],path=descriptor['path'],expected_sha256=descriptor['sha256'],
        reason='Remove the declaration while retaining the original payload.')
    prepared=prepare(model,[op]);target=materialize_target(model,prepared.publication_documents)
    assert descriptor['path'] not in target.source_files
    assert (root/descriptor['path']).read_bytes()==raw
    assert next(a for a in target.artifacts if a['id']==goal['id'])['attachments']==[]
