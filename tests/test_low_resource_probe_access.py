"""Transparent native access observation, including descriptor capabilities."""
import builtins
import io
import os

import pytest
from dev.final_preparation.preflight_probe import observe_accesses


@pytest.mark.parametrize('denied', [False, True])
def test_probe_forwards_native_descriptors_and_restores_capabilities(tmp_path, denied):
    root = tmp_path/'project'; root.mkdir()
    (root/'specroad.json').write_bytes(b'configuration')
    (root/'.specroad').mkdir()
    (root/'.specroad/hidden').write_bytes(b'never read')
    originals = (os.open, os.scandir, os.listdir, builtins.open, io.open)
    names = ('supports_dir_fd', 'supports_fd', 'supports_follow_symlinks', 'supports_effective_ids')
    capabilities = {name: set(getattr(os, name, ())) for name in names}
    events = []
    def observed():
        with observe_accesses(root, events):
            for native, wrapper in zip(originals[:3], (os.open, os.scandir, os.listdir)):
                for name in names:
                    assert (wrapper in getattr(os, name, ())) == (native in capabilities[name])
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                descriptor = os.open('specroad.json', os.O_RDONLY, dir_fd=directory)
                with os.fdopen(descriptor, 'rb') as stream:
                    assert stream.read() == b'configuration'
            finally:
                os.close(directory)
            directory = os.open(root/'.specroad', os.O_RDONLY | os.O_DIRECTORY)
            try:
                with os.scandir(directory) as entries:
                    assert [e.name for e in entries] == ['hidden']
                assert os.listdir(directory) == ['hidden']
            finally:
                os.close(directory)
            assert (root/'specroad.json').read_bytes() == b'configuration'
            if denied:
                (root/'.specroad/hidden').read_bytes()
    if denied:
        with pytest.raises(ValueError, match='preflight_forbidden_access'):
            observed()
    else:
        observed()
    assert (os.open, os.scandir, os.listdir, builtins.open, io.open) == originals
    assert {name: set(getattr(os, name, ())) for name in names} == capabilities
    assert ['open', 'specroad.json'] in events
    assert ['os.scandir', '.specroad'] in events and ['os.listdir', '.specroad'] in events
    assert not any(path.endswith('hidden') for _, path in events)


def test_probe_does_not_invent_missing_native_dir_fd_support(tmp_path, monkeypatch):
    native = os.open
    unsupported = os.supports_dir_fd - {native}
    monkeypatch.setattr(os, 'supports_dir_fd', unsupported)
    with observe_accesses(tmp_path, []):
        assert os.open is not native and os.open not in os.supports_dir_fd
    assert os.open is native and os.supports_dir_fd == unsupported
