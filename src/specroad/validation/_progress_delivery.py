"""One parent writer with a bounded cadence independent of event volume."""
from threading import Event, Thread
from time import monotonic_ns, time_ns
from uuid import uuid4

from ._progress import Progress


class Delivery:
    def __init__(self, write, *, on_failure=None, clock=monotonic_ns, wall=time_ns):
        self.progress = Progress(clock)
        self.write = write
        self.on_failure = on_failure
        self.wall = wall
        self.run_id = str(uuid4())
        self.last = None
        self.stop = Event()
        self.thread = None
        self.closed = False
        self.failure = None

    def _record(self, state, exit_code, data):
        return dict(kind='validation-progress-v1', format_version='1.0.0', run_id=self.run_id,
                    state=state, heartbeat_unix_ns=self.wall(), exit_code=exit_code, **data)

    def _emit(self, state, exit_code=None):
        data = self.progress.snapshot()
        if exit_code == 0 and (data['active'] or data['active_jobs']):
            raise ValueError('unfinished validation work')
        elapsed = data['elapsed_ns']
        if state == 'running' and self.last is not None and elapsed - self.last < 1_000_000_000:
            return
        self.write(self._record(state, exit_code, data))
        self.last = elapsed

    def _failed(self, error, *, interrupted=False):
        # The independent status sink can still work after a stream failure.
        if self.on_failure is None:
            return
        interrupted = interrupted or isinstance(error, KeyboardInterrupt)
        state, code = ('interrupted', 130) if interrupted else ('failed', 5)
        try:
            self.on_failure(self._record(state, code, self.progress.snapshot()))
        except Exception:
            pass  # Keep the original error if both destinations failed.

    def _heartbeat(self):
        try:
            while not self.stop.wait(1):
                self._emit('running')
        except BaseException as error:
            self.failure = error

    def start(self):
        if self.thread is not None or self.closed:
            raise RuntimeError('progress already started')
        thread = Thread(target=self._heartbeat, name='specroad-validation-progress')
        try:
            self._emit('running')
            thread.start()
            self.thread = thread
            return self.progress
        except BaseException as error:
            self.stop.set()
            if thread.ident is not None:
                thread.join()
            self._failed(error)
            raise

    def finish(self, state, exit_code):
        if self.thread is None or self.closed:
            raise RuntimeError('progress is not running')
        self.closed = True
        self.stop.set()
        try:
            self.thread.join()
            if self.failure is not None and state != 'interrupted':
                raise self.failure
            delivered = ('succeeded', 'forced', 'partial')
            if (state not in (*delivered, 'failed', 'interrupted')
                    or (state in delivered) != (exit_code == 0)):
                raise ValueError('inconsistent final progress')
            self._emit(state, exit_code)
        except BaseException as error:
            self.thread.join()
            self._failed(error, interrupted=state == 'interrupted')
            raise
