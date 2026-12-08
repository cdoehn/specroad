"""Operator diagnostics for a single Python version's manual CI plan."""
from html import escape
from math import ceil


def package_summary(plan, *, error=None):
    tests = plan['tests']
    rules = plan['rules']
    shards = plan.get('shards')
    longest = sorted(range(len(tests)), key=lambda i: (-tests[i]['estimate_ns'], tests[i]['nodeid']))[:5]
    packages = {i: shard['shard'] for shard in shards or [] for i in shard['tests'] if i in longest}
    return {
        'python': plan['context']['python'],
        'workers': rules['workers'],
        'tests': len(tests),
        'fallback_tests': sum(test['duration_ns'] is None for test in tests),
        'packages': len(shards) if shards is not None else None,
        'dedicated_packages': ([s['shard'] for s in shards
                                if s['estimated_seconds'] > rules['target_seconds']]
                               if shards is not None else None),
        'longest_tests': [
            {'nodeid': tests[i]['nodeid'], 'duration_ns': tests[i]['duration_ns'],
             'estimated_seconds': ceil(tests[i]['estimate_ns'] / 1_000_000_000),
             'package': packages.get(i)}
            for i in longest
        ],
        'error': error,
    }


def write_summary(path, summary):
    """Append one run-summary section; all test-controlled text stays literal."""
    packages = summary['packages']
    if packages is None:
        counts = 'No executable package plan.'
    else:
        dedicated = ', '.join(str(i) for i in summary['dedicated_packages']) or 'none'
        counts = f"**{packages} packages** · dedicated package IDs: {dedicated}."
    lines = [
        f"### CPython {summary['python']} · manual regression plan", '',
        f"{counts} {summary['tests']} tests · {summary['workers']} workers per planning host · "
        f"{summary['fallback_tests']} tests using the fallback estimate.", '',
    ]
    if summary['error'] is not None:
        lines += ['<pre>' + escape(summary['error']) + '</pre>', '']
    lines += ['Longest individual tests, ordered by estimated execution time.', '',
              '<table><tr><th>Test</th><th>Measured</th><th>With planning reserve</th><th>Package</th></tr>']
    for test in summary['longest_tests']:
        measured = test['duration_ns']
        observed = 'unknown' if measured is None else f'{measured / 60_000_000_000:.1f} min'
        estimated = test['estimated_seconds'] / 60
        package = '—' if test['package'] is None else test['package']
        lines.append(f"<tr><td><code>{escape(test['nodeid'])}</code></td>"
                     f"<td>{observed}</td><td>{estimated:.1f} min</td><td>{package}</td></tr>")
    lines += ['</table>', '']
    with path.open('a', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')
