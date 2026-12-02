"""Explicit child-only CPU/address-space ceiling; never changes the test host.

An address-space ceiling is stricter than a same-sized process RSS allowance,
but is NOT evidence that the whole host has 512 MiB RAM. Keep the distinction
in every record. No CPU/wall timeout, retry, cgroup mutation or privileged setup.
"""
import json
import os
from pathlib import Path
import resource
import sys

MIB = 1024**2


def constrain(proof):
    available = sorted(os.sched_getaffinity(0))
    if not available:
        raise ValueError('available_cpu_required')
    os.sched_setaffinity(0, {available[0]})
    _, hard = resource.getrlimit(resource.RLIMIT_AS)
    ceiling = 512*MIB
    if hard != resource.RLIM_INFINITY and hard < ceiling:
        raise ValueError('insufficient_address_space_ceiling')
    resource.setrlimit(resource.RLIMIT_AS, (ceiling, ceiling))
    current = dict(format_version=1, cpu_affinity=sorted(os.sched_getaffinity(0)),
        address_space_limit_bytes=list(resource.getrlimit(resource.RLIMIT_AS)),
        method='sched_setaffinity_and_RLIMIT_AS', scope='child_process_and_descendants',
        host_memory_limit_verified=False, wall_timeout=None)
    with Path(proof).open('x') as out:
        json.dump(current, out, sort_keys=True)
        out.flush(); os.fsync(out.fileno())


if __name__ == '__main__':
    constrain(sys.argv[1])
    os.execv(sys.argv[2], sys.argv[2:])
