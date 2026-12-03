"""Extend the project's PEP 517 build with the portable Core and verified transport assets."""
from pathlib import Path
import sys

from setuptools import setup

sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from wheel_distribution import WheelModules

setup(cmdclass={'build_py': WheelModules})
