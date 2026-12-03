"""Portable native Proposal Work retains original Markdown and joint checks."""
from copy import deepcopy
import shutil

import pytest
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256
from specroad.proposals.check import check_proposal_project
from specroad.work.proposal import prepare_proposal_work, resume_proposal_work
from specroad.work._proposal_contract import _report
from specroad.work.resume import WorkResumeError
from specroad.work.open_existing import open_existing_work
from specroad.cli.commands import builtin_registry
from support.plan_proposals import PlanProposalCase
from support.proposal_work import recorded, store_for, finish
from support.read_only import inventory

__all__ = ['recorded']


@pytest.mark.parametrize('mode', ['spec', 'plan', 'mixed'])
def test_portable_work_preserves_plan_sources_and_complete_direct_checks(recorded, tmp_path, mode):
    case = PlanProposalCase(tmp_path/'project', mode=mode, start=False, approve=False)
    expected = check_proposal_project(case.root, case.original.data['id']).as_dict()['result']
    assert expected['passed'] and 'plan_consistency' in expected['checks']
    before = inventory(case.root)
    store = store_for(tmp_path/'work', case.root, case.original)
    initial = store.read()
    copied = {r['path']: initial.objects[r['sha256']] for r in initial.entries('inputs')
              if r['root_id'] == 'basis' and r['path'].endswith('.md')}
    assert copied == {s.path: s.source_bytes for s in case.before.plan_sources} and copied
    current = resume_proposal_work(store, max_units=1)
    assert current.as_dict()['state'] == 'running' and len(current.entries('completed')) == 1
    assert inventory(case.root) == before
    shutil.rmtree(case.root)
    # A new invocation reopens the owned checkpoint chain. The old in-process
    # store intentionally retains its live source boundary for that invocation.
    saved = inventory(tmp_path/'work')
    store = open_existing_work(tmp_path/'work', registry=builtin_registry())
    assert store.read().raw == current.raw and inventory(tmp_path/'work') == saved
    report, code = finish(store)
    assert code == 0 and report['passed'] and report['full_semantic_validation']
    assert {k: v for k, v in report.items() if k not in ('audit', 'result_sha256')} == {
        k: v for k, v in expected.items() if k not in ('audit', 'result_sha256')}
    assert {k: v for k, v in report['audit'].items() if k not in ('started_at', 'ended_at')} == {
        k: v for k, v in expected['audit'].items() if k not in ('started_at', 'ended_at')}
    assert not report['approval_granted'] and not report['write_authorized'] and not case.root.exists()
    saved = inventory(tmp_path/'work')
    assert finish(store) == (report, code) and inventory(tmp_path/'work') == saved
    # The optional native plan report does not permit missing mandatory checks,
    # arbitrary extra keys or invented claims of human/semantic assessment.
    for fault in ('missing', 'extra', 'semantic'):
        bad = deepcopy(report)
        if fault == 'missing': del bad['checks']['validation']
        elif fault == 'extra': bad['checks']['claimed_review'] = {}
        else: bad['checks']['plan_consistency']['semantic_correctness_assessed'] = True
        bad['result_sha256'] = canonical_json_sha256({k: v for k, v in bad.items() if k != 'result_sha256'})
        with pytest.raises(ValueError):
            _report(dict(report=bad, exit_code=0))


def test_changed_original_plan_cannot_start_work_for_old_proposal(recorded, tmp_path):
    case = PlanProposalCase(tmp_path/'project', mode='plan', start=False, approve=False)
    source = case.before.plan_sources[0]
    path = case.root/source.path
    raw = source.source_bytes
    assert b'Preserved prose' in raw
    path.write_bytes(raw.replace(b'Preserved prose', b'Changed prose', 1))
    before = inventory(case.root)
    with pytest.raises(WorkResumeError, match='proposal_work_basis_changed'):
        prepare_proposal_work(builtin_registry(), case.root, case.original.data['id'])
    assert inventory(case.root) == before
