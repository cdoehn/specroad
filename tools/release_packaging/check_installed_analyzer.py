"""Run one known and one short subject through the installed offline worker."""
import sys

sys.path.insert(0, '/usr/lib/specroad')
from specroad.analyzers._values import digest
from specroad.analyzers._worker_process import invoke_worker
from specroad.analyzers.file_adapter import default_inputs
from specroad.analyzers.requests import create_request


def main():
    inputs = default_inputs({})
    subjects, expected = [], {}
    cases = [('The operator can open the project and read the complete specification before making a change.',
              'detected', 'en'), ('7', 'undetermined', None)]
    for number, (text, status, language) in enumerate(cases, 1):
        original = dict(id='TEST-REQ-' + str(number).zfill(4), revision=1, language='en', statement=text)
        binding = dict(artifact_id=original['id'], artifact_revision=1, artifact_sha256=digest(original),
                       field_pointer='/statement')
        key = digest(binding)
        expected[key] = (status, language)
        subjects.append(dict(binding, subject_key=key, declared_language='en', value=text, value_sha256=digest(text)))
    request = create_request(analyzers=inputs['analyzers'], settings=inputs['settings'], extensions=inputs['extensions'],
                             subjects=subjects, context=dict(resources=inputs['context'], subject_keys=sorted(expected)),
                             analysis_id='ubuntu:offline')
    report, = invoke_worker(request).reports
    decisions = {}
    for subject in report.data['subjects']:
        result = subject['payload']['specroad.language_detection']['decision']
        decisions[subject['subject_key']] = (result['status'], result.get('language'))
    if report.data['run_status'] != 'complete' or decisions != expected:
        raise ValueError(f'Installed analyzer returned unexpected decisions: {decisions}')


if __name__ == '__main__':
    main()
