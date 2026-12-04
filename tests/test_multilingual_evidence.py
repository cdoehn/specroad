"""Small accounting vectors for the distinction between real and deterministic tests."""
from verification_support.integration_matrix import integration_report
from verification_support.multilingual import CORPUS, DECIMAL, EARLY, INVALID, REGRESSIONS, U3, multilingual_report


def test_numeric_success_cannot_supply_a_missing_or_stale_real_worker():
    ids = {name: ['ordinary'] for name in REGRESSIONS}
    ids.update({'R-52': list(CORPUS.values()), 'R-62': [U3, DECIMAL], 'R-75': [EARLY], 'R-72': [INVALID]})
    rows = [dict(case_id=name, test_ids=tests) for name, tests in ids.items()]
    value = {'specification_sha256': 'b'*64, 'cases': rows}
    binding = {key: 'a'*64 for key in ('source_sha256', 'specification_sha256', 'catalog_sha256',
                                       'collection_sha256', 'report_sha256')}
    binding.update(specification_sha256=value['specification_sha256'], selected_run={'run_id': 'example'})
    outcomes = {i: 'passed' for names in ids.values() for i in names}

    def report(status):
        integration = integration_report((value, 'c'*64), status, {'test_outcomes': outcomes},
                                         evidence_binding=binding)
        return multilingual_report(integration, status)

    assert report('current')['all_technical_checks_passed']
    del outcomes[CORPUS['3.10']]
    outcomes[CORPUS['3.11']] = 'skipped'
    partial = report('current')
    assert partial['appendix_u3'] == partial['deterministic_boundaries']['decimal_and_tags'] == 'passed'
    assert partial['frozen_corpus_by_python_minor']['3.10'] == 'open'
    assert partial['frozen_corpus_by_python_minor']['3.11'] == 'failed'
    assert partial['source_evidence'] == binding and not partial['all_technical_checks_passed']
    stale = report('stale')
    assert set(stale['frozen_corpus_by_python_minor'].values()) == {'stale'}
    assert stale['source_evidence'] is None and not stale['all_technical_checks_passed']
