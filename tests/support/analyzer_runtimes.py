"""Immutable original offline package installations for adapter integration tests."""
import pytest

from language_packaging.build import build_language
from language_packaging.runtime_matrix import load_runtime_matrix
from language_packaging.verify import install_verified, verify_package
from support.portable import ROOT


def install_runtime(root, matrix, minor):
    """Install verified original bytes in an owned directory for this ABI."""
    archive = root / 'addon.zip'
    build_language(ROOT / 'src', matrix['wheelhouse'], minor, archive)
    manifest, files, _ = verify_package(archive)
    site = root / 'site'
    install_verified(site, manifest, files)
    return site, matrix['interpreters'][minor], manifest


@pytest.fixture(scope='module')
def runtime_factory(tmp_path_factory):
    """Reuse only immutable installations; each case owns its request/project."""
    matrix = load_runtime_matrix()
    installations = {}

    def obtain(minor='3.14'):
        if minor not in installations:
            root = tmp_path_factory.mktemp('acceptance-' + minor)
            installations[minor] = install_runtime(root, matrix, minor)
        return installations[minor]

    return obtain
