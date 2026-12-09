"""The write-attempt oracle distinguishes permitted process IPC from files."""
import builtins
import errno
import io
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from support.read_only import inventory, no_write_attempts


@pytest.mark.parametrize('text', [False, True])
def test_allowed_real_process_roundtrips_stdin_without_filesystem_changes(tmp_path, text):
    payload = 'complete worker input' if text else b'complete\x00worker\xffinput'
    before = inventory(tmp_path)
    with no_write_attempts(allow_subprocess=True) as attempts:
        result = subprocess.run(
            [sys.executable, '-I', '-S', '-B', '-c',
             'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'],
            input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=tmp_path, text=text, check=True, timeout=30)
        closed_input = subprocess.run(
            [sys.executable, '-I', '-S', '-B', '-c',
             'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=tmp_path, text=text, check=True, timeout=30)
    assert result.stdout == payload and not result.stderr
    assert closed_input.stdout == ('' if text else b'') and not closed_input.stderr
    assert attempts == [] and inventory(tmp_path) == before


@pytest.mark.parametrize('opener', ['builtins', 'io'], ids=['open0', 'open1'])
@pytest.mark.parametrize('descriptor', [False, True])
def test_allowed_process_flag_still_rejects_file_paths_and_regular_descriptors(
        tmp_path, opener, descriptor):
    target = tmp_path/'original'
    target.write_bytes(b'unchanged')
    with target.open('r+b') as stream:
        before = inventory(tmp_path)
        with pytest.raises(AssertionError):
            with no_write_attempts(allow_subprocess=True) as attempts:
                # Resolve after the guard installs its wrappers; a callable
                # captured during collection would bypass the write oracle.
                active_opener = builtins.open if opener == 'builtins' else io.open
                try:
                    with active_opener(stream.fileno() if descriptor else target, 'wb',
                                       **({'closefd': False} if descriptor else {})) as output:
                        output.write(b'forbidden')
                except AssertionError:
                    pass
        assert len(attempts) == 1 and inventory(tmp_path) == before


@pytest.mark.parametrize('operation', ['create', 'mkdir', 'unlink', 'replace', 'socket'])
def test_process_permission_does_not_enable_filesystem_or_network_operations(tmp_path, operation):
    target = tmp_path/'original'
    target.write_bytes(b'unchanged')
    before = inventory(tmp_path)
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            try:
                if operation == 'create':
                    descriptor = os.open(tmp_path/'new', os.O_WRONLY | os.O_CREAT, 0o600)
                    os.close(descriptor)
                elif operation == 'mkdir':
                    os.mkdir(tmp_path/'new')
                elif operation == 'unlink':
                    os.unlink(target)
                elif operation == 'replace':
                    os.replace(target, tmp_path/'new')
                else:
                    socket.socket().close()
            except AssertionError:
                pass
    assert len(attempts) == 1 and inventory(tmp_path) == before


def test_default_guard_still_forbids_process_creation():
    with pytest.raises(AssertionError):
        with no_write_attempts() as attempts:
            try:
                subprocess.run([sys.executable, '-I', '-S', '-B', '-c', 'pass'],
                               check=True, timeout=30)
            except AssertionError:
                pass
    assert len(attempts) == 1


def test_default_guard_does_not_enable_pipe_writes():
    read_fd, write_fd = os.pipe()
    try:
        with pytest.raises(AssertionError):
            with no_write_attempts() as attempts:
                try:
                    with io.open(write_fd, 'wb', closefd=False) as stream:
                        stream.write(b'forbidden')
                except AssertionError:
                    pass
        assert len(attempts) == 1
    finally:
        os.close(read_fd)
        os.close(write_fd)


@pytest.mark.parametrize('descriptor', [-1, 1 << 100])
def test_invalid_descriptor_is_not_treated_as_an_allowed_pipe(descriptor):
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            try:
                io.open(descriptor, 'wb')
            except AssertionError:
                pass
    assert len(attempts) == 1


def test_write_swallowed_after_successful_worker_is_still_reported(tmp_path):
    before = inventory(tmp_path)
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            result = subprocess.run(
                [sys.executable, '-I', '-S', '-B', '-c',
                 'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'],
                input=b'worker', stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=tmp_path, check=True, timeout=30)
            assert result.stdout == b'worker' and not result.stderr
            try:
                (tmp_path/'forbidden').write_bytes(b'bad')
            except AssertionError:
                pass
    assert len(attempts) == 1 and inventory(tmp_path) == before


def test_guard_intercepts_the_path_opener_even_if_it_cached_io_open(tmp_path, monkeypatch):
    target = tmp_path / 'forbidden'
    cached = io.open

    def open_path(path, *args, **kwargs):
        return cached(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'open', open_path)
    with pytest.raises(AssertionError, match='swallowed'):
        with no_write_attempts() as attempts:
            with pytest.raises(AssertionError, match='Unexpected write'):
                with target.open('wb') as stream:
                    stream.write(b'forbidden')
    assert len(attempts) == 1 and not target.exists()
    assert Path.open is open_path


def test_null_device_write_open_requires_process_permission():
    with pytest.raises(AssertionError):
        with no_write_attempts() as attempts:
            descriptor = os.open(os.devnull, os.O_RDWR)
            os.close(descriptor)
    assert len(attempts) == 1


@pytest.mark.parametrize('flags', [os.O_WRONLY, os.O_RDWR | os.O_CREAT,
                                  os.O_RDWR | os.O_TRUNC, os.O_RDWR | os.O_APPEND],
                         ids=['write-only', 'create', 'truncate', 'append'])
def test_null_device_rejects_other_write_flags(flags):
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            descriptor = os.open(os.devnull, flags)
            os.close(descriptor)
    assert len(attempts) == 1


def test_process_permission_rejects_regular_os_write_open(tmp_path):
    target = tmp_path/'original'
    target.write_bytes(b'unchanged')
    before = inventory(tmp_path)
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            descriptor = os.open(str(target), os.O_RDWR)
            os.close(descriptor)
    assert len(attempts) == 1 and inventory(tmp_path) == before


def test_process_permission_rejects_substituted_devnull_path(tmp_path, monkeypatch):
    target = tmp_path/'original'
    target.write_bytes(b'unchanged')
    before = inventory(tmp_path)
    monkeypatch.setattr(os, 'devnull', str(target))
    with pytest.raises(AssertionError):
        with no_write_attempts(allow_subprocess=True) as attempts:
            descriptor = os.open(os.devnull, os.O_RDWR)
            os.close(descriptor)
    assert len(attempts) == 1 and inventory(tmp_path) == before


@pytest.mark.parametrize('kind', ['regular', 'symlink'])
def test_null_device_rejects_replaced_path_before_open(tmp_path, monkeypatch, kind):
    target = tmp_path/'replacement'
    if kind == 'regular':
        target.write_bytes(b'unchanged')
    else:
        target.symlink_to(os.devnull)
    replacement = target.lstat()
    before = inventory(tmp_path)
    native_stat, native_open = os.stat, os.open
    opened = []

    def stat_path(file, *args, **kwargs):
        return replacement if file == os.devnull else native_stat(file, *args, **kwargs)

    def open_path(file, flags, *args, **kwargs):
        opened.append(file)
        return native_open(file, flags, *args, **kwargs)

    with monkeypatch.context() as changed:
        changed.setattr(os, 'stat', stat_path)
        changed.setattr(os, 'open', open_path)
        with pytest.raises(AssertionError):
            with no_write_attempts(allow_subprocess=True) as attempts:
                descriptor = os.open(os.devnull, os.O_RDWR)
                os.close(descriptor)
    assert opened == [] and len(attempts) == 1 and inventory(tmp_path) == before


@pytest.mark.parametrize('failure', ['substituted-descriptor', 'fstat-error'])
def test_null_device_closes_unverified_descriptor(tmp_path, monkeypatch, failure):
    target = tmp_path/'original'
    target.write_bytes(b'unchanged')
    before = inventory(tmp_path)
    native_open, native_fstat = os.open, os.fstat
    opened = []

    def open_path(file, flags, *args, **kwargs):
        assert file == os.devnull and flags == os.O_RDWR and not args and not kwargs
        descriptor = native_open(target, flags)
        opened.append(descriptor)
        return descriptor

    def descriptor_stat(descriptor):
        if failure == 'fstat-error' and descriptor in opened:
            raise OSError(errno.EIO, 'device descriptor unavailable')
        return native_fstat(descriptor)

    try:
        with monkeypatch.context() as changed:
            changed.setattr(os, 'open', open_path)
            changed.setattr(os, 'fstat', descriptor_stat)
            with pytest.raises(OSError if failure == 'fstat-error' else AssertionError) as error:
                with no_write_attempts(allow_subprocess=True) as attempts:
                    descriptor = os.open(os.devnull, os.O_RDWR)
                    os.close(descriptor)
        assert len(opened) == 1
        assert len(attempts) == (0 if failure == 'fstat-error' else 1)
        if failure == 'fstat-error':
            assert error.value.errno == errno.EIO
        with pytest.raises(OSError) as closed:
            native_fstat(opened[0])
        assert closed.value.errno == errno.EBADF and inventory(tmp_path) == before
    finally:
        for descriptor in opened:
            try:
                os.close(descriptor)
            except OSError as error:
                assert error.errno == errno.EBADF
