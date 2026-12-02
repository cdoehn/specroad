"""A single native process observation, independent of fixture orchestration."""
import os
from pathlib import Path
import subprocess
import threading
import time
from analyzer_benchmark.records import time_values
from .files import regular, encoded, inventory, write

def observe_command(command, directory, environment, *, cwd=None):
    """One actual child, complete outputs, no timeout or automatic retry."""
    directory = Path(directory)
    from .platform import sample, window_reasons
    samples = [sample()]
    monitor_errors = []
    start = time.monotonic_ns()
    with (directory/'stdout').open('xb') as stdout, (directory/'stderr').open('xb') as stderr:
        with subprocess.Popen(['/usr/bin/time','-v','-o',str(directory/'time.txt'),*command],
                env=environment, cwd=cwd, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr) as result:
            finished = threading.Event()
            def observe():
                try:
                    while not finished.wait(0.05):
                        samples.append(sample())
                except (OSError,ValueError,TypeError) as error:
                    monitor_errors.append(type(error).__name__)
            monitor = threading.Thread(target=observe)
            monitor.start()
            try:
                child, code = result.pid, result.wait()
                elapsed = time.monotonic_ns()-start
            finally:
                finished.set()
                monitor.join()
    samples.append(sample())
    metrics = time_values(regular(directory/'time.txt'))
    reasons = sorted({reason for before,after in zip(samples,samples[1:])
                      for reason in window_reasons(before,after,os.getpid(),child)})
    if monitor_errors: reasons.append('incomplete_environment_observation')
    if metrics['exit_status'] != code: reasons.append('inconsistent_process_exit')
    write(directory,'environment-samples.json',encoded(samples))
    return dict(observer_pid=os.getpid(), measured_pid=child, exit_code=code, wall_ns=elapsed, invalid_window_reasons=reasons,
        cpu_seconds=metrics['user_seconds']+metrics['system_seconds'],
        maxrss_bytes=metrics['maxrss_bytes'], files=inventory(directory))
