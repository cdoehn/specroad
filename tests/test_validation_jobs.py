"""Compare native serial and local validation on a handful of owned sources."""
from contextlib import contextmanager
import json
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from specroad.authoring import _document_mutation_validation as blocks
from specroad.changes._target_materialization import validation_resources
from specroad.model.canonical import canonical_json_bytes as encode
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.profiles import ProfileResource
from specroad.validation import ModelDocument, core, production
from specroad.validation import _document_jobs as jobs, _local_checks as local
from support.inspection import inspection_project
from support.languages import small_restore_registry
from support.profiles import profile_data, selector
from support.read_only import inventory, no_write_attempts
from support.records import block_value, ref
from support.reference_project import edge, records, write
from test_document_reference_pass import invoke


@contextmanager
def two_workers():
    # Exercise the real isolated interpreters with small inputs.
    with patch.object(jobs, '_cpu_count', return_value=2), patch.object(jobs, '_MIN_DOCUMENTS_PER_JOB', 1):
        yield


def text_project():
    values = records(1)
    for position, kind in enumerate(('prose', 'admonition'), 1):
        block = dict(block_value(kind), id=ref('BLOCK', str(position)))
        block['payload']['markdown'] = 'Überprüfung 日本語 e\u0301.'
        values[1]['relations'].append(edge('contains', block['id'], position + 2, position=position))
        values.append(block)
    return values


def test_cli_full_report_and_exit_match_with_disjoint_native_inputs(tmp_path):
    root, values = tmp_path / 'project', text_project()
    model = write(root, values)
    before = inventory(root)
    argv = ['validate', '--project', str(root), '--format', 'json', '--strict']
    with no_write_attempts():
        expected = invoke(argv)
        assert expected[0] == 0, expected
        assert invoke([*argv, '--jobs=4']) == expected  # small project
    with two_workers(), no_write_attempts(allow_subprocess=True), \
         patch.object(jobs, 'run_child', wraps=jobs.run_child) as children, \
         patch.object(core, '_structural_inputs', wraps=core._structural_inputs) as serial, \
         patch.object(core, 'observe_profile_fields', wraps=core.observe_profile_fields) as fields, \
         patch.object(production, 'evaluate_language', wraps=production.evaluate_language) as language, \
         patch.object(production, 'evaluate_project_languages', wraps=production.evaluate_project_languages) as mixed, \
         patch.object(blocks, 'parse_prose', wraps=blocks.parse_prose) as prose, \
         patch.object(blocks, '_resolve', wraps=blocks._resolve) as references:
        assert invoke([*argv, '--jobs', '4']) == expected
    assert children.call_count == 2
    assert not any(check.called for check in (serial, fields, language, prose))
    assert mixed.called and references.called
    seen = []
    for call in children.call_args_list:
        assert call.args[0][1:4] == ('-I', '-S', '-B')
        rows, profile, configuration, registry = json.loads(call.kwargs['input_bytes'])
        assert profile.encode() == model.profile.canonical_bytes
        assert configuration.encode() == model.configuration_bytes
        assert registry.encode() == model.language_registry.source_bytes
        seen.extend((path, text.encode()) for path, text in rows)
    assert sorted(seen) == [(d.path, d.content) for d in model.documents]
    assert json.loads(expected[1])['result']['checked_ids'] == sorted(v['id'] for v in values)
    assert inventory(root) == before


def test_selected_findings_keep_their_stage_and_input_bindings(tmp_path):
    values = records(0)
    values[-1]['language'] = 'qzz'
    profile = ProfileResource(encode(profile_data(required_fields=[selector(fields=['/owner'])])))
    model = inspection_project(tmp_path, artifacts=values, extra_profiles=(profile,),
                               language_registry=small_restore_registry())
    resources = validation_resources(model)
    options = dict(profile=model.profile, resources=resources, selected_ids=[values[-1]['id']])
    expected = core.validate_model(model.documents, **options).data
    stages = {s['stage']: s['diagnostics'] for s in expected['stages']}
    assert stages['profiles'][0]['reason'] == 'profile_required_field'
    assert stages['language_policy'][0]['reason'] == 'unverified_registry'
    with two_workers(), local.local_checks(2):
        local.project_artifacts(model, 2)
        assert local.matching(model.documents, model.profile, resources) is not None
        first, *rest = model.documents
        changed = (ModelDocument(first.path, first.content + b'\n'), *rest)
        assert local.matching(changed, model.profile, resources) is None
        assert local.matching(model.documents, write(tmp_path / 'other', records(0)).profile, resources) is None
        assert encode(core.validate_model(model.documents, **options).data) == encode(expected)
    assert local.matching(model.documents, model.profile, resources) is None


def test_cli_selected_error_survives_interrupted_partitions(tmp_path):
    root, values = tmp_path / 'project', records(0)
    values[-1]['language'] = 'qzz'
    write(root, values)
    argv = ['validate', values[-1]['id'], '--project', str(root), '--strict', '--format', 'json']
    expected = invoke(argv)
    assert expected[0] != 0 and b'unverified_registry' in expected[1], expected
    with two_workers(), patch.object(jobs, 'run_child', side_effect=OSError('unavailable')) as children, \
         patch.object(core, '_structural_inputs', wraps=core._structural_inputs) as replay:
        assert invoke([*argv, '--jobs', '2']) == expected
    assert children.call_count == 2 and replay.called


@pytest.mark.parametrize('fault', ['truncated', 'different-input', 'changed-flag', 'wrong-id', 'wrong-hash'])
def test_partition_confirmation_must_match_each_source_and_check(tmp_path, fault):
    model = write(tmp_path, records(0))
    values = {d.path: json.loads(d.content) for d in model.documents}

    def broken(command, *, input_bytes, **options):
        checksum, rows = json.loads(jobs._inspect(input_bytes))
        if fault == 'truncated':
            rows.pop()
        if fault == 'wrong-id':
            rows[0][1] = 'other'
        if fault == 'wrong-hash':
            rows[0][2] = '0' * 64
        if fault == 'changed-flag':
            rows[0][3] = 'repeat'
            reply = jobs._encode([checksum, rows])
        else:
            reply = jobs._receipt(b'other' if fault == 'different-input' else input_bytes, rows)
        return CompletedProcess(command, 0, reply, b'')

    with patch.object(jobs, 'run_child', side_effect=broken):
        assert jobs._partition(model, model.documents, values) is None


@pytest.mark.parametrize('fault', ['duplicate-key', 'type', 'relation', 'prose', 'admonition'])
def test_worker_rejects_malformed_local_inputs(tmp_path, fault):
    model = write(tmp_path, records(0))
    doc, _, requirement = records(0)
    if fault == 'relation':
        doc['relations'] *= 2
        value = doc
    elif fault in ('prose', 'admonition'):
        value = block_value(fault)
        value['payload']['markdown'] = '# Forbidden heading'
    else:
        value = requirement
        if fault == 'type':
            value['priority'] = []
    path = artifact_path(value['artifact_type'], value['id'], 'SR')
    text = encode(value).decode()
    if fault == 'duplicate-key':
        text = '{"id":"duplicate",' + text[1:]
    request = jobs._encode([[[path, text]], model.profile.canonical_bytes.decode(),
                            model.configuration_bytes.decode(), model.language_registry.source_bytes.decode()])
    with pytest.raises(ModelError) as error:
        jobs._inspect(request)
    if fault in ('prose', 'admonition'):
        assert error.value.reason == 'prose_heading_forbidden'
    if fault == 'duplicate-key':
        assert error.value.reason == 'duplicate_key'


def test_process_limit_observes_cpus_requested_jobs_and_useful_work():
    with patch.object(jobs, '_cpu_count', return_value=3):
        assert [jobs.worker_count(8, n) for n in (0, 511, 512, 2048)] == [0, 1, 2, 3]
        assert jobs.worker_count(2, 2048) == 2
        assert jobs.worker_count(1, 2048) == 1
    with patch.object(jobs, '_cpu_count', return_value=None):
        assert jobs.worker_count(8, 2048) == 1
