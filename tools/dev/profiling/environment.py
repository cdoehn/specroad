"""Local measurement provenance, stored only in explicit profiling runs."""
from hashlib import sha256
from pathlib import Path
import platform
import sys


def measurement_environment(trace):
    machine = Path('/etc/machine-id').read_bytes().strip()
    if not machine:
        raise ValueError('A recorded host identity is required for profiling comparisons')
    return dict(host_sha256=sha256(machine).hexdigest(), kernel=platform.release(),
        machine=platform.machine(), python_build=list(platform.python_build()),
        python_sha256=sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        tracer_sha256=sha256(Path(trace).resolve().read_bytes()).hexdigest())
