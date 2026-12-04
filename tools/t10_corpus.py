"""Evaluate the fixed T.10 edition with the shipped offline language worker."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path[:0] = [str(ROOT), str(ROOT/'src'), str(ROOT/'tools')]

from reviews.contracts import decode, require
from reviews.freeze import edition
from reviews.language_corpus import LABELS
from reviews.repository import read_bytes
from specroad.analyzers._model_session import MODEL_SHA256
from specroad.analyzers._values import AnalyzerError, digest
from specroad.analyzers._worker_process import BOOTSTRAP
from specroad.analyzers.file_adapter import default_inputs
from specroad.analyzers.packages import ReportPackage
from specroad.analyzers.requests import create_request
from verification_support.publication import evidence_target, publish_report
from t10_corpus_scoring import grade as grade, observations


def frozen_input(root):
    source = root/'verification/fixtures/language_corpus_t10.json'
    raw = read_bytes(source)
    fingerprint = sha256(raw).hexdigest()
    require(read_bytes(source.with_suffix('.sha256')) == (fingerprint+'  '+source.name+'\n').encode(),
            'Frozen edition digest mismatch')
    frozen = decode(raw)
    require(frozen == edition(root/'reviews'), 'Frozen edition differs from reviewed bytes or permission')
    return frozen, fingerprint


def language_request(label, cases):
    inputs = default_inputs({})
    subjects, by_key = [], {}
    for number, case in enumerate(cases, 1):
        # The input is the frozen text. No unrelated project is installed or scanned.
        original = dict(id='TEST-REQ-'+str(number).zfill(4), revision=1,
                        language=case['language'], statement=case['text'])
        binding = dict(artifact_id=original['id'], artifact_revision=original['revision'],
                       artifact_sha256=digest(original), field_pointer='/statement')
        key = digest(binding)
        by_key[key] = case
        subjects.append(dict(binding, subject_key=key, declared_language=case['language'],
                             value=case['text'], value_sha256=digest(case['text'])))
    request = create_request(analyzers=inputs['analyzers'], settings=inputs['settings'],
                             extensions=inputs['extensions'], subjects=subjects,
                             context=dict(resources=inputs['context'], subject_keys=sorted(by_key)),
                             analysis_id='t10:'+label)
    return request, by_key


def native_group(directory, label, cases, python, distribution):
    request, by_key = language_request(label,cases)
    request_file = directory/(label+'-request.json')
    request_file.write_bytes(request.canonical_bytes)
    command = [str(python), '-I', '-S', '-B', '-c', BOOTSTRAP, str(distribution)]
    request_hash = sha256(request.canonical_bytes).hexdigest()
    try:
        run = subprocess.run(command, input=request.canonical_bytes, capture_output=True, check=False,
                             cwd=directory, env=dict(PATH=os.defpath, LANG='C.UTF-8',
                                                     OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1'))
    except OSError as error:
        return dict(request_sha256=request_hash, worker_exit=None, error=type(error).__name__, passed=False)
    package_file = directory/(label+'-package.json')
    package_file.write_bytes(run.stdout)
    result = dict(request_sha256=request_hash,
                  response_sha256=sha256(run.stdout).hexdigest(), worker_exit=run.returncode, passed=False)
    if run.returncode:
        (directory/(label+'-stderr.txt')).write_bytes(run.stderr)
        return result
    try:
        package = ReportPackage(run.stdout, request=request)
        require(len(package.reports) == 1, 'Expected one language report')
        report = package.reports[0].data
        rows = observations(report, by_key)
        result.update(grade(rows), cases=rows, engine=report['engine'], run_status=report['run_status'])
        runtime = report['extensions'].get('specroad.engine_inventory', {}).get('runtime')
        if isinstance(runtime, dict):
            result['worker_runtime'] = {key: runtime.get(key) for key in
                                        ('implementation', 'python_version', 'executable_sha256', 'machine', 'system')}
        result['passed'] = (result['passed'] and report['run_status'] == 'complete' and
                            report['analyzer']['descriptor']['analyzer_id'] == 'specroad.py3langid' and
                            report['engine']['model_sha256']['value'] == MODEL_SHA256)
    except (ValueError, KeyError, AnalyzerError) as error:
        result.update(error=str(error), passed=False)
    return result


def evaluate(root, output, python, distribution):
    root, python, distribution = Path(root).resolve(), Path(python).resolve(strict=True), Path(distribution).resolve(strict=True)
    frozen, fingerprint = frozen_input(root)
    directory = evidence_target(output, root)
    directory.mkdir()
    groups = {}
    result = dict(format_version=1, edition=frozen['edition'], corpus_sha256=frozen['corpus_sha256'],
                  frozen_file_sha256=fingerprint, interpreter_sha256=sha256(python.read_bytes()).hexdigest(),
                  languages=groups, passed=False, release_approved=False)
    for label in LABELS:
        cases = [row for row in frozen['cases'] if row['language'] == label]
        groups[label] = native_group(directory,label,cases,python,distribution)
    result['passed'] = all(group['passed'] for group in groups.values())
    publish_report(directory/'outcome.json', root, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, required=True, help='Interpreter of the offline language distribution')
    parser.add_argument('--distribution', type=Path, required=True, help='Verified installed adapter and model directory')
    parser.add_argument('--output', type=Path, required=True, help='New evidence directory with an existing parent')
    args = parser.parse_args()
    result = evaluate(ROOT, args.output, args.python, args.distribution)
    print(json.dumps({k:result[k] for k in ('frozen_file_sha256', 'passed', 'release_approved')}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
