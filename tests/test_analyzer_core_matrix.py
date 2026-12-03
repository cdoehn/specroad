"""The separately built Core has to answer a real analysis request on every supported minor."""
import json
from pathlib import Path

import pytest

from specroad.analyzers.packages import ReportPackage
from specroad.model.canonical import canonical_json_bytes
from support.network_isolation import NETWORK_ISOLATION
from support.processes import run_python
from support.python_matrix import MINORS, runtime_prefix
from support.read_only import inventory
from test_acceptance_python_matrix import matrix_distribution as matrix_distribution
from test_acceptance_python_matrix import matrix_runtimes as matrix_runtimes
from t10_corpus import language_request


CORE_RUN = """
import importlib.util
import json
sys.path.insert(0, sys.argv[1])
assert all(importlib.util.find_spec(name) is None for name in ('numpy', 'py3langid'))
from specroad.cli.application import dispatch_result
from specroad.cli.results import thaw
result = dispatch_result(['analyzer', 'run', '--request', sys.argv[2], '--format', 'json'])
assert result.command == 'analyzer.run'
print(json.dumps(thaw(result.result)))
raise SystemExit(result.exit_code)
"""


@pytest.mark.parametrize('minor', MINORS)
def test_core_preserves_the_request_without_the_optional_engine(
        tmp_path, minor, matrix_runtimes, matrix_distribution):
    frozen = Path(__file__).resolve().parents[1] / 'verification/fixtures/language_corpus_t10.json'
    case = next(row for row in json.loads(frozen.read_bytes())['cases']
                if row['language'] == 'de' and row['partition'] == 'long')
    request, _ = language_request('de', [case])
    source = tmp_path / 'request.json'
    source.write_bytes(request.canonical_bytes)
    before = inventory(tmp_path)
    row = matrix_runtimes[minor]
    # The worker is an allowed child here and inherits the kernel network isolation.
    program = NETWORK_ISOLATION + runtime_prefix(row, minor) + CORE_RUN
    process = run_python(['-I', '-S', '-B', '-c', program, str(matrix_distribution[0]), str(source)],
                         tmp_path, python=row['executable'], capture=True)
    assert process.returncode == 5, (process.stdout, process.stderr)
    data = json.loads(process.stdout)
    package = ReportPackage(canonical_json_bytes(data), request=request)
    report, = package.reports
    original, = request.data['subjects']
    result, = report.data['subjects']
    assert result['subject_key'] == original['subject_key']
    assert report.data['run_status'] == 'unavailable'
    assert report.data['coverage']['counts'] == dict(expected=1, done=0, undetermined=0, failed=0, open=1)
    decision = result['payload']['specroad.language_detection']['decision']
    assert decision['status'] == 'unavailable' and decision['language'] is None and not decision['scores']
    assert report.data['engine']['model_sha256']['value'] is None
    assert inventory(tmp_path) == before
