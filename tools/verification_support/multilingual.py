"""The exact current-source scope of the language, number and Plan regressions."""
from .analyzer_matrix import observation


REGRESSIONS = tuple('R-%02d' % n for n in range(48, 88))
CORPUS = {
    minor: 'tests/test_t10_corpus_adapter.py::' + name
    for minor, name in (
        *[(f'3.{n}', f'test_frozen_edition_on_other_supported_minors[3.{n}]') for n in range(10, 14)],
        ('3.14', 'test_real_default_worker_on_the_entire_frozen_edition'),
    )
}
U3 = 'tests/test_multilingual_regression.py::test_analysis_identity_leaves_mixed_subject_hashes_and_u3_results_intact'


def multilingual_report(integration, run_status):
    if integration is None:
        return None
    rows = {r['case_id']: r for r in integration['cases']}
    # Historical inventories predate the joined language/number regression.
    if not all(name in rows for name in REGRESSIONS) or U3 not in rows['R-62']['test_ids']:
        return None
    states = {name: rows[name]['status'] for name in REGRESSIONS}
    real = {minor: observation([test], rows['R-52']['test_outcomes'], run_status)['status']
            for minor, test in CORPUS.items()}
    numeric = observation([U3], rows['R-62']['test_outcomes'], run_status)['status']
    return {'regressions': states, 'frozen_corpus_by_python_minor': real, 'appendix_u3': numeric,
            'source_evidence': next((rows[n]['evidence_binding'] for n in REGRESSIONS
                                     if rows[n]['evidence_binding'] is not None), None),
            'all_technical_checks_passed': all(state == 'passed' for state in
                                               (*states.values(), *real.values(), numeric)),
            'release_approved': False}
