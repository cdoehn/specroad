"""Per-role peaks and their simultaneous sum describe different observations."""
import pytest

from analyzer_benchmark.verify import LIMIT, resource_status, verify_process_samples


def test_separate_rss_peaks_do_not_replace_the_simultaneous_total():
    parent = dict(pid=10, ppid=1, start_ticks=99, role='parent')
    worker = dict(pid=11, ppid=10, start_ticks=108, role='worker')
    known = {10: parent, 11: worker}
    samples = [dict(start_ns=i, end_ns=i+1, rss_bytes=p+w,
                    processes=[dict(parent, rss_bytes=p), dict(worker, rss_bytes=w)])
               for i, (p, w) in enumerate([(LIMIT-20, 10), (5, 50)])]
    peaks = verify_process_samples(samples, known, 10, 11)
    assert peaks == {'parent': LIMIT-20, 'worker': 50}
    joint_peak = max(row['rss_bytes'] for row in samples)
    assert joint_peak < LIMIT < sum(peaks.values())
    assert resource_status(1, joint_peak, LIMIT) == 'passed'
    assert resource_status(1, joint_peak, LIMIT+1) == 'inconclusive'
    assert resource_status(121, joint_peak, LIMIT) == 'failed'
    only_parent = dict(samples[0], processes=[samples[0]['processes'][0]], rss_bytes=LIMIT-20)
    with pytest.raises(ValueError, match='missing_parent_or_worker_rss'):
        verify_process_samples([only_parent], known, 10, 11)
