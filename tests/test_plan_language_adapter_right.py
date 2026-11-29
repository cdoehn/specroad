"""R-83: German requirement, foreign Plan language and unsupported declaration."""
import json

import pytest

from specroad.analyzers.subjects import request_from_project
from specroad.analyzers.file_adapter import default_inputs
from specroad.analyzers.language_policy import execution_outcome
from specroad.model.paths import artifact_path
from support.plan_language import project,PLAN,ENTRY
from support.analyzer_acceptance import invoke_case
from support.analyzer_runtimes import runtime_factory
from support.read_only import inventory


@pytest.mark.parametrize('language,text',[
    ('en','The plan retains the complete original source and all independently selected subjects.\n\n'),
    ('ar','يحتفظ النظام بالنص الأصلي الكامل وجميع الحقول المحددة في خطة التنفيذ.\n\n')])
def test_foreign_plan_and_private_entry_language_never_change_german_requirement(
        tmp_path,monkeypatch,runtime_factory,language,text):
    root=tmp_path/'project'
    _,_,requirement,_=project(root,plan_changes={'language':language,'description':text},
        entry_changes={'language':'x-internal'})
    requirement.update(language='de',statement='Das System muss den vollständigen Originaltext und alle ausgewählten Felder unverändert erhalten.')
    (root/artifact_path('requirement',requirement['id'],'SR')).write_text(json.dumps(requirement,ensure_ascii=False))
    request=request_from_project(root,**default_inputs({}),subject_ids=[PLAN,ENTRY,requirement['id']])
    assert {s['artifact_id']:s['declared_language'] for s in request.data['subjects']}=={
        PLAN:language,ENTRY:'x-internal',requirement['id']:'de'}
    before=inventory(root)
    package=invoke_case(monkeypatch,runtime_factory(),request,protected_paths=(root,))
    report=package.reports[0].data
    assert report['run_status']=='complete' and report['coverage']['counts']['expected']==5
    assert report['coverage']['counts']['open']==report['coverage']['counts']['failed']==0
    for subject in report['subjects']:
        if subject['artifact_id']==ENTRY:
            comparison=subject['payload']['specroad.language_detection']['comparison']
            assert comparison is None or comparison['status']=='unverifiable'
    assert execution_outcome(package.reports)['all_languages_confirmed'] is False
    assert package.request.canonical_bytes==request.canonical_bytes and inventory(root)==before
