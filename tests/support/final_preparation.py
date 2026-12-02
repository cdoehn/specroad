"""Tiny native profiling stores; synthetic observations, not resource evidence."""
import json

from dev.profiling.artifacts import capture
from dev.profiling.common import digest
from dev.profiling.store import Store


def profile(root, name='run', elapsed=100):
    root.mkdir()
    path = root/'build/profiles.sqlite3'
    raw = root/'raw'; raw.mkdir()
    node, tid = 'tests/test_example.py::test_example', 'test_example'
    settings = dict(platform={'implementation':'cpython','python':'3.14.4','system':'Linux','machine':'x86_64'},
        python='/synthetic/python', traced=True, profiler='cProfile per setup/call/teardown in the test worker thread',
        line_events='sys.monitoring for the test function on Python 3.12+', worker_limit=1,
        measurement_environment=dict(host_sha256='1'*64,kernel='synthetic-kernel',machine='x86_64',
            python_build=['synthetic','build'],python_sha256='2'*64,tracer_sha256='3'*64))
    with Store(path, root, create=True) as store:
        store.create_run(name, root, raw, settings)
        store.select(name, {node:tid}, {}, digest(name), digest({node:tid}), 1)
        store.begin_test(name,node,'gw0',1,1,0,10)
        for phase in ('setup','call','teardown'):
            before=dict(pid=1,tid=1,time_ns=10,monotonic_ns=10)
            after=dict(pid=1,tid=1,time_ns=10+elapsed,monotonic_ns=10+elapsed)
            store.phase(name,node,phase,before,after,{},root)
            store.phase_outcome(name,node,phase,'passed')
        store.end_test(name,node,10+3*elapsed)
        for kind in ('cprofile','strace','resources','metadata'):
            file=raw/kind
            file.write_bytes(json.dumps({'synthetic':True,'kind':kind}).encode())
            capture(store,name,raw,file,kind=kind,nodeid=node if kind == 'cprofile' else None)
        assert store.finish(name,'passed',0,outcomes={tid:'passed'}) == 'passed'
    return path,name
