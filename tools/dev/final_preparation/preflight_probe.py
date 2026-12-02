"""Cold-process instrumentation of the actual automatic preflight, not a gate.

This standalone observer imports Core only from the supplied distribution. The
measured interval excludes bootstrap, input creation and result serialization.
No command handler, artificial success result or model service is substituted.
"""
import io
import json
import os
from pathlib import Path
import resource
import sys
import time


def probe(distribution, project):
    sys.path.insert(0, str(distribution))
    from specroad.cli import main
    from specroad.cli.commands import builtin_registry
    from specroad.cli.invocation_context import prepare_invocation
    from specroad.cli.results import thaw
    root = Path(project).resolve(strict=True)
    # The reference bootstrap is an actual version invocation in this process.
    output = io.StringIO()
    if main(['version', '--format', 'json'], stdout=output, stderr=io.StringIO()):
        raise ValueError('bootstrap_failed')
    invocation = builtin_registry().parse(['validate', '--project', str(root)])
    directories = {'.', '.specroad', '.specroad/locks', '.specroad/transactions',
                   '.specroad/recovery', '.specroad/write-state'}
    files = directories | {'specroad.json', '.specroad/locks/project.json', '.specroad/write-state/pending.json'}
    events = []
    active = [True]

    def audit(event, args):
        if not active[0] or event not in ('open', 'os.listdir', 'os.scandir'):
            return
        value = args[0]
        if isinstance(value, int):
            value = os.readlink('/proc/self/fd/' + str(value))
        if not isinstance(value, (str, bytes, os.PathLike)):
            raise ValueError('unknown_preflight_access')
        path = Path(os.fsdecode(value))
        # CPython audit events for native descriptor-relative opens omit dir_fd.
        # The security boundary supplies component names; only its exact bounded
        # metadata names are accepted below. Absolute paths remain root checked.
        if path.is_absolute():
            if not path.is_relative_to(root):
                return  # interpreter/distribution imports, outside project scope
            logical = path.relative_to(root).as_posix()
        else:
            logical = path.as_posix()
        allowed = files if event == 'open' else directories
        component_names = {'specroad.json', '.specroad', 'locks', 'transactions',
                           'recovery', 'write-state', 'project.json', 'pending.json'}
        if logical not in allowed and not (event == 'open' and logical in component_names):
            raise ValueError('preflight_forbidden_access:' + logical)
        events.append([event, logical])

    sys.addaudithook(audit)
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    cpu, wall = time.process_time_ns(), time.monotonic_ns()
    try:
        prepared = prepare_invocation(invocation, cwd=root.parent)
    finally:
        elapsed_wall = time.monotonic_ns() - wall
        elapsed_cpu = time.process_time_ns() - cpu
        active[0] = False
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    summary = thaw(prepared.resolved.preflight)
    if not summary['preflight_passed'] or summary['model_loaded'] or summary['normal_operation_started']:
        raise ValueError('pure_preflight_required')
    return dict(format_version=1, kind='specroad-preflight-observation', complete=True,
        cpu_ns=elapsed_cpu, wall_ns=elapsed_wall, bootstrap_rss_bytes=before,
        maxrss_bytes=after, additional_rss_bytes=max(0, after-before), accesses=events,
        preflight=summary, bootstrap_command='version', handler_executed=False,
        release_accepted=False)


if __name__ == '__main__':
    print(json.dumps(probe(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
