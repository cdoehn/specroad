"""Only the invoking parent owns a listener. Workers never publish results."""
from contextlib import contextmanager
from contextvars import ContextVar

_observer = ContextVar('validation_activity', default=None)


@contextmanager
def observe(listener):
    token = _observer.set(listener)
    try:
        yield
    finally:
        _observer.reset(token)


def current():
    return _observer.get()


def track_jobs(check):
    """Count running partition callbacks, never queued or abandoned futures."""
    observer = current()
    if observer is None:
        return check

    def counted(index):
        job = object()
        observer.job(job, running=True)
        try:
            return check(index)
        finally:
            observer.job(job, running=False)
    return counted


@contextmanager
def phase(name, total=None):
    """Record a completed boundary only after the parent has accepted it."""
    listener = current()
    if listener is None:
        yield
        return
    listener.boundary(dict(phase=name, total=total, event='start'))
    try:
        yield
    except BaseException:
        listener.boundary(dict(phase=name, done=0, event='end', fallback='discarded'))
        raise
    else:
        listener.boundary(dict(phase=name, done=1 if total is None else total, event='end'))


def cache_boundary(event):
    listener = current()
    if listener is not None:
        listener.boundary(event)


def confirmed_items(name, items, *, offset=0):
    """Credit a serial item after its entire body has returned to the parent."""
    listener = current()
    if listener is None:
        return items
    if offset:
        listener.confirm(name, offset)

    def counted():
        for number, item in enumerate(items, offset + 1):
            yield item
            listener.confirm(name, number)
    return counted()


def units(name, items):
    """A phase measured in complete input units, never in elapsed seconds."""
    if current() is None:
        return items

    def counted():
        with phase(name, len(items)):
            yield from confirmed_items(name, items)
    return counted()
