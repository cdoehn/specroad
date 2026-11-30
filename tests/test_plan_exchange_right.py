"""Conflicts and unrepresented bytes cannot become a successful Plan import."""
import json
from hashlib import sha256
import pytest
from specroad.model.errors import ModelError
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.storage.plan_markdown import parse_plan
from specroad.exchange.plan_carrier import carrier_record, source_from_record
from specroad.exchange.plan_codec import encode_plan_exchange, decode_plan_exchange
from specroad.exchange.plan_import import prepare_plan_import, assess_plan_import, apply_plan_import
from support.plan_exchange import source, supplied, inputs, qualified_inputs, limits, PLAN, ENTRY


@pytest.mark.parametrize('field',['source_sha256','path','source_utf8','projections','spans','unknown','force'])
def test_original_record_binding_cannot_be_replaced_by_declarations(field):
    record=carrier_record(source())
    if field=='source_sha256':record[field]='0'*64
    elif field=='path':record[field]='../outside.md'
    elif field=='source_utf8':record[field]=record[field]+'\n'
    elif field=='projections':record[field][1]['implemented']=True
    elif field=='spans':record[field][1]['body'][1]-=1
    else:record[field]=True
    with pytest.raises(ModelError):source_from_record(record)


@pytest.mark.parametrize('format',['csv','ndjson','reqif'])
def test_crlf_unicode_comments_and_noop_originals_survive(format):
    s=source(entry_title='Größe & <Tür>')
    # X.2/X.3 require LF in native carriers; CRLF is CSV framing only.
    # Retain this test identity and all exact byte/no-op oracles below.
    raw=s.source_bytes
    with pytest.raises(ModelError, match='plan_lf_required'):
        parse_plan(raw.replace(b'\n', b'\r\n'), path=s.path)
    s=parse_plan(raw,path=s.path)
    encoded=encode_plan_exchange([s],output_format=format,reqif_limits=limits() if format=='reqif' else None)
    if format == 'csv':
        assert encoded.startswith(b'profile,path,record\r\n') and encoded.endswith(b'\r\n')
    result=decode_plan_exchange(encoded,input_format=format,reqif_limits=limits() if format=='reqif' else None)[0]
    assert result.source_bytes==raw
    model=supplied([s],format=format,qualified=True)
    report=prepare_plan_import(model,**qualified_inputs(model,[s],format=format,expected={s.path:s.file_sha256}))
    assert report.plan_valid and report.data['created_ids']==[] and report.data['updated_ids']==[]
    assert report.plan.data['base']=={'model_root_sha256':report.plan.data['expected_result']['model_root_sha256'],'scope_descriptor':report.plan.data['base']['scope_descriptor']}
    assert report.plan.data['operations'][0]['sources'][0]['after'].encode()==raw


@pytest.mark.parametrize('format',['csv','ndjson','reqif'])
def test_duplicate_carriers_never_become_a_partial_success(format):
    s=source()
    with pytest.raises(ModelError,match='plan_exchange_duplicate_source'):
        encode_plan_exchange([s,s],output_format=format,reqif_limits=limits() if format=='reqif' else None)
    raw=encode_plan_exchange([s],output_format=format,reqif_limits=limits() if format=='reqif' else None)
    if format=='ndjson':raw=raw+raw
    elif format=='csv':raw=raw+raw.split(b'\r\n',1)[1]
    else:
        start=raw.index(b'<SPEC-OBJECT ');end=raw.index(b'</SPEC-OBJECT>',start)+len(b'</SPEC-OBJECT>')
        raw=raw[:end]+raw[start:end]+raw[end:]
    with pytest.raises(ModelError):decode_plan_exchange(raw,input_format=format,reqif_limits=limits() if format=='reqif' else None)


@pytest.mark.parametrize('strategy',['error','skip','update'])
def test_expected_local_bytes_conflict_even_when_projection_hash_is_unchanged(strategy):
    old=source()
    # Four backticks are valid metadata fences; tildes are code examples.
    changed=parse_plan(old.source_bytes.replace(b'```specroad-plan-v1',
        b'````specroad-plan-v1',1).replace(b'\n```\n',b'\n````\n',1),path=old.path)
    assert changed.source_bytes != old.source_bytes
    assert changed.file_sha256 != old.file_sha256
    assert [p.sha256 for p in changed.projections] == [p.sha256 for p in old.projections]
    assert [p.data for p in changed.projections]==[p.data for p in old.projections]
    report=prepare_plan_import(supplied([changed]),**inputs([old],expected={old.path:old.file_sha256},strategy=strategy))
    assert not report.plan_valid and report.data['conflicts']
    assert report.data['operations']==[]
    with pytest.raises(ModelError):report.require_valid()


@pytest.mark.parametrize('strategy',['error','skip'])
def test_explicit_known_identity_strategies_do_not_overwrite(strategy):
    old=source(); incoming=source(entry_title='Foreign change')
    model=supplied([old],qualified=True)
    report=prepare_plan_import(model,**qualified_inputs(model,[incoming],expected={old.path:old.file_sha256},strategy=strategy))
    assert report.data['operations']==[]
    assert report.plan_valid==(strategy=='skip')
    if strategy=='skip':assert report.data['skipped'][0]['path']==old.path


def test_saved_observation_and_external_input_sha_are_revalidated():
    s=source(); model=supplied(qualified=True); args=qualified_inputs(model,[s]); report=prepare_plan_import(model,**args)
    with pytest.raises(ModelError,match='plan_import_input_changed'):
        prepare_plan_import(model,**{**args,'expected_input_sha256':'0'*64})
    saved=report.data;saved['expected_sources'][s.path]='0'*64
    with pytest.raises(ModelError,match='plan_import_observation_changed'):
        assess_plan_import(jcs(saved),model,**args)


def test_new_maturity_never_imports_a_foreign_approval():
    s=source(); record=carrier_record(s)
    raw=s.source_bytes.replace(b'"maturity": "draft"',b'"maturity": "approved"')
    imported=parse_plan(raw,path=s.path)
    with pytest.raises(ModelError,match='plan_import_new_maturity'):
        prepare_plan_import(supplied(),**inputs([imported]))


@pytest.mark.parametrize('format', ['csv', 'ndjson', 'reqif'])
def test_changed_approved_content_withdraws_local_approval_without_foreign_metadata(format):
    from specroad.changes.plan_source_operation import sources
    old = source()
    old = parse_plan(old.source_bytes.replace(b'"maturity": "draft"',
        b'"maturity": "approved"'), path=old.path)
    incoming = source(entry_title='Changed after approval')
    model = supplied([old], format=format, qualified=True)
    report = prepare_plan_import(model,
        **qualified_inputs(model, [incoming], format=format, expected={old.path:old.file_sha256}))
    assert report.plan_valid and not report.write_authorized, report.data
    target = sources(report.plan.data['operations'][0], 'after')[0]
    values = {p.data['id']:p.data for p in target.projections}
    assert values[PLAN] == old.projections[0].data
    assert values[ENTRY]['maturity'] == 'proposed'
    assert values[ENTRY]['revision'] == old.projections[1].data['revision'] + 1
    assert values[ENTRY]['created_by'] == old.projections[1].data['created_by']
    assert values[ENTRY]['created_at'] == old.projections[1].data['created_at']


def test_changed_mapping_cannot_claim_complete_carrier_profile():
    from specroad.exchange.plan_mapping import plan_exchange_mapping
    from specroad.mappings import ExchangeMapping
    s=source();args=inputs([s]); original=plan_exchange_mapping('ndjson')
    data=original.data;data['fields']=data['fields'][:-1];modified=ExchangeMapping(jcs(data))
    args.update(mapping_resources=[modified],mapping_sha256=modified.sha256)
    with pytest.raises(ModelError,match='plan_exchange_mapping_mismatch'):prepare_plan_import(supplied(),**args)


@pytest.mark.parametrize('change',['header','datatype','definition','extra'])
def test_reqif_interpreted_but_unrepresented_information_is_not_discarded(change):
    raw=encode_plan_exchange([source()],output_format='reqif',reqif_limits=limits())
    if change=='header':raw=raw.replace(b'<TITLE>plan-exchange-v1</TITLE>',b'<TITLE>Hidden content</TITLE>')
    elif change=='datatype':raw=raw.replace(b'IDENTIFIER="plan-json"',b'IDENTIFIER="plan-json" LONG-NAME="Hidden"')
    elif change=='definition':raw=raw.replace(b'IDENTIFIER="plan-record"',b'IDENTIFIER="plan-record" LONG-NAME="Hidden"')
    else:raw=raw.replace(b'</REQ-IF>',b'<TOOL-EXTENSIONS><EXTRA/></TOOL-EXTENSIONS></REQ-IF>')
    with pytest.raises(ModelError):decode_plan_exchange(raw,input_format='reqif',reqif_limits=limits())


def test_xml_limits_and_dtd_are_not_bypassed_by_carrier_wrapper():
    from specroad.exchange.reqif import ReqIFLimits
    raw=encode_plan_exchange([source()],output_format='reqif',reqif_limits=limits())
    with pytest.raises(ModelError):decode_plan_exchange(raw,input_format='reqif',reqif_limits=ReqIFLimits(20,2,2,20,2,20,100))
    with pytest.raises(ModelError):decode_plan_exchange(b'<!DOCTYPE REQ-IF [<!ENTITY x SYSTEM "file:///forbidden">]>'+raw,input_format='reqif',reqif_limits=limits())


def test_additive_capability_migration_is_explicit_and_old_bytes_are_not_rewritten():
    from support.targets import model
    old=model([]); before=dict(old.source_files)
    with pytest.raises(ModelError,match='plan_import_additive_migration_required'):
        prepare_plan_import(old,**inputs([source()]))
    assert old.source_files==before


def test_apply_requires_host_authority_and_fresh_live_sources(tmp_path):
    from support.native_plan_authoring import setup, files, ALLOW
    from specroad.authoring.project_sources import AuthoringSources
    root=setup(tmp_path/'project',with_plan=False);before=files(root);native=AuthoringSources(root);model=native.model
    args=qualified_inputs(model,[source()],native_sources=native,transaction_id='stale-plan-import')
    with pytest.raises(ModelError,match='typed_import_execution_inputs_required'):
        apply_plan_import(model,transaction_id='no-authority',authority=None,**args)
    assert files(root)==before
    raw=(root/'specroad.json').read_bytes();(root/'specroad.json').write_bytes(raw+b'\n')
    before=files(root)
    with pytest.raises(ModelError):apply_plan_import(model,transaction_id='stale-plan-import',authority=ALLOW,**args)
    assert all(files(root)[p]==value for p,value in before.items())


def test_plan_projection_input_does_not_pretend_to_be_a_complete_carrier():
    from specroad.exchange.ndjson import encode_ndjson
    raw=encode_ndjson([dict(format_version='1.1.0',object_kind='artifact',object=source().projections[0].data)])
    with pytest.raises(ModelError,match='plan_exchange_carrier_required'):
        decode_plan_exchange(raw,input_format='ndjson')


def test_explicit_force_saved_plan_keeps_native_carriers_and_records_forced_state(tmp_path):
    from support.native_plan_authoring import setup, files, ALLOW
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.authoring.native_saved import apply_saved
    root=setup(tmp_path/'project',with_plan=False); before=files(root)
    native=AuthoringSources(root); args=qualified_inputs(native.model,[source()],native_sources=native)
    report=prepare_plan_import(native.model,**args)
    result=apply_saved(root,{'plan_bytes':report.plan.source_bytes},actor=args['actor'],
        request_id=args['request_id'],force=True,force_reason='Explicit synthetic carrier import',authority=ALLOW)
    assert result['status']=='forced' and not result['approval_granted']
    assert all(files(root)[p]==raw for p,raw in before.items())
    assert (root/source().path).read_bytes().startswith(b'# [PLAN]')
    assert not any(p.startswith('spec/plan-entries/') for p in files(root))


def test_same_schema_import_keeps_protected_migration_originals(tmp_path):
    from support.native_plan_authoring import setup, files, ALLOW
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.migration.planning import plan_migration
    from specroad.migration.transaction_target import materialized_files
    from support.plan_models import migration
    from support.model import put
    root=setup(tmp_path/'project',with_plan=False)
    # Explicit additive migration is separately checked; import only owns plans.
    config=json.loads((root/'specroad.json').read_bytes());config['schema_version']='0.2.0'
    put(root,'specroad.json',jcs(config))
    original={p:raw for p,raw in files(root).items() if p!='foreign.txt'}
    fields,_=migration(original)
    planned=plan_migration(original,**fields)
    assert planned.ready
    migrated=materialized_files(planned.change_plan,original)
    for p,raw in migrated.items():put(root,p,raw)
    before=files(root)
    native=AuthoringSources(root)
    apply_plan_import(native.model,transaction_id='after-migration-import',authority=ALLOW,
        **qualified_inputs(native.model,[source()],native_sources=native,transaction_id='after-migration-import'))
    assert all(files(root)[p]==raw for p,raw in before.items())
    assert original['specroad.json']!=files(root)['specroad.json']


@pytest.mark.parametrize('bound', ['project', 'profile'])
def test_import_caller_limits_cannot_raise_configured_xml_bounds(bound):
    from support.model import configuration_value
    from support.profiles import profile_data
    from support.targets import model
    config = configuration_value(schema_version='0.3.0')
    profile = profile_data(profile_id='core')
    if bound == 'project':
        config['resource_limits'] = {'xml_depth': 1}
    else:
        profile['hard_limits'] = {'xml_depth': 1}
    native = model([], config=config, profiles=[profile])
    before = dict(native.source_files)
    with pytest.raises(ModelError):
        prepare_plan_import(native, **inputs([source()], format='reqif'))
    assert native.source_files == before


@pytest.mark.parametrize('phase', ['missing', 'failed', 'changed-saved'])
def test_native_import_rechecks_host_gates_before_any_write(tmp_path, phase):
    from support.native_plan_authoring import setup, files, ALLOW
    from specroad.authoring.project_sources import AuthoringSources
    from specroad.validation import ModelGate
    root = setup(tmp_path/'project', with_plan=False)
    native = AuthoringSources(root)
    args = qualified_inputs(native.model, [source()], native_sources=native,
                            transaction_id='blocked-import')
    valid = prepare_plan_import(native.model, **args)
    assert valid.plan_valid
    before = files(root)
    if phase == 'missing':
        args['gates'] = tuple(g for g in args['gates'] if g.gate_id != 'extension:plan-authoring')
    else:
        # A separate current host check fails; all native gates remain present.
        gate = ModelGate('extension:import-host', '1',
            lambda c: c.dependency_result({i:[] for i in c.subjects}),
            lambda c: c.result([{'reason':'synthetic_current_host_failure', 'severity':'error'}]))
        args['gates'] += (gate,)
    report = prepare_plan_import(native.model, **args)
    assert not report.plan_valid
    if phase != 'missing':
        assert any(d['rationale'] == 'synthetic_current_host_failure' for d in report.data['diagnostics'])
    with pytest.raises(ModelError, match='plan_import_observation_changed' if phase == 'changed-saved'
                       else 'valid_import_plan_required'):
        apply_plan_import(native.model, transaction_id='blocked-import', authority=ALLOW,
            plan_bytes=valid.canonical_bytes if phase == 'changed-saved' else None, **args)
    assert files(root) == before


@pytest.mark.parametrize('missing', ['extension:plan-authoring', 'extension:target-resources'])
def test_import_needs_explicit_native_host_gates(missing):
    from specroad.model.errors import ModelError
    model = supplied(qualified=True)
    args = qualified_inputs(model, [source()])
    assert prepare_plan_import(model, **args).plan_valid
    args['gates'] = tuple(g for g in args['gates'] if g.gate_id != missing)
    report = prepare_plan_import(model, **args)
    assert not report.plan_valid and not report.write_authorized
    assert report.data['target_assessment']['missing_command_gates'] == [missing]
    with pytest.raises(ModelError, match='valid_import_plan_required'):
        report.require_valid()


@pytest.mark.parametrize('format', ['csv', 'ndjson', 'reqif'])
@pytest.mark.parametrize('invalid', ['crlf', 'tilde-metadata'])
def test_exchange_envelopes_cannot_authorize_invalid_native_plan_sources(format, invalid):
    import csv
    import io
    import xml.etree.ElementTree as ET
    s = source()
    original = carrier_record(s)
    record = dict(original)
    if invalid == 'crlf':
        raw = s.source_bytes.replace(b'\n', b'\r\n')
        reason = 'plan_lf_required'
    else:
        raw = s.source_bytes.replace(b'```specroad-plan-v1', b'~~~~specroad-plan-v1', 1)
        raw = raw.replace(b'\n```\n', b'\n~~~~\n', 1)
        reason = 'plan_heading_required'
    record.update(source_utf8=raw.decode('utf-8'), source_sha256=sha256(raw).hexdigest())
    # A fresh source hash and apparently valid projections are no parser proof.
    if format == 'ndjson':
        payload = jcs(dict(format_version='1.1.0', object_kind='plan_source', object=record)) + b'\n'
    elif format == 'csv':
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, lineterminator='\r\n')
        writer.writerow(['profile', 'path', 'record'])
        writer.writerow([record['profile'], record['path'], jcs(record).decode()])
        payload = stream.getvalue().encode('utf-8')
    else:
        root = ET.fromstring(encode_plan_exchange([s], output_format='reqif', reqif_limits=limits()))
        for element in root.iter():
            tag = element.tag.rsplit('}', 1)[-1]
            if tag == 'ATTRIBUTE-VALUE-STRING':
                element.set('THE-VALUE', jcs(record).decode())
            elif tag == 'DATATYPE-DEFINITION-STRING':
                element.set('MAX-LENGTH', str(len(jcs(record).decode())))
        payload = ET.tostring(root, encoding='utf-8')
    with pytest.raises(ModelError, match=reason):
        decode_plan_exchange(payload, input_format=format,
            reqif_limits=limits() if format == 'reqif' else None)
    model = supplied(format=format, qualified=True)
    before = dict(model.source_files)
    args = inputs([s], format=format)
    args.update(input_bytes=payload, expected_input_sha256=sha256(payload).hexdigest())
    with pytest.raises(ModelError, match=reason):
        prepare_plan_import(model, **args)
    assert model.source_files == before
