"""Cold-process instrumentation of the actual automatic preflight, not a gate.

This standalone observer imports Core only from the supplied distribution. The
measured interval excludes bootstrap, input creation and result serialization.
No command handler, artificial success result or model service is substituted.
"""
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import resource
import sys
import time


@contextmanager
def observe_accesses(root, events):
    directories = {'.', '.specroad', '.specroad/locks', '.specroad/transactions',
                   '.specroad/recovery', '.specroad/write-state'}
    files = directories | {'specroad.json', '.specroad/locks/project.json', '.specroad/write-state/pending.json'}
    import builtins
    native_open,native_builtin,native_io=os.open,builtins.open,io.open
    native_scan,native_list=os.scandir,os.listdir
    def observe(event, value, directory=None):
        if isinstance(value,int):
            path=Path(os.readlink('/proc/self/fd/'+str(value)))
        else:
            parent=Path.cwd() if directory is None else Path(os.readlink('/proc/self/fd/'+str(directory)))
            path=Path(os.path.abspath(parent/os.fsdecode(value)))
        if not path.is_relative_to(root):return
        logical=path.relative_to(root).as_posix()
        allowed=files if event=='open' else directories-{'.'}
        if logical not in allowed:raise ValueError('preflight_forbidden_access:'+logical)
        events.append([event,logical])
    def opening(name,flags,*args,**kwargs):
        observe('open',name,kwargs.get('dir_fd'))
        return native_open(name,flags,*args,**kwargs)
    def stream(native):
        def opening(name,*args,**kwargs):
            observe('open',name)
            return native(name,*args,**kwargs)
        return opening
    def scan(path='.'):
        observe('os.scandir',path)
        return native_scan(path)
    def listing(path='.'):
        observe('os.listdir',path)
        return native_list(path)
    # Transparent instrumentation forwards every allowed call to its original
    # native function. Descriptor-relative opens retain their real dir_fd.
    replacements = ((native_open, opening), (native_scan, scan), (native_list, listing))
    advertised = []
    # These sets identify function objects. Advertise the forwarding wrapper
    # iff the native function has the capability; never manufacture support.
    for name in ('supports_dir_fd', 'supports_fd', 'supports_follow_symlinks', 'supports_effective_ids'):
        capabilities = getattr(os, name, set())
        for native, wrapper in replacements:
            if native in capabilities:
                capabilities.add(wrapper)
                advertised.append((capabilities, wrapper))
    # On Python 3.10 Path.open uses an accessor captured at import. On
    # later versions it goes through the instrumented io.open exactly once.
    cached_path_opener = hasattr(Path, '_accessor')
    native_path_open = Path.open
    if cached_path_opener:
        Path.open = stream(native_path_open)
    os.open=opening;builtins.open=stream(native_builtin);io.open=stream(native_io)
    os.scandir=scan;os.listdir=listing
    try:
        yield
    finally:
        if cached_path_opener:
            Path.open = native_path_open
        os.open=native_open;builtins.open=native_builtin;io.open=native_io
        os.scandir=native_scan;os.listdir=native_list
        for capabilities, wrapper in advertised:
            capabilities.remove(wrapper)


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
    events = []
    with observe_accesses(root, events):
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        cpu, wall = time.process_time_ns(), time.monotonic_ns()
        try:
            prepared = prepare_invocation(invocation, cwd=root.parent)
        finally:
            elapsed_wall = time.monotonic_ns() - wall
            elapsed_cpu = time.process_time_ns() - cpu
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
