"""One real requirement suffices to observe the two independent identities."""
import json

from specroad.analyzers.requests import AnalyzerRequest
from specroad.cli.application import dispatch_result
from specroad.cli.results import thaw
from specroad.work.analyzer import checked
from support.domain import domain_value
from support.read_only import inventory, make_project
from test_analyzer_work import early, finish, recorded, store_at


def test_partial_work_keeps_its_own_id_before_and_after_the_snapshot(tmp_path, recorded):
    root = tmp_path / 'project'
    root.mkdir()
    make_project(root, domain_value('requirement'))
    before = inventory(root)
    work = tmp_path / 'work'
    paused = early(['request', '--analyzer', 'specroad.py3langid',
                    '--project', str(root), '--work-dir', str(work)], tmp_path)
    assert paused.exit_code == 8 and paused.result is None
    original = store_at(work).read()
    assert checked(original)[1] is None
    initial = original.as_dict()
    analysis_id = initial['normalized_arguments']['analysis_id']
    assert analysis_id == paused.details['analysis_id'] and analysis_id.startswith('AN-')
    work_id = initial['work_id']
    assert work_id.startswith('WORK-') and initial['request_id'] is None
    completed = finish(work, tmp_path)
    assert completed.exit_code == 0
    data = thaw(completed.result)['data']
    reopened = store_at(work).read()
    assert data == checked(reopened)[1].data and data['request_id'] == analysis_id
    assert len(data['subjects']) == 1
    assert reopened.as_dict()['work_id'] == work_id and reopened.as_dict()['request_id'] is None
    assert inventory(root) == before


def test_invalid_input_cannot_allocate_analyzer_work(tmp_path, monkeypatch, recorded):
    from specroad.work import _analyzer_request
    from t10_corpus import language_request

    # Start with a complete native single-subject input. Removing only its ID
    # must fail before the Work manifest can allocate anything.
    request, _ = language_request('en', [{'language': 'en', 'text': 'Original text.'}])
    assert AnalyzerRequest(request.canonical_bytes).analysis_id.value == 't10:en'
    data = request.data
    del data['request_id']
    source = tmp_path / 'request.json'
    source.write_text(json.dumps(data))
    before = inventory(tmp_path)

    def unexpected_manifest(*args, **kwargs):
        raise AssertionError('An invalid explicit input reached Work allocation')

    monkeypatch.setattr(_analyzer_request, '_create_manifest', unexpected_manifest)
    response = dispatch_result(['analyzer', 'run', '--request', str(source),
                                '--work-dir', str(tmp_path / 'work')], cwd=tmp_path)
    assert response.exit_code == 3 and response.continuation is None
    assert inventory(tmp_path) == before
