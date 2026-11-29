"""Merge and publication diagnostics retain their actual Markdown byte origin."""
from hashlib import sha256

import pytest

from specroad.merge import plan_merge_publication, prepare_merge_target
from specroad.merge.publication_target import validate_publication_target
from specroad.qualification.project import project_validation_report
from specroad.result_contract import ResultContractError
from specroad.storage.plan_markdown import parse_plan
from support.merge_resolution import ACTOR, WHEN
from support.plan_merge import ENTRY, PATH, PLAN, bind, versions
from support.plan_merge_apply import target
from support.read_only import inventory


def _check(bound, candidate, checked, phase):
    sources, history, merge = bound
    if phase == 'target':
        result = prepare_merge_target(candidate.canonical_bytes, merge.canonical_bytes,
            sources, history=history, expected_metadata_sha256=candidate.sha256,
            expected_plan_sha256=merge.sha256)
        assert result.target_validated, result.data
        assert not result.data['write_authorized'] and not result.data['approval_granted']
        return result.data['validation']['source_report']
    plan = plan_merge_publication(sources.ours.source_root, checked.canonical_bytes,
        candidate.canonical_bytes, merge.canonical_bytes, sources, history=history,
        expected_target_sha256=checked.sha256, expected_metadata_sha256=candidate.sha256,
        expected_plan_sha256=merge.sha256, change_plan_id='synthetic-source-binding',
        actor=ACTOR, planned_at=WHEN)
    observation = validate_publication_target(plan, sources.ours.files, candidate.files)
    return observation.data['native']


@pytest.mark.parametrize('phase', ('target', 'publication'))
def test_complete_merge_report_binds_one_original_carrier_for_all_projections(tmp_path, phase):
    old, left, right = versions()
    left[ENTRY]['implemented'] = True
    right[ENTRY]['title'] = 'Independently selected target'
    bound = bind(tmp_path, (old, left, right))
    candidate, checked = target(bound)
    before = inventory(tmp_path)
    report = _check(bound, candidate, checked, phase)
    carriers = [row for row in report['source_bindings'] if row['path'] == PATH]
    assert carriers == [{'path': PATH, 'sha256': sha256(candidate.files[PATH]).hexdigest()}]
    assert {PLAN, ENTRY} <= set(report['identified_ids'])
    assert report['model_valid'] is True and report['checks_complete'] is True
    assert inventory(tmp_path) == before


@pytest.mark.parametrize('phase', ('target', 'publication'))
def test_report_for_different_bytes_with_identical_plan_projections_is_rejected(tmp_path, monkeypatch, phase):
    old, left, right = versions()
    right[ENTRY]['title'] = 'Same semantic target'
    bound = bind(tmp_path, (old, left, right))
    candidate, checked = target(bound)
    before = inventory(tmp_path)
    observations = []

    def mismatched_report(files, *, services=None):
        model, root, _ = project_validation_report(files, services=services)
        alternate = dict(files)
        alternate[PATH] = b'<!-- Different physical carrier -->\n' + files[PATH]
        original = parse_plan(files[PATH], path=PATH)
        substituted = parse_plan(alternate[PATH], path=PATH)
        assert [p.data for p in original.projections] == [p.data for p in substituted.projections]
        _, _, report = project_validation_report(alternate, services=services)
        assert report.data['model_valid'] is True and report.complete
        observations.append(report.data)
        # A valid report for different bytes is not evidence about this model.
        return model, root, report

    module = ('specroad.merge.target' if phase == 'target'
              else 'specroad.qualification.project')
    monkeypatch.setattr(module + '.project_validation_report', mismatched_report)
    with pytest.raises(ResultContractError):
        _check(bound, candidate, checked, phase)
    assert len(observations) == 1
    assert inventory(tmp_path) == before
