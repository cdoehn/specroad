"""Build a real format-5 Result from independently recorded Git layers inside Apply."""
import json
from pathlib import Path
import subprocess

from support.transport_outbound import child, register
from support.transport_runtime import FIXTURE, RUNTIME_FIXTURE


def current_dirty_result(root):
    root.mkdir()
    repo = root / 'repo'
    repo.mkdir()
    expected = json.loads((FIXTURE / 'expected.json').read_bytes())

    def populate(layer):
        for name, blob in expected[layer].items():
            file = repo / name
            file.write_bytes(bytes.fromhex(blob['content_hex']))
            file.chmod(int(blob['mode'], 8) & 0o777)

    populate('base')
    register(root, repo)
    for name in expected['base'].keys() - expected['index'].keys():
        (repo / name).unlink()
    populate('index')
    paths = sorted(expected['base'].keys() | expected['index'].keys())
    subprocess.run(['git', '-C', str(repo), 'add', '-A', '--', *paths], check=True)
    for name in expected['index'].keys() - expected['worktree'].keys():
        (repo / name).unlink()
    populate('worktree')
    populate('untracked')
    provider = RUNTIME_FIXTURE / 'patchharbor-2.0.1.pyz'
    body = ('import json\nfrom pathlib import Path\n'
            + 'sys.path.insert(0, ' + repr(str(provider)) + ')\n'
            + 'from patchharbor import api\n'
            + 'result = api.bundle(Path.cwd()/"repo", output_directory=Path.cwd()/"exchange")\n'
            + 'print(json.dumps(str(result.path)))')
    return Path(child(root, body))
