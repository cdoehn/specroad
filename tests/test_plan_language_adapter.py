"""Actual existing isolated library; no fabricated Plan language-quality claim."""
import pytest
from language_packaging.inventory import NUMPY

from specroad.analyzers.subjects import request_from_project
from specroad.analyzers.file_adapter import default_inputs
from specroad.analyzers.evaluation import evaluate_reports
from support.analyzer_acceptance import invoke_case
from support.analyzer_runtimes import runtime_factory
from support.plan_language import project, PLAN, ENTRY
from support.read_only import inventory


@pytest.mark.parametrize('minor',tuple(NUMPY))
def test_existing_real_adapter_preserves_native_mixed_plan_subjects(tmp_path,monkeypatch,runtime_factory,minor):
    root=tmp_path/'project'; _,_,requirement,_=project(root)
    supplied=default_inputs({})
    request=request_from_project(root,**supplied,subject_ids=[PLAN,ENTRY,requirement['id']],analysis_id='plan-real')
    before=inventory(root)
    runtime=runtime_factory(minor)
    package=invoke_case(monkeypatch,runtime,request,protected_paths=(root,))
    report=package.reports[0].data
    assert package.request.canonical_bytes==request.canonical_bytes
    assert report['run_status']=='complete'
    counts=report['coverage']['counts']
    assert counts['expected']==counts['done']+counts['undetermined']==5
    assert counts['open']==counts['failed']==0
    originals={s['subject_key']:s for s in request.data['subjects']}
    assert {s['subject_key'] for s in report['subjects']}==set(originals)
    for subject in report['subjects']:
        assert all(subject[k]==v for k,v in originals[subject['subject_key']].items() if k!='value')
    assert report['engine']['model_sha256']['value']==runtime[2]['model']['sha256']
    assert report['operational']['test_probe']['model_loads']==1
    assert evaluate_reports([package.canonical_bytes],project=root,current_inputs=supplied).data['all_reports_current']
    assert inventory(root)==before
