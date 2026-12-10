"""Differential CLI, per-pass work and single/partial source-binding contracts."""
import io
import json
from unittest.mock import patch

import pytest

from specroad.authoring import _document_mutation_validation as validation
from specroad.changes.target_model import TargetModel
from specroad.cli import main
from specroad.documents import _reference_sources as sources
from specroad.documents.references import ArtifactReferenceError, resolve_artifact_reference
from specroad.qualification import project as qualification
from support import reference_oracle as old
from support.reference_project import example, records
from support.targets import model


def invoke(argv):
    out, err = io.BytesIO(), io.BytesIO()
    stdout = io.TextIOWrapper(out, encoding='utf-8', write_through=True)
    stderr = io.TextIOWrapper(err, encoding='utf-8', write_through=True)
    code = main(argv, stdout=stdout, stderr=stderr)
    return code, out.getvalue(), err.getvalue()


@pytest.mark.parametrize('case', ['zero', 'one', 'repeated', 'missing', 'duplicate', 'cycle', 'paragraph', 'multiple'])
@pytest.mark.parametrize('strict', [False, True])
def test_cli_reference_report_is_byte_identical_on_the_same_project(tmp_path, case, strict):
    project = tmp_path / 'project'
    example(project, case)
    argv = ['validate', '--project', str(project), '--format', 'json']
    if strict:
        argv.append('--strict')
    with patch.object(qualification, '_block_semantics', old._block_semantics), \
         patch.object(validation, '_block_semantics', old._block_semantics), \
         patch.object(validation, '_resolve', side_effect=AssertionError('oracle called optimized code')), \
         patch.object(old, 'resolve_artifact_reference', wraps=old.resolve_artifact_reference) as baseline:
        expected = invoke(argv)
    with patch.object(old, 'resolve_artifact_reference', side_effect=AssertionError('CLI called oracle')), \
         patch.object(validation, '_resolve', wraps=validation._resolve) as optimized:
        actual = invoke(argv)
    assert actual == expected
    assert actual[0] == (0 if case in ('zero', 'one', 'repeated') else 3), actual
    expected_reason = {'missing': 'invalid_artifact_reference', 'duplicate': 'duplicate_relation_id',
                       'cycle': 'relation_hierarchy_cycle', 'paragraph': 'prose_heading_forbidden',
                       'multiple': 'invalid_artifact_reference'}.get(case)
    reasons = [row['rationale'] for row in json.loads(actual[1])['diagnostics']]
    assert reasons == ([] if expected_reason is None else [expected_reason])
    visited = [call.args[1] for call in optimized.call_args_list]
    assert visited == [call.args[1] for call in baseline.call_args_list]
    if case in ('one', 'repeated'):
        assert len(set(visited)) == (1 if case == 'one' else 2)
    elif case in ('zero', 'paragraph'):
        # Invalid prose fails during export-scope validation, before block semantics.
        assert not visited


def test_each_pass_builds_one_owned_index_and_checks_relations_once():
    supplied = model(records(5))
    real_snapshot = TargetModel.snapshot
    with patch.object(TargetModel, 'snapshot', autospec=True, side_effect=real_snapshot) as snap, \
         patch.object(sources, 'read_records', wraps=sources.read_records) as inventory, \
         patch.object(sources, 'local_references', wraps=sources.local_references) as edges, \
         patch.object(sources, 'read_root', wraps=sources.read_root) as root:
        validation._block_semantics(supplied)
        assert [x.call_count for x in (snap, inventory, edges, root)] == [1, 1, 1, 1]
    empty = model(records(0))
    with patch.object(validation, 'ReferenceReads', side_effect=AssertionError('unexpected reference preparation')):
        validation._block_semantics(empty)


def test_descriptor_cache_uses_canonical_values_and_only_successful_checks():
    supplied = model(records(2))
    block = records(2)[2]['id']
    reads = sources.ReferenceReads(supplied)
    with patch.object(sources, 'local_references', side_effect=[ValueError('first failure'), None]) as edges:
        with pytest.raises(ValueError, match='first failure'):
            reads.sources(block, ArtifactReferenceError)
        reads.sources(block, ArtifactReferenceError)
        assert edges.call_count == 2
    with patch.object(sources, 'read_root', side_effect=[ValueError('invalid'), 'first', 'second']) as root:
        with pytest.raises(ValueError):
            reads.root({'a': 1, 'b': 2})
        assert reads.root({'a': 1, 'b': 2}) == reads.root({'b': 2, 'a': 1}) == 'first'
        assert reads.root({'a': 2, 'b': 1}) == 'second'
        assert root.call_count == 3


def test_separate_passes_and_single_reads_bind_new_bytes_at_the_same_target_id():
    values = records(2)
    projections = []
    for revision in (1, 2):
        values[-1].update(revision=revision, statement=f'Requirement revision {revision}.')
        supplied = model(values)
        seen = []
        native = validation._resolve
        def capture(reads, block_id):
            result = native(reads, block_id)
            seen.append(result)
            return result
        with patch.object(validation, '_resolve', side_effect=capture):
            validation._block_semantics(supplied)
        for block, result in zip(values[2:4], seen, strict=True):
            assert result == resolve_artifact_reference(supplied, block['id']) == old.resolve_artifact_reference(supplied, block['id'])
        projections.append(seen[0])
    before, after = projections
    assert before.target_record['id'] == after.target_record['id']
    assert before.target_source_bytes != after.target_source_bytes
    assert before.data['model_root_sha256'] != after.data['model_root_sha256']


def test_partial_reference_reads_match_the_oracle_and_recheck_membership(tmp_path):
    from specroad.bundles import prepare_partial_bundle
    from specroad.bundles.extraction import extract_bundle
    from specroad.bundles._partial_read import partial_read_snapshot
    from specroad.documents._read_model import PartialDocumentModel
    from test_partial_bundle import scope
    from support.reference_project import write
    root, partial = tmp_path / 'origin', tmp_path / 'partial'
    values = records(2)
    write(root, values)
    bundle = prepare_partial_bundle(root, scope())
    extract_bundle(bundle.source_bytes, partial)
    observed = partial_read_snapshot(partial)
    supplied = PartialDocumentModel(observed)
    for block in values[2:4]:
        assert resolve_artifact_reference(supplied, block['id']) == old.resolve_artifact_reference(supplied, block['id'])
    with patch.object(PartialDocumentModel, 'snapshot', autospec=True,
                      side_effect=PartialDocumentModel.snapshot) as verify:
        validation._block_semantics(supplied)
        assert verify.call_count == 2
