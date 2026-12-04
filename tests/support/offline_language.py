"""Run the entire acceptance, including every native child, in an offline process."""
import json
import os
import subprocess
import sys

from .network_isolation import NETWORK_ISOLATION


ACCEPTANCE = NETWORK_ISOLATION + """
import json
from pathlib import Path
inputs = json.load(sys.stdin)
root = Path(inputs['root'])
sys.path[:0] = [str(root), str(root / 'tools'), str(root / 'src')]
from language_packaging.acceptance import evaluate_package
manifest, _, receipt = evaluate_package(root, Path(inputs['output']), Path(inputs['package']),
                                       inputs['minor'], inputs['interpreter'], inputs['core'])
print(json.dumps({'manifest': manifest, 'package_sha256': receipt['package_sha256'],
                  'network_isolation': network_isolation}))
"""


def offline_edition(root, output, package, minor, interpreter, core):
    inputs = dict(root=str(root), output=str(output), package=str(package), minor=minor,
                  interpreter=interpreter, core=core)
    run = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', ACCEPTANCE],
                         input=json.dumps(inputs).encode(), cwd=output.parent, capture_output=True,
                         env={'PATH': os.defpath, 'LANG': 'C.UTF-8', 'OPENBLAS_NUM_THREADS': '1',
                              'OMP_NUM_THREADS': '1'})
    assert run.returncode == 0, run.stderr.decode(errors='replace')
    info = json.loads(run.stdout)
    receipt = json.loads((output / 'offline-package.json').read_bytes())
    assert info['package_sha256'] == receipt['package_sha256']
    assert info['network_isolation']['nonprivileged'] and info['network_isolation']['no_new_privs']
    return info['manifest'], json.loads((output / 'outcome.json').read_bytes()), receipt, info['network_isolation']
