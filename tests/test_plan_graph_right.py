"""21.f.R: original carriers, stable moves, ambiguity and real review history."""
import json
import pytest
from specroad.storage.project import ProjectSource
from specroad.storage.relation_index import build_project_relation_index, read_project_relation_views
from specroad.model.errors import ModelError
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.authoring.project_sources import AuthoringSources
from specroad.authoring.review_status import relation_review_status
from specroad.authoring.reviews import record_relation_review
from specroad.authoring.native_generic import author_generic
from specroad.changes.target_values import TargetError
from specroad.model.identities import IdentityInventory
from specroad.graph.hierarchies import ordered_children
from support.native_plan_authoring import call, ACTOR, ALLOW
from support.plan_graph import project, aid, edge, carrier, put_value
from support.plan_sources import token
from support.read_only import inventory, no_write_attempts


def test_target_snapshot_rebuilds_plan_records_from_bytes_after_projection_tampering(tmp_path):
    from dataclasses import replace
    project(tmp_path)
    model = AuthoringSources(tmp_path).model
    expected, files = model.artifacts, dict(model.source_files)
    before = inventory(tmp_path)
    # Caller-owned derived sections are not evidence for the next snapshot.
    object.__setattr__(model, 'plan_sources', tuple(
        replace(source, sections=()) for source in model.plan_sources))
    with no_write_attempts():
        restored = model.snapshot()
    assert restored.artifacts == expected and restored.source_files == files
    assert all(source.sections for source in restored.plan_sources)
    assert inventory(tmp_path) == before


def test_native_move_keeps_parent_edge_id_and_changes_inverse_owner(tmp_path):
    path,tasks,req=project(tmp_path);other=carrier(tmp_path,11,[])
    old=build_project_relation_index(ProjectSource(tmp_path));before={p:p.read_bytes() for p in tmp_path.rglob('*.json')}
    result=call(tmp_path,'plan.entry.move',target=aid('PENTRY',2),target_plan_id=aid('IPLAN',11),
        parent_id=aid('IPLAN',11),position=0,request_id='graph-move')
    assert result['write_state']=='committed'
    current=build_project_relation_index(ProjectSource(tmp_path))
    prior=next(e for e in old.adjacency.references.relations if e.relation.identity.id=='REL-'+token(1002))
    new=next(e for e in current.adjacency.references.relations if e.relation.identity.id=='REL-'+token(1002))
    assert prior.source.id==aid('IPLAN',10) and new.source.id==aid('IPLAN',11)
    assert prior.target==new.target and prior.relation.identity==new.relation.identity
    assert [e.target.id for e in ordered_children(current.adjacency.references,aid('IPLAN',10))]==[aid('PENTRY',1)]
    assert [e.target.id for e in ordered_children(current.adjacency.references,aid('IPLAN',11))]==[aid('PENTRY',2)]
    assert all(p.read_bytes()==raw for p,raw in before.items())


@pytest.mark.parametrize('case',['duplicate_id','missing_target','duplicate_key','stored_derived','wrong_task_direction','qualified_owner'])
def test_ambiguous_or_invalid_graph_never_returns_partial_success(tmp_path,case):
    path,tasks,req=project(tmp_path)
    if case=='duplicate_id': carrier(tmp_path,11,[{'n':1}])
    elif case=='missing_target':
        from specroad.model.paths import artifact_path
        (tmp_path/artifact_path('task',tasks[0]['id'],'SR')).unlink()
    elif case=='wrong_task_direction':
        tasks[0]['relations']=[edge(105,'works_on',aid('PENTRY',1))];put_value(tmp_path,tasks[0])
    else:
        source=ProjectSource(tmp_path).read_plan(path)
        if case=='duplicate_key': fields={'relations':[edge(100,'works_on',tasks[0]['id']),edge(105,'works_on',tasks[0]['id'])]}
        elif case=='stored_derived': fields={'relations':[edge(105,'plans',req['id'])]}
        else: fields={'prerequisites':[{'relation_id':'REL-'+token(105),'plan_id':aid('IPLAN',11),'entry_id':aid('PENTRY',2)}]}
        changed=source.replace_fields({aid('PENTRY',1):fields},expected_file_sha256=source.file_sha256)
        (tmp_path/path).write_bytes(changed.source_bytes)
    before=inventory(tmp_path)
    with no_write_attempts(),pytest.raises(ModelError): build_project_relation_index(ProjectSource(tmp_path))
    assert inventory(tmp_path)==before


def test_index_hint_reloads_changed_markdown_and_configured_copy_keeps_all_edges(tmp_path):
    path,tasks,req=project(tmp_path);source=ProjectSource(tmp_path);old=build_project_relation_index(source)
    raw=(tmp_path/path).read_bytes();(tmp_path/path).write_bytes(raw.replace(b'] Work',b'] Renamed',1))
    before=inventory(tmp_path)
    with no_write_attempts():
        current=read_project_relation_views(source,aid('PENTRY',1),index=old)
        assert current.artifact.data['title']=='Renamed'
        assert current.binding!=old.binding
        from specroad.query._configuration_inputs import configured_sources
        from specroad.graph.references import RelationReferences
        fresh=build_project_relation_index(source)
        copied=configured_sources(fresh._snapshot.records,aid('CFG',99))
        assert RelationReferences(copied).relations==fresh.adjacency.references.relations
    assert inventory(tmp_path)==before


def test_recorded_contains_review_uses_native_publication_and_turns_suspect_after_edit(tmp_path):
    path,tasks,req=project(tmp_path);sources=AuthoringSources(tmp_path);model=sources.model
    before={p:p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    # The narrow API must reject missing document/configuration gates.
    unchanged=inventory(tmp_path)
    with pytest.raises(TargetError) as rejected:
        record_relation_review(model,aid('IPLAN',10),'REL-'+token(1001),decision='confirmed',
            reason='Synthetic reviewer inspected both stored endpoints.',expected_revision=1,
            inventory=IdentityInventory('SR',[a['id'] for a in model.artifacts],(),()),actor=ACTOR,
            planned_at='2026-11-26T12:00:00Z',change_plan_id='CP-plan-review',transaction_id='txn-plan-review',
            request_id='plan-review',authority=ALLOW)
    assert rejected.value.reason=='complete_target_validation_required'
    assert inventory(tmp_path)==unchanged
    # Publish through the public adapter and its real whole-project gates.
    published=author_generic(tmp_path,{'command_id':'relation.review',
        'source':aid('IPLAN',10),'relation_id':'REL-'+token(1001),
        'decision':'confirmed','reason':'Synthetic reviewer inspected both stored endpoints.',
        'expected_revision':1},actor=ACTOR,request_id='plan-review',authority=ALLOW)
    assert published['write_state']=='committed' and published['exit_code']==0
    assert not published['approval_granted']
    created,=published['created_artifacts']
    result={**published,'review_id':created['artifact_id'],'path':created['path']}
    assert result['completion']['commit_completed'] and all(p.read_bytes()==raw for p,raw in before.items())
    current=relation_review_status(AuthoringSources(tmp_path).model,aid('IPLAN',10),'REL-'+token(1001))
    assert current['status']=='current' and current['selected_review_id']==result['review_id']
    review=(tmp_path/result['path']).read_bytes()

    # A review owns only its new immutable record, never either plan endpoint.
    # Check the same native fold used by saved plans without granting writes.
    from specroad.changes.values import ChangeOperation
    from specroad.changes.reviews import prepare_review_candidates
    record=json.loads(review)
    assert published['audit']['operations'][0]['record']==record
    operation={'op':'relation_review_record','source':aid('IPLAN',10),
        'target':aid('PENTRY',1),'record':record,'approval_withdrawals':[],
        'expected_revision':1}
    metadata={'metadata_policy_version':'change-metadata-v1','actor':ACTOR,
        'planned_at':record['created_at'],'source_files':model.source_files,
        **model.reservations}
    readonly=inventory(tmp_path)
    with no_write_attempts():
        checked=ChangeOperation(operation)
        assert checked.result_ids==(record['id'],) and not checked.executable
        folded=prepare_review_candidates(model.artifacts,[checked.data],**metadata)
        values={v['id']:v for v in folded.artifacts}
        originals={v['id']:v for v in model.artifacts}
        assert values=={**originals,record['id']:record} and folded.decisions==[]
        invalid_operations=[
            ({k:v for k,v in operation.items() if k!='expected_revision'},'review_source_guard_required'),
            ({**operation,'expected_revision':2},'expected_revision_mismatch'),
            ({**operation,'expected_sha256':'0'*64},'expected_hash_mismatch'),
            ({**operation,'target':aid('PENTRY',2)},'review_target_binding_mismatch'),
            ({**operation,'record':{**record,'target_context_sha256':'0'*64}},'review_record_binding_mismatch'),
        ]
        for invalid,reason in invalid_operations:
            with pytest.raises(ModelError) as rejected:
                prepare_review_candidates(model.artifacts,[invalid],**metadata)
            assert rejected.value.reason==reason
        with pytest.raises(ModelError):
            ChangeOperation({**operation,'record':{**record,
                'reviewer':{'actor_type':'automation','actor_id':'synthetic-author'}}})
        with pytest.raises(ModelError) as rejected:
            ChangeOperation({**operation,'approval_withdrawals':[{
                'target':aid('PENTRY',1),'reason':'Cannot withdraw plan approval.','expected_revision':1}]})
        assert rejected.value.reason=='invalid_approval_withdrawal_target'
        # The specialized review exception must not reopen generic plan writes.
        for identity in (aid('IPLAN',10),aid('PENTRY',1)):
            mutations=[
                {'op':'create','artifact':originals[identity],'result_id':identity},
                {'op':'update','target':identity,'patch':[{'op':'replace','path':'/title','value':'Blocked'}],'expected_revision':1},
                {'op':'relation_add','source':identity,'relation':edge(120,'contains',aid('PENTRY',2))},
                {'op':'relation_remove','source':identity,'relation_id':'REL-'+token(1001),'expected_sha256':'0'*64,'reason':'Blocked'},
                {'op':'transition','target':identity,'from':'draft','to':'proposed','metadata':{}},
                {'op':'retire','target':identity,'reason':'Blocked','expected_revision':1},
                {'op':'attachment_add','target':identity,'attachment':{'path':'attachments/note.txt','media_type':'text/plain','size':0,'sha256':'0'*64}},
                {'op':'attachment_remove','target':identity,'path':'attachments/note.txt','expected_sha256':'0'*64,'reason':'Blocked'},
            ]
            for mutation in mutations:
                with pytest.raises(ModelError) as rejected: ChangeOperation(mutation)
                assert rejected.value.reason=='plan_native_command_required'
    assert inventory(tmp_path)==readonly
    call(tmp_path,'plan.entry.update',target=aid('PENTRY',1),fields={'title':'Reassess this change'},request_id='after-review')
    status=relation_review_status(AuthoringSources(tmp_path).model,aid('IPLAN',10),'REL-'+token(1001))
    assert status['status']=='suspect' and (tmp_path/result['path']).read_bytes()==review

    # The stored 0.2 review format can bind current plan endpoints; reading
    # still preserves the immutable original and grants no publication power.
    from specroad.storage.record_artifact import RecordArtifact
    from specroad.model.record_schemas import record_schema
    from specroad.model.schema_catalog import SchemaCatalog
    from specroad.model._schema import validate_builtin
    value=json.loads(review)
    assert value['schema_version']=='0.2.0'
    assert RecordArtifact(review).source_bytes==review
    schema_id=record_schema('relation_review')['$id']
    catalog=SchemaCatalog()
    catalog.validate(schema_id,value)
    historical=record_schema('relation_review',plan_references=False)
    legacy={**value,'source_id':'SR-REQ-0001','target_id':'SR-TASK-0001'}
    validate_builtin(legacy,historical)
    catalog.validate(schema_id,legacy)
    for endpoint in ('source_id','target_id'):
        for target in (aid('IPLAN',10),aid('PENTRY',1)):
            current={**legacy,endpoint:target}
            catalog.validate(schema_id,current)
            assert RecordArtifact(jcs(current)).data==current
            with pytest.raises(ModelError): validate_builtin(current,historical)
        for target in ('SR-IPLAN-0001','SR-PENTRY-0001',aid('UNKNOWN',1),
                'SR-IPLAN-8'+'0'*25,aid('PENTRY',1)+'\n'):
            invalid={**legacy,endpoint:target}
            with pytest.raises(ModelError): catalog.validate(schema_id,invalid)
            with pytest.raises(ModelError): RecordArtifact(jcs(invalid))
    assert (tmp_path/result['path']).read_bytes()==review


def test_requirements_tasks_code_tests_evidence_have_exact_forward_and_inverse_paths(tmp_path):
    path,tasks,req=project(tmp_path)
    from support.records import record_value
    code=record_value('code_ref',id=aid('CODE',30))
    test=record_value('test',id=aid('TEST',31),relations=[edge(112,'produces',aid('EVD',32))])
    evidence=record_value('evidence',id=aid('EVD',32))
    req['relations']=[edge(110,'implemented_by',code['id']),edge(111,'verified_by',test['id'])]
    for v in [req,code,test,evidence]:put_value(tmp_path,v)
    from specroad.query.trace import trace_artifact
    before=inventory(tmp_path)
    with no_write_attempts():
        outward=trace_artifact(tmp_path,aid('IPLAN',10),direction='out',depth=5)
        inward=trace_artifact(tmp_path,evidence['id'],direction='in',depth=5)
        assert outward.exit_code==inward.exit_code==0
        assert {r['id'] for r in outward.result['nodes']} >= {v['id'] for v in [req,*tasks,code,test,evidence]}
        assert {r['id'] for r in inward.result['nodes']} == {
            evidence['id'],test['id'],req['id'],aid('PENTRY',1),aid('IPLAN',10)}
    assert inventory(tmp_path)==before
