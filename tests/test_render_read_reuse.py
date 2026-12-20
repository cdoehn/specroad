"""One real reference pass per export, keeping independent public readers."""
from unittest.mock import patch

import pytest

from specroad.bundles import BundleError
from specroad.bundles._partial_read import partial_read_snapshot
from specroad.changes.target_model import TargetModel
from specroad.documents import _reference_sources as sources, rendering
from specroad.documents._read_model import PartialDocumentModel
from specroad.documents.references import resolve_artifact_reference
from specroad.documents.requirement_presentation import resolve_requirement_presentation
from specroad.model.errors import ModelError
from support.read_only import no_write_attempts
from support.reference_project import records
from support.targets import model
from test_partial_read_commands import extracted


def separate_reads(supplied, doc, fmt):
    with patch.object(rendering, '_resolve',
            lambda reads, key: resolve_artifact_reference(reads.model, key)), \
         patch.object(rendering, '_presentation',
            lambda reads, key: resolve_requirement_presentation(reads.model, key)):
        return rendering.render_document(supplied, doc, output_format=fmt)


@pytest.mark.parametrize('fmt', ['html', 'markdown'])
def test_all_reference_positions_match_fresh_reads_and_use_one_bound_index(fmt):
    values = records(4, requirements=3)
    supplied, doc = model(values), values[0]['id']
    with no_write_attempts():
        expected = separate_reads(supplied, doc, fmt)
        with patch.object(sources, 'read_records', wraps=sources.read_records) as inventory, \
             patch.object(sources, 'read_root', wraps=sources.read_root) as root, \
             patch.object(sources, 'local_references', wraps=sources.local_references) as edges, \
             patch.object(rendering, '_resolve', wraps=rendering._resolve) as blocks, \
             patch.object(rendering, '_presentation', wraps=rendering._presentation) as requirements:
            actual = rendering.render_document(supplied, doc, output_format=fmt)
        assert actual == expected
        assert [x.call_count for x in (inventory, root, edges)] == [1, 1, 1]
        assert [x.args[1] for x in blocks.call_args_list] == [b['id'] for b in values[2:6]]
        assert requirements.call_count == 3
        assert len({id(x.args[0]) for x in blocks.call_args_list + requirements.call_args_list}) == 1
        values[-1]['statement'] += ' Revised.'
        changed = model(values)
        new = rendering.render_document(changed, doc, output_format=fmt)
        assert new == separate_reads(changed, doc, fmt) and new != expected


def test_partial_export_preserves_original_read_checks_and_exact_bytes(tmp_path):
    root, _, values, _, _ = extracted(tmp_path)
    supplied = PartialDocumentModel(partial_read_snapshot(root))
    obs = supplied.partial
    verify = type(obs).verify_current
    with no_write_attempts(), patch.object(type(obs), 'verify_current', autospec=True, side_effect=verify) as calls:
        expected = separate_reads(supplied, values[0]['id'], 'html')
        observations = calls.call_count
        calls.reset_mock()
        assert rendering.render_document(supplied, values[0]['id'], output_format='html') == expected
        assert calls.call_count == observations > 0

    # Even a whitespace change between lookup and presentation invalidates the snapshot.
    reads = sources.ReferenceReads(supplied, recheck_partial=True)
    with no_write_attempts():
        target = rendering._resolve(reads, values[2]['id']).data['target']
    path = root / target['path']
    path.write_bytes(path.read_bytes() + b'\n')
    with no_write_attempts(), pytest.raises(BundleError) as stale:
        rendering._presentation(reads, target['artifact_id'])
    assert (stale.value.reason, stale.value.exit_code) == ('bundle_partial_read_changed', 6)


def test_missing_referenced_object_keeps_the_first_native_failure():
    values = records(3, requirements=2)
    supplied, doc = model(values[:-1]), values[0]['id']
    with no_write_attempts():
        with pytest.raises(ModelError) as original:
            separate_reads(supplied, doc, 'html')
        with pytest.raises(ModelError) as actual:
            rendering.render_document(supplied, doc, output_format='html')
    assert type(original.value) is type(actual.value)
    assert original.value.diagnostic() == actual.value.diagnostic()


def test_reference_preparation_is_constant_across_distinct_requirements():
    # Exercise the scaling boundary on the shared path only. The byte oracle
    # above deliberately uses few records because it prepares each separately.
    counts = []
    for size in (1, 10, 100):
        values = records(size, requirements=size)
        supplied = model(values)
        with (no_write_attempts(),
              patch.object(TargetModel, 'snapshot', autospec=True, side_effect=TargetModel.snapshot) as snapshots,
              patch.object(TargetModel, 'manifest', autospec=True, side_effect=TargetModel.manifest) as manifests,
              patch.object(sources, 'read_records', wraps=sources.read_records) as inventory,
              patch.object(sources, 'local_references', wraps=sources.local_references) as edges,
              patch.object(rendering, '_presentation', wraps=rendering._presentation) as requirements):
            rendering.render_document(supplied, values[0]['id'], output_format='html')
        assert [c.args[1] for c in requirements.call_args_list] == [r['id'] for r in values[-size:]]
        assert inventory.call_count == edges.call_count == 1
        counts.append((snapshots.call_count, manifests.call_count))
    assert len(set(counts)) == 1 and all(counts[0])


@pytest.mark.parametrize('fmt', ['html', 'markdown'])
def test_nested_occurrences_retain_bound_text_and_cycle_diagnostics(fmt):
    from support.domain import domain_value
    from support.records import block_value
    from test_document_includes import edge, include_project
    values = include_project()
    requirement = domain_value('requirement', statement='مثال', language='ar', text_direction='rtl')
    values[-1] = {**block_value('artifact_ref'), 'id': values[-1]['id'],
                  'relations': [edge('references', requirement['id'], 20)]}
    values.append(requirement)
    doc = values[0]['id']
    supplied = model(values)
    with no_write_attempts():
        expected = separate_reads(supplied, doc, fmt)
        with patch.object(rendering, '_resolve', wraps=rendering._resolve) as resolved:
            assert rendering.render_document(supplied, doc, output_format=fmt) == expected
        assert [c.args[1] for c in resolved.call_args_list] == [values[-2]['id']] * 2
        values[4]['relations'][0]['target'] = doc
        cyclic = model(values)
        with pytest.raises(ModelError) as original:
            separate_reads(cyclic, doc, fmt)
        with pytest.raises(ModelError) as actual:
            rendering.render_document(cyclic, doc, output_format=fmt)
        assert actual.value.reason == 'document_include_cycle'
        assert actual.value.diagnostic() == original.value.diagnostic()
        assert actual.value.exit_code == original.value.exit_code == 3
