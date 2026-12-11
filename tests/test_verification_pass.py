"""One checked inventory per pass, including overlapping release selections."""
from unittest.mock import patch

import pytest

from specroad.changes.target_model import TargetModel, _default_scope
from specroad.graph.references import RelationReferences
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.verification import resolve_required_checks, select_verification_runs
from specroad.verification import _required_obligations as obligations, _sources as sources
from support.domain import domain_value
from support.records import ref
from support.targets import model
from support.verification_pairs_021 import resolve_verification_target as old_pair
from test_verification_required_checks import project, edge, selected
from test_verification_required_checks_right import bindings_for, scope


def two_releases():
    values = project()
    first, second = ref('REL'), ref('REL', '2')
    values[0]['relations'].append(dict(edge(first, 20), type='scheduled_for'))
    values.extend([domain_value('release', id=first), domain_value('release', id=second),
                   domain_value('requirement', id=ref('REQ', '2'), relations=[
                       edge(ref('TEST'), 21), dict(edge(second, 22), type='scheduled_for')])])
    return values


def legacy_pair(reads, source, target):
    return old_pair(reads.model, source.identity.id, target.identity.id)


@pytest.mark.parametrize('release', [None, ref('REL'), ref('REL', '2')], ids=['project', 'first', 'second'])
def test_report_and_contract_digests_match_fresh_021_resolutions(release):
    supplied = model(two_releases())
    options = dict(configuration_id=None)
    if release is not None:
        options.update(scope_descriptor=scope(kind='release', selector={'release_id': release}),
                       scope_bindings=bindings_for(supplied))
    actual = resolve_required_checks(supplied, **options)
    with patch.object(obligations, '_resolve_target', legacy_pair):
        previous = resolve_required_checks(supplied, **options)
    assert canonical_json_bytes(actual.data) == canonical_json_bytes(previous.data)
    assert actual.sha256 == previous.sha256
    if release is not None:
        expected = ref() if release == ref('REL') else ref('REQ', '2')
        assert {row['subject_artifact_id'] for row in actual.data['required_checks']} == {expected}


@pytest.mark.parametrize('runs', [False, True])
def test_one_snapshot_reference_check_and_report_root_for_all_pairs(runs):
    supplied = model(project())
    root = supplied.manifest(supplied.artifacts, _default_scope()).sha256
    evaluation = selected() if runs else None
    ownership = TargetModel.snapshot
    manifest = TargetModel.manifest
    with patch.object(TargetModel, 'snapshot', autospec=True, side_effect=ownership) as snapshots, \
         patch.object(sources, 'RelationReferences', wraps=RelationReferences) as references, \
         patch.object(TargetModel, 'manifest', autospec=True, side_effect=manifest) as manifests:
        if runs:
            result = select_verification_runs(supplied, evaluation, configuration_id=None).data
            assert result['run_selection_evaluated']
            report = result['coverage']['required_set']
        else:
            report = resolve_required_checks(supplied, configuration_id=None).data
        assert snapshots.call_count == references.call_count == 1
        # The owned TargetModel constructor checks its manifest once, then the
        # pair reports request the same project root once for the whole pass.
        assert manifests.call_count == 2
    for row in report['contracts']:
        old = old_pair(supplied, row['subject_artifact_id'], row['contract_id'])
        assert old.data['model_root_sha256'] == root
        assert old.sha256 == row['resolution_sha256']


def test_a_new_pass_rejects_an_invalid_contract_after_a_valid_run():
    values = project()
    original = resolve_required_checks(model(values), configuration_id=None)
    contract = next(v for v in values if v['id'] == ref('VER', '1'))
    contract['subjects'] = [ref()]
    supplied = model(values)
    with pytest.raises(ModelError) as old:
        old_pair(supplied, ref('TASK'), contract['id'])
    with pytest.raises(ModelError) as new:
        resolve_required_checks(supplied, configuration_id=None)
    assert new.value.diagnostic() == old.value.diagnostic()
    assert new.value.reason == 'verification_subject_not_declared'
    contract['subjects'] = [ref('TASK')]
    assert resolve_required_checks(model(values), configuration_id=None).sha256 == original.sha256
