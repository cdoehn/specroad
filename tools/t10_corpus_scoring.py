"""Pure T.10 scoring and projection of validated native observations."""
from reviews.contracts import require
from specroad.analyzers._values import digest


def measurements(rows):
    counts = dict(correct=0, wrong=0, undetermined=0, failed=0)
    for row in rows:
        status = row['status']
        if status == 'detected' and row['detected_language']:
            kind = 'correct' if row['detected_language'] == row['language'] else 'wrong'
        elif status == 'undetermined' and row['detected_language'] is None:
            kind = 'undetermined'
        else:
            kind = 'failed'
        counts[kind] += 1
    total = len(rows)
    return dict(total=total, **counts, wrong_rate=counts['wrong']/total if total else None,
                undetermined_rate=counts['undetermined']/total if total else None)


def grade(rows):
    main = measurements([r for r in rows if r['partition'] == 'long'])
    short = measurements([r for r in rows if r['partition'] == 'short_technical'])
    passed = (len(rows) == 25 and main['total'] == 20 and short['total'] == 5
              and main['correct'] >= 18 and main['wrong'] == main['failed'] == short['failed'] == 0)
    return dict(long=main, short_technical=short, passed=passed)


def observations(report, by_key):
    subjects = report['subjects']
    require(len(subjects) == len(by_key) and {s['subject_key'] for s in subjects} == set(by_key),
            'Missing or duplicate native decisions')
    rows = []
    for subject in subjects:
        case = by_key[subject['subject_key']]
        require(subject['value_sha256'] == digest(case['text']) and subject['declared_language'] == case['language'],
                'Decision refers to different source bytes or language')
        observation = subject['payload'].get('specroad.language_detection', {}).get('decision', {})
        rows.append(dict(id=case['id'], language=case['language'], partition=case['partition'],
                         text_sha256=case['text_sha256'], status=observation.get('status','unavailable'),
                         detected_language=observation.get('language'), reason=observation.get('reason')))
    return sorted(rows, key=lambda row:row['id'])
