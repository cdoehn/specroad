"""Parent-owned observables outside validation reports and model bindings."""
from dataclasses import dataclass
from threading import Lock


@dataclass
class Phase:
    total: int | None
    confirmed: int = 0
    samples: int = 0
    started: int = 0
    advanced: int | None = None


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
            self._confirm(name, event['done'])
            if phase.advanced is not None:
                if self.last_completed is None or self.last_completed < phase.advanced:
                    self.last_completed = phase.advanced
            self.finished[name] = phase.confirmed
            del self.active[name]
        else:
            raise ValueError('unexpected phase event')

    def confirm(self, name, count):
        with self.lock:
            self._confirm(name, count)

    def _confirm(self, name, count):
        phase = self.active[name]
        if (type(count) is not int or count < phase.confirmed
                or phase.total is not None and count > phase.total):
            raise ValueError('invalid validation progress')
        if count > phase.confirmed:
            phase.advanced = self.clock()
            phase.confirmed = count
            phase.samples += 1

    def snapshot(self):
        with self.lock:
            return self._snapshot(self.clock())

    def _snapshot(self, now):
        phases = []
        last = self.last_completed
        for name, phase in self.active.items():
            if phase.advanced is not None and (last is None or last < phase.advanced):
                last = phase.advanced
            count, total = phase.confirmed, phase.total
            row = dict(phase=name, done=count, total=total)
            if total:
                row['percent'] = count * 100 // total
                # A heartbeat is not a sample. Idle time alone cannot
                # establish a rate or change an existing estimate.
                if phase.samples >= 3 and count < total:
                    elapsed = phase.advanced - phase.started
                    if elapsed >= 1_000_000_000:
                        row['estimated_remaining_ns'] = elapsed * (total - count) // count
            phases.append(row)
        return dict(elapsed_ns=now - self.started, active_jobs=len(self.jobs),
                    last_progress_ns=None if last is None else last - self.started,
                    active=phases, completed=dict(self.finished))
