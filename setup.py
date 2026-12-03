"""Extend the project's PEP 517 build with the portable Core and verified transport assets."""
from pathlib import Path
import stat
import sys

from setuptools import setup
from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_py import build_py

sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from wheel_distribution import prepare_wheel_payload


class WheelModules(build_py):
    def run(self):
        super().run()
        prepare_wheel_payload(Path(self.build_lib) / 'specroad')


class CoreWheel(bdist_wheel):
    def write_wheelfile(self, wheelfile_base, **kwargs):
        super().write_wheelfile(wheelfile_base, **kwargs)
        # All Core wheel members are data. Installers create the console script.
        for path in Path(self.bdist_dir).rglob('*'):
            mode = path.lstat()
            if stat.S_ISDIR(mode.st_mode):
                continue
            if not stat.S_ISREG(mode.st_mode) or mode.st_nlink != 1:
                raise ValueError(f'Unexpected file in wheel staging: {path}')
            path.chmod(0o644)


setup(cmdclass={'build_py': WheelModules, 'bdist_wheel': CoreWheel})
