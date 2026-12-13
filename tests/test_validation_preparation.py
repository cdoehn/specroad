"""Equivalent full reports and bounded preparation on small, native inputs."""
from unittest.mock import Mock, patch

import pytest

from specroad.authoring import _document_mutation_validation as blocks
from specroad.bundles import BundleError, prepare_partial_bundle
from specroad.bundles._partial_read import partial_read_snapshot
from specroad.bundles.extraction import extract_bundle
from specroad.documents import _reference_sources as sources
from specroad.documents._read_model import PartialDocumentModel
from specroad.documents.tables import resolve_table_block
from specroad.model import _schema
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.model.record_schemas import record_schema
from specroad.profiles.composition import check_composed_fields
from specroad.qualification import project as qualification
from specroad.query import NormalizedQuery
from specroad.validation import core
from support import reference_oracle
from support.model_validation import artifact, doc, profile
from support.profiles import selector
from support.records import block_value, record_value, ref
from support.reference_project import edge, records, write
from support.targets import model
from test_document_reference_pass import invoke
from test_partial_bundle import scope


def table_project():
    document, section, requirement = records(0)
    literal = dict(block_value('table'), id=ref('BLOCK', '1'))
    query = dict(block_value('query'), id=ref('BLOCK', '2'), relations=[], payload={
        'query': NormalizedQuery(filters={'type': ['requirement']}, limit=1).data,
        'columns': [{'field': '/title'}], 'empty_policy': 'omit'})
    for position, block in enumerate((literal, query)):
        section['relations'].append(edge('contains', block['id'], position + 1, position=position))
    return [document, section, literal, query, requirement]


def fresh_schema(factory, *variant, **options):
    schema = factory(*variant, **options)
    _schema._check_vocabulary(schema)
    return schema


@pytest.mark.parametrize('case', ['valid', 'table_error', 'schema_error'])
def test_full_cli_bytes_agree_with_fresh_preparation(tmp_path, case):
    project = tmp_path / 'project'
    values = table_project()
    write(project, values)
    if case != 'valid':
        literal = values[2]
        if case == 'table_error':
            literal['payload']['rows'] = [['a', 'b']]
        else:
            literal['revision'] = 0
        path = artifact_path('content_block', literal['id'], 'SR')
        (project / path).write_bytes(canonical_json_bytes(literal))
    argv = ['validate', '--strict', '--format', 'json', '--project', str(project)]
    with patch.object(qualification, '_block_semantics', reference_oracle._block_semantics), \
         patch.object(blocks, '_block_semantics', reference_oracle._block_semantics), \
         patch.object(core, 'cache', lambda read: read), \
         patch.object(_schema, '_checked_native_schema', fresh_schema):
        expected = invoke(argv)
    actual = invoke(argv)
    assert actual == expected  # exit code, entire output bytes and stderr
    assert (actual[0] == 0) == (case == 'valid')
    if case == 'table_error':
        assert b'table_row_width' in actual[1]


def test_table_results_share_one_inventory_and_root_and_bind_each_snapshot():
    values = table_project()
    root_hashes = []
    for title in ('First title', 'Revised title'):
        values[-1]['title'] = title
        supplied = model(values)
        expected = [resolve_table_block(supplied, v['id']) for v in values[2:4]]
        observed = []
        resolve = blocks._resolve_table

        def capture(reads, block_id):
            result = resolve(reads, block_id)
            observed.append(result)
            return result

        with patch.object(blocks, '_resolve_table', side_effect=capture), \
             patch.object(sources, 'read_records', wraps=sources.read_records) as inventory, \
             patch.object(sources, 'local_references', wraps=sources.local_references) as references, \
             patch.object(sources, 'read_root', wraps=sources.read_root) as root:
            blocks._block_semantics(supplied)
        assert observed == expected
        assert [p.call_count for p in (inventory, references, root)] == [1, 1, 1]
        assert observed[1].data['rows'][0]['cells'][0]['value'] == title
        root_hashes.append(observed[0].data['model_root_sha256'])
    assert root_hashes[0] != root_hashes[1]


def test_partial_tables_reverify_changed_member_before_the_second_block(tmp_path):
    origin, extracted = tmp_path / 'origin', tmp_path / 'partial'
    values = table_project()
    values[3].update(block_kind='table', payload=block_value('table')['payload'])
    write(origin, values)
    bundle = prepare_partial_bundle(origin, scope())
    extract_bundle(bundle.source_bytes, extracted)
    supplied = PartialDocumentModel(partial_read_snapshot(extracted))
    resolve = blocks._resolve_table
    visited = []

    def edit_after_first(reads, block_id):
        visited.append(block_id)
        result = resolve(reads, block_id)
        member = extracted / artifact_path('content_block', block_id, 'SR')
        member.write_bytes(member.read_bytes() + b'\n')
        return result

    with patch.object(blocks, '_resolve_table', side_effect=edit_after_first), pytest.raises(BundleError) as error:
        blocks._block_semantics(supplied)
    assert sorted(visited) == sorted(v['id'] for v in values[2:4])
    assert error.value.reason == 'bundle_partial_read_changed'


def test_field_diagnostics_follow_the_current_profile_for_every_artifact():
    values = [artifact('requirement', n) for n in range(3)]
    required = profile(required_fields=[selector(fields=['/owner'])])
    values[1]['owner'] = 'team'
    docs = [doc(v) for v in values]
    for current in (required, profile()):
        expected = [{**d, 'artifact_id': v['id'], 'path': source.path}
                    for source, v in zip(docs, values)
                    for d in check_composed_fields(current, v)['diagnostics']]
        before = current.canonical_bytes
        with patch.object(core, 'observe_profile_fields', wraps=core.observe_profile_fields) as checked:
            stages = core.validate_model(docs, profile=current).data['stages']
        assert checked.call_count == len(values)
        assert all(call.args[0] is checked.call_args.args[0] for call in checked.call_args_list)
        fields = next(stage for stage in stages if stage['stage'] == 'profiles')
        assert fields['checked_ids'] == [v['id'] for v in values]
        assert fields['diagnostics'] == expected
        assert current.canonical_bytes == before
        if current is required:
            assert [d['artifact_id'] for d in expected] == [values[0]['id'], values[2]['id']]


def test_native_schema_variants_are_private_and_public_schemas_are_rechecked():
    value = record_value('relation_review', source_id=ref('PENTRY', '1'))
    factory = Mock(wraps=record_schema)
    for plans in (True, False, True):
        options = dict(plan_references=plans)
        schema = record_schema('relation_review', '0.2.0', **options)
        def check_native():
            _schema._validate_native(value, factory, 'relation_review', '0.2.0', **options)
        if plans:
            _schema.validate_builtin(value, schema)
            check_native()
            schema['properties']['source_id'] = False
            with pytest.raises(ModelError) as changed:
                _schema.validate_builtin(value, schema)
            assert changed.value.pointer == '/source_id'
            check_native()
        else:
            with pytest.raises(ModelError) as external:
                _schema.validate_builtin(value, schema)
            with pytest.raises(ModelError) as native:
                check_native()
            assert native.value.diagnostic() == external.value.diagnostic()
    assert factory.call_count == 2
