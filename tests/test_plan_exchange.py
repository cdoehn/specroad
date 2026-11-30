"""Native transfer and import behavior; independently authored Markdown bytes."""
import json
from hashlib import sha256
import pytest
from specroad.exchange.plan_codec import encode_plan_exchange, decode_plan_exchange
from specroad.exchange.plan_carrier import carrier_record
from specroad.exchange.plan_import import prepare_plan_import, assess_plan_import, apply_plan_import
from specroad.exchange.exporting import prepare_export, ExportError
from specroad.graph.scope_descriptors import ScopeDescriptor
from specroad.changes.plan_source_operation import sources
from specroad.model.paths import artifact_path
from support.plan_exchange import source, supplied, inputs, qualified_inputs, limits, PLAN, ENTRY, SCOPE, ACTOR, TIME


@pytest.mark.parametrize('format', ['csv', 'ndjson', 'reqif'])
def test_plan_profiles_preserve_exact_sources_spans_and_projections(format):
    original = source()
    raw = encode_plan_exchange([original], output_format=format, reqif_limits=limits() if format=='reqif' else None)
    result = decode_plan_exchange(raw, input_format=format, reqif_limits=limits() if format=='reqif' else None)
    assert len(result)==1 and result[0].source_bytes==original.source_bytes
    assert [p.data for p in result[0].projections]==[p.data for p in original.projections]
    record=carrier_record(result[0])
    assert record['source_sha256']==sha256(original.source_bytes).hexdigest()
    assert record['spans'][1]['checkbox']==[original.sections[1].checkbox.start,original.sections[1].checkbox.end]
    assert 'print("not executed")' in record['source_utf8']


@pytest.mark.parametrize('format', ['csv','ndjson','reqif'])
def test_export_profiles_bind_selected_originals_and_report_other_resources(format):
    original=source(); model=supplied([original],format=format); args=inputs([original],format=format)
    options={k:args[k] for k in ('mapping_key','reqif_limits')}
    result=prepare_export(model,ScopeDescriptor(SCOPE),output_format=format,
        expected_mapping_sha256=args['mapping_sha256'],**options)
    assert result.manifest['included_ids']==sorted([PLAN,ENTRY])
    assert result.manifest['output_sha256']==sha256(result.output_bytes).hexdigest()
    assert not any(l['resource_id']==original.path for l in result.manifest['losses'])
    assert result.manifest['losses']  # profiles/configuration are not transported as plans
    assert decode_plan_exchange(result.output_bytes,input_format=format,
        reqif_limits=options['reqif_limits'])[0].source_bytes==original.source_bytes
    with pytest.raises(ExportError) as failure:
        prepare_export(model,ScopeDescriptor(SCOPE),output_format=format,fail_on_loss=True,
            expected_mapping_sha256=args['mapping_sha256'],**options)
    assert failure.value.reason=='export_information_loss'


@pytest.mark.parametrize('format', ['csv','ndjson','reqif'])
def test_import_creates_markdown_with_local_metadata_and_no_shadow_json(format):
    original=source(); model=supplied(format=format,qualified=True); args=qualified_inputs(model,[original],format=format)
    report=prepare_plan_import(model,**args)
    assert report.plan_valid and not report.write_authorized, report.data
    assert report.data['created_ids']==sorted([PLAN,ENTRY])
    assert report.data['input_parsed'] and not report.data['import_completed']
    op=report.plan.data['operations'][0]
    target=sources(op,'after')[0]
    assert target.path==original.path and b'<!-- keep -->' in target.source_bytes
    assert b'print("not executed")' in target.source_bytes
    assert all(p.data['created_by']==ACTOR and p.data['created_at']==TIME and p.data['revision']==1
               for p in target.projections)
    assert report.plan.data['preconditions']==[{'kind':'absent','path':original.path}]
    assert assess_plan_import(report.canonical_bytes,model,**args).sha256==report.sha256
    assert model.plan_sources==() and not any(p.startswith('spec/plan-entries/') for p in model.source_files)


def test_import_update_keeps_creation_changes_revision_once_and_preserves_other_carriers():
    old=source(); new=source(entry_title='Revised title'); model=supplied([old],qualified=True)
    report=prepare_plan_import(model,**qualified_inputs(model,[new],expected={old.path:old.file_sha256}))
    assert report.plan_valid, report.data
    target=sources(report.plan.data['operations'][0],'after')[0]
    values={p.data['id']:p.data for p in target.projections}
    assert values[PLAN]==old.projections[0].data
    assert values[ENTRY]['title']=='Revised title' and values[ENTRY]['revision']==2
    assert values[ENTRY]['created_at']==old.projections[1].data['created_at']
    assert values[ENTRY]['updated_by']==ACTOR
    assert report.plan.data['preconditions']==[{'kind':'file','path':old.path,'expected_byte_sha256':old.file_sha256}]
    assert model.plan_sources[0].source_bytes==old.source_bytes


def test_real_import_uses_native_writer_receipt_and_preserves_unrelated_files(tmp_path):
    from support.native_plan_authoring import setup, files, ALLOW
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.changes.receipt_values import transaction_receipt_path
    from specroad.changes.write_guard_values import validate_transaction
    root=setup(tmp_path/'project',with_plan=False)
    before=files(root); native=AuthoringSources(root); model=native.model
    result=apply_plan_import(model,transaction_id='plan-import-native',authority=ALLOW,**qualified_inputs(model,[source()],
        native_sources=native,transaction_id='plan-import-native'))
    assert result['execution']['write_state']=='committed'
    assert result['input_parsed'] and result['submitted_import_plan']['input_parsed']
    assert all(files(root)[p]==raw for p,raw in before.items())
    path=artifact_path('implementation_plan',PLAN,'SR')
    assert (root/path).read_bytes().startswith(b'# [PLAN]')
    assert not any(p.startswith('spec/plan-entries/') for p in files(root))
    receipt=validate_transaction((root/transaction_receipt_path('plan-import-native')).read_bytes())
    assert receipt['operations'][0]['op']=='plan_edit'
    assert receipt['files'][0]['path']==path
    assert not result['execution']['approval_granted']


def test_projection_ndjson_exposes_byte_loss_and_keeps_native_plan_types():
    from support.exchange_mappings import mapping_value
    from specroad.mappings import ExchangeMapping
    from specroad.model.canonical import canonical_json_bytes as jcs
    from specroad.validation import ModelDocument
    from specroad.changes.plan_candidates import rebuild
    original=source(); model=supplied([original])
    rule=ExchangeMapping(jcs(mapping_value(source_format='ndjson')))
    model=rebuild(model,model.plan_sources,resource_files=(*model.resource_files,ModelDocument('mappings/projected.json',rule.source_bytes)))
    result=prepare_export(model,ScopeDescriptor(SCOPE),output_format='ndjson',mapping_key=rule.key,expected_mapping_sha256=rule.sha256)
    rows=[json.loads(line) for line in result.output_bytes.splitlines()]
    assert {r['object']['id'] for r in rows}=={PLAN,ENTRY}
    assert all(r['format_version']=='1.1.0' for r in rows)
    loss=next(l for l in result.manifest['losses'] if l['resource_id']==original.path)
    assert loss['reason']=='plan_markdown_bytes_not_represented'
    assert loss['format_details']['source_sha256']==original.file_sha256
    assert result.manifest['format_version']=='1.1.0'
