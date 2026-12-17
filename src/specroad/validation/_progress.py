"""Parent-owned observables outside validation reports and model bindings."""
from dataclasses import dataclass
from threading import Lock

SECOND_NS = 1_000_000_000


@dataclass
class Phase:
    total: int | None
    started: int
    confirmed: int = 0
    samples: int = 0
    advanced: int | None = None

    def confirm(self, count, clock):
        if (type(count) is not int or count < self.confirmed
                or self.total is not None and count > self.total):
            raise ValueError('invalid validation progress')
        if count > self.confirmed:
            self.advanced = clock()
            self.confirmed = count
            self.samples += 1

    def snapshot(self, name):
        count, total = self.confirmed, self.total
        row = dict(phase=name, done=count, total=total)
        if not total:
            return row
        row['percent'] = count * 100 // total
        # A heartbeat is not a sample. Use the last real advance.
        if self.samples >= 3 and count < total:
            elapsed = self.advanced - self.started
            if elapsed >= SECOND_NS:
                row['estimated_remaining_ns'] = elapsed * (total - count) // count
        return row


def _latest(last, current):
    if last is None:
        return current
    return last if current is None else max(last, current)


class Progress:
    """Reduce admitted absolute counters. Untrusted worker output has no effect."""

    def __init__(self, clock):
        self.clock = clock
        self.started = clock()
        self.last_completed = None
        self.active = {}
        self.finished = {}
        self.jobs = set()
        self.lock = Lock()

    def job(self, key, *, running):
        with self.lock:
            if running:
                self.jobs.add(key)
            else:
                self.jobs.remove(key)

    def boundary(self, event):
        """Consume the existing phase records including discarded speculation."""
        with self.lock:
            self._apply(event)

    def _apply(self, event):
        name = event['phase']
        if event['event'] == 'start':
            if name in self.active or name in self.finished:
                raise ValueError('duplicate validation phase')
            # The requested job count says nothing about actual active children.
            self.active[name] = Phase(event['total'], started=self.clock())
        elif event['event'] == 'end':
            phase = self.active[name]
            if event.get('fallback') == 'discarded':
                # An interrupted serial phase may have confirmed a prefix.
                # It must never enter the map of completed phases.
                if event['done']:
                    raise ValueError('discarded phase cannot claim completion')
                del self.active[name]
                return
            if phase.total is not None and event['done'] != phase.total:
                raise ValueError('unfinished phase')
            phase.confirm(event['done'], self.clock)
            self.last_completed = _latest(self.last_completed, phase.advanced)
            self.finished[name] = phase.confirmed
            del self.active[name]
        else:
            raise ValueError('unexpected phase event')

    def confirm(self, name, count):
        with self.lock:
            self.active[name].confirm(count, self.clock)

    def snapshot(self):
        with self.lock:
            return self._snapshot(self.clock())

    def _snapshot(self, now):
        phases = []
        last = self.last_completed
        for name, phase in self.active.items():
            last = _latest(last, phase.advanced)
            phases.append(phase.snapshot(name))
        return dict(elapsed_ns=now - self.started, active_jobs=len(self.jobs),
                    last_progress_ns=None if last is None else last - self.started,
                    active=phases, completed=dict(self.finished))
