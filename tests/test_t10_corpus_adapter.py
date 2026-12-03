"""One real installation for the complete edition, tiny rows for the edge arithmetic."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from support.analyzer_runtimes import runtime_factory as runtime_factory
from t10_corpus import evaluate, grade


ROOT = Path(__file__).resolve().parents[1]


def test_real_default_worker_on_the_entire_frozen_edition(tmp_path, runtime_factory, record_property):
    site, interpreter, manifest = runtime_factory('3.14')
    directory = tmp_path/'t10-evidence'
    result = evaluate(ROOT, directory, interpreter['executable'], site)
    assert json.loads((directory/'outcome.json').read_bytes()) == result
    record_property('t10_corpus_observations', json.dumps(result, sort_keys=True, ensure_ascii=False))
    assert result['interpreter_sha256'] == interpreter['sha256']
    frozen_file = ROOT/'verification/fixtures/language_corpus_t10.json'
    assert result['frozen_file_sha256'] == sha256(frozen_file.read_bytes()).hexdigest()
    frozen = {r['id']:r for r in json.loads(frozen_file.read_bytes())['cases']}
    allowed = {'de', 'en', 'es', 'hi', 'id', 'ja', 'pt', 'ru', 'zh'}
    assert set(result['languages']) == allowed
    assert result['frozen_file_sha256'] == '663ece2b09ae0860caeaa78cb623dc7e8306ad6349f8bf64f9a90257f0e76aba'
    seen = set()
    for label, group in result['languages'].items():
        assert group['worker_exit'] == 0 and group.get('run_status') == 'complete', (label,group.get('error'))
        assert group['engine']['model_sha256']['value'] == manifest['model']['sha256']
        assert {'numpy', 'py3langid'} <= set(group['engine']['library_versions']['value'])
        assert group['request_sha256'] == sha256((directory/(label+'-request.json')).read_bytes()).hexdigest()
        assert group['response_sha256'] == sha256((directory/(label+'-package.json')).read_bytes()).hexdigest()
        rows = group['cases']
        assert len(rows) == len({row['id'] for row in rows}) == 25
        for row in rows:
            expected = frozen[row['id']]
            assert row['id'] not in seen and row['text_sha256'] == expected['text_sha256']
            assert row['language'] == expected['language'] == label and row['partition'] == expected['partition']
            assert ((row['status'] == 'detected' and row['detected_language'] in allowed) or
                    (row['status'] == 'undetermined' and row['detected_language'] is None))
            seen.add(row['id'])
        long = [r for r in rows if r['partition'] == 'long']
        assert len(long) == 20
        assert sum(r['detected_language'] == label and r['status'] == 'detected' for r in long) >= 18, (label, long)
        assert all((r['status'], r['detected_language']) in [('detected',label),('undetermined',None)]
                   for r in long), (label,long)
        assert group['short_technical']['total'] == 5 and group['short_technical']['failed'] == 0
    assert seen == set(frozen)
    assert result['passed'] and result['release_approved'] is False


@pytest.mark.parametrize('boundary',['eighteen','seventeen','wrong-long','wrong-short','missing-short','failed-short'])
def test_exact_reference_threshold_and_separate_short_statistics(boundary):
    detected = dict(language='de', status='detected', detected_language='de')
    undecided = dict(language='de', status='undetermined', detected_language=None)
    rows = [dict(detected if i < 18 else undecided, partition='long') for i in range(20)]
    rows.extend(dict(undecided, partition='short_technical') for _ in range(5))
    if boundary == 'seventeen':
        rows[0].update(undecided)
    elif boundary == 'wrong-long':
        rows[19].update(status='detected', detected_language='en')
    elif boundary == 'wrong-short':
        rows[-1].update(status='detected', detected_language='en')
    elif boundary == 'missing-short':
        rows.pop()
    elif boundary == 'failed-short':
        rows[-1].update(status='unavailable')
    result = grade(rows)
    assert result['passed'] == (boundary in ('eighteen','wrong-short'))
    if boundary == 'wrong-short':
        assert result['short_technical']['wrong_rate'] == 0.2
        assert result['short_technical']['undetermined_rate'] == 0.8
