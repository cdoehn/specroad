"""Atomic publication preserves a complete private file generation for readers."""
import errno
import os

import pytest

from dev.test_control.files import inspect_file, read_json
from dev.test_control.store import Owner, read_status, write


@pytest.fixture
def control_file(tmp_path):
    root = tmp_path / 'private'
    root.mkdir(mode=0o700)
    path = root / 'status.json'
    write(path, {'generation': 'old', 'values': [1, 2]})
    return path


def at_open(monkeypatch, path, action, *, before=False, repeat=False):
    native = os.open
    opened, events = [], []

    def opening(candidate, *args, **kwargs):
        selected = os.fspath(candidate) == os.fspath(path)
        trigger = selected and (repeat or not events)
        if trigger and before:
            events.append(True)
            action()
        fd = native(candidate, *args, **kwargs)
        if selected:
            opened.append(fd)
        if trigger and not before:
            events.append(True)
            action()
        return fd

    monkeypatch.setattr(os, 'open', opening)
    return opened, events


def at_read(monkeypatch, action):
    native = os.dup
    events = []

    def duplicate(fd):
        if not events:
            events.append(True)
            action()
        return native(fd)

    monkeypatch.setattr(os, 'dup', duplicate)
    return events


def assert_closed(opened):
    assert opened
    for fd in opened:
        with pytest.raises(OSError) as caught:
            os.fstat(fd)
        assert caught.value.errno == errno.EBADF


@pytest.mark.parametrize('moment', ['before_open', 'after_open', 'during_read'])
def test_atomic_replacement_reads_one_complete_generation(control_file, monkeypatch, moment):
    path = control_file
    old = {'generation': 'old', 'values': [1, 2]}
    new = {'generation': 'new', 'values': [3, 4, 5]}
    publish = lambda: write(path, new)
    if moment == 'during_read':
        events = at_read(monkeypatch, publish)
        opened = None
    else:
        opened, events = at_open(monkeypatch, path, publish, before=moment == 'before_open')
    assert read_json(path) == (new if moment == 'before_open' else old)
    assert events == [True]
    if opened is not None:
        assert_closed(opened)
    assert read_json(path) == new


@pytest.mark.parametrize('consumer', ['status', 'request'])
def test_native_readers_accept_replacement_before_first_descriptor_check(tmp_path, monkeypatch, consumer):
    owner = Owner(tmp_path / 'apply', {'host': 2}, {'host': 2}, home=tmp_path / 'state')
    try:
        if consumer == 'status':
            path = owner.root / 'status.json'
            publish = lambda: owner.publish({'host': {'active': 1}})
        else:
            path = owner.root / 'request.json'
            publish = lambda: write(path, dict(version=1, run=owner.run, workers={'host': 1}))
        opened, events = at_open(monkeypatch, path, publish)
        if consumer == 'status':
            value = read_status(owner.repository, home=tmp_path / 'state')
            assert value['active'] and value['run'] == owner.run and value['hosts'] == {}
            assert read_status(owner.repository, home=tmp_path / 'state')['hosts'] == {'host': {'active': 1}}
        else:
            assert owner.refresh() == {'host': 2}
            assert owner.refresh() == {'host': 1}
        assert events == [True]
        assert_closed(opened)
    finally:
        owner.close()


@pytest.mark.parametrize('moment', ['initial', 'before_open'])
@pytest.mark.parametrize('fault', ['symlink', 'hardlink', 'public', 'directory', 'fifo'])
def test_unsafe_named_files_are_rejected_without_reading(control_file, monkeypatch, moment, fault):
    path = control_file

    def corrupt():
        if fault == 'hardlink':
            os.link(path, path.parent / 'alias')
        elif fault == 'public':
            path.chmod(0o644)
        else:
            path.unlink()
            if fault == 'symlink':
                target = path.parent / 'other.json'
                write(target, {'untrusted': True})
                path.symlink_to(target)
            elif fault == 'directory':
                path.mkdir(mode=0o700)
            else:
                os.mkfifo(path, mode=0o600)

    if moment == 'initial':
        corrupt()
        opened = None
    else:
        opened, events = at_open(monkeypatch, path, corrupt, before=True)
    with pytest.raises((ValueError, OSError)):
        read_json(path)
    if opened:
        assert_closed(opened)


@pytest.mark.parametrize('moment', ['after_open', 'during_read'])
@pytest.mark.parametrize('fault', ['hardlink', 'public', 'owner'])
def test_open_generation_retains_permissions_owner_and_hardlink_checks(control_file, monkeypatch, moment, fault):
    path = control_file
    uid = os.getuid()

    def corrupt():
        if fault == 'hardlink':
            os.link(path, path.parent / 'alias')
        elif fault == 'public':
            path.chmod(0o644)
        else:
            monkeypatch.setattr(os, 'getuid', lambda: uid + 1)

    if moment == 'after_open':
        opened, events = at_open(monkeypatch, path, corrupt)
    else:
        events = at_read(monkeypatch, corrupt)
        opened = None
    with pytest.raises(ValueError):
        read_json(path)
    assert events == [True]
    if opened is not None:
        assert_closed(opened)


@pytest.mark.parametrize('resize', [False, True])
def test_in_place_content_change_remains_invalid(control_file, monkeypatch, resize):
    path = control_file
    original = path.read_bytes()
    modified = original.replace(b'old', b'new') + (b' ' if resize else b'')
    info = path.stat()

    def mutate():
        path.write_bytes(modified)
        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns + 1_000_000))

    events = at_read(monkeypatch, mutate)
    with pytest.raises(ValueError):
        read_json(path)
    assert events == [True]


def test_unlinked_owner_lock_does_not_gain_generation_exception(control_file):
    fd = os.open(control_file, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        control_file.unlink()
        with pytest.raises(ValueError):
            inspect_file(os.fstat(fd))
    finally:
        os.close(fd)


@pytest.mark.parametrize('extra', [0, -1])
def test_descriptor_generation_retains_exact_size_limit(control_file, extra):
    limit = control_file.stat().st_size + extra
    if extra:
        with pytest.raises(ValueError):
            read_json(control_file, max_bytes=limit)
    else:
        assert read_json(control_file, max_bytes=limit) == {'generation': 'old', 'values': [1, 2]}


def test_unverifiable_continuous_replacement_is_bounded_and_closes_descriptors(control_file, monkeypatch):
    path = control_file
    opened, events = at_open(monkeypatch, path, lambda: write(path, {'generation': 'new'}),
                             before=True, repeat=True)
    with pytest.raises(ValueError):
        read_json(path)
    assert 1 < len(events) <= 32
    assert_closed(opened)


@pytest.mark.parametrize('replacement', ['private', 'public', 'hardlink', 'symlink'])
def test_unlinked_lstat_generation_retries_and_checks_the_new_name(control_file, monkeypatch, replacement):
    from pathlib import Path
    path = control_file
    native = Path.lstat
    events = []

    def observed(candidate, *args, **kwargs):
        if candidate == path and not events:
            events.append(True)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                write(path, {'generation': 'new'})
                if replacement == 'public':
                    path.chmod(0o644)
                elif replacement == 'hardlink':
                    os.link(path, path.parent/'alias')
                elif replacement == 'symlink':
                    other = path.parent/'other.json'
                    path.rename(other)
                    path.symlink_to(other)
                stale = os.fstat(fd)
                assert stale.st_nlink == 0
                return stale
            finally:
                os.close(fd)
        return native(candidate, *args, **kwargs)

    monkeypatch.setattr(Path, 'lstat', observed)
    if replacement == 'private':
        assert read_json(path) == {'generation': 'new'}
    else:
        with pytest.raises((ValueError, OSError)):
            read_json(path)
    assert events == [True]
