"""Publish and verify the two existing release runtimes as one chatbot download."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from specroad.transport._contract import ARTIFACT_FILENAME
from wheel_distribution import ASSETS
from .archive import archive_bytes

FILENAME = 'specroad-chatbot.zip'
ROOT = Path(__file__).resolve().parents[2]


def members(assets, version):
    guide = f"""# Start SpecRoad {version} in a chatbot

Use a fresh Linux x86_64 workspace with CPython 3.10–3.14 and file execution.
Unzip this download, open a terminal in the extracted folder and run:

```sh
python3 specroad.pyz version
python3 {ARTIFACT_FILENAME} --help
```

Record the version actually printed. These two programs run directly with Python.
For a new specification, run `python3 specroad.pyz init my-project`, then
`python3 specroad.pyz validate --project my-project`. For an existing project,
ask for its separate outbound.zip and independently supplied hashes before editing.
Use the included `{ARTIFACT_FILENAME}` and the matching external SHA-256.
The outbound contains a State capture. Keep it intact for the return task.
If the sender used an older runtime, ask them to export again with this release.
The tools archive contains no user project.

[Open, edit and return an existing project](https://github.com/cdoehn/specroad#chatbot-round-trip)
"""
    notices = ROOT / 'src/specroad'
    return {'specroad.pyz': (assets / 'specroad.pyz').read_bytes(),
            ARTIFACT_FILENAME: (assets / ARTIFACT_FILENAME).read_bytes(),
            'project-diff.py': (ROOT / 'tools/chatbot_project_diff.py').read_bytes(),
            'START-HERE.md': guide.encode('utf-8'), 'SpecRoad-LICENSE': (notices / 'LICENSE').read_bytes(),
            'NOTICE.txt': (notices / 'NOTICE.txt').read_bytes(), 'IANA-CC0.txt': (notices / 'IANA-CC0.txt').read_bytes(),
            'Corpus-LICENSE': (ROOT / 'reviews/licenses/language-corpus-MIT.txt').read_bytes(),
            'PatchHarbor-LICENSE': (ASSETS / 'LICENSE').read_bytes()}


def build_chatbot(assets, version):
    with (assets / FILENAME).open('xb') as output:
        output.write(archive_bytes(members(assets, version)))


def verify_chatbot(assets, version):
    expected = members(assets, version)
    with ZipFile(assets / FILENAME) as archive:
        if sorted(archive.namelist()) != sorted(expected):
            raise ValueError('Chatbot download has missing, extra or duplicate members')
        for name, raw in expected.items():
            if archive.getinfo(name).file_size != len(raw) or archive.read(name) != raw:
                raise ValueError(f'Chatbot download differs from release member: {name}')


def smoke_chatbot(assets, version):
    """Run the exact archived executables without installed packages or user paths."""
    with tempfile.TemporaryDirectory() as folder, ZipFile(assets / FILENAME) as archive:
        work = Path(folder)
        for name in ('specroad.pyz', ARTIFACT_FILENAME):
            (work / name).write_bytes(archive.read(name))
        def run(*args):
            return subprocess.run([sys.executable, '-ISB', *args], cwd=work,
                                  check=True, capture_output=True).stdout
        if json.loads(run('specroad.pyz', 'version', '--format', 'json'))['result']['program_version'] != version:
            raise ValueError('Chatbot SpecRoad version differs from the tag')
        if not run(ARTIFACT_FILENAME, '--help').strip():
            raise ValueError('Chatbot PatchHarbor help was empty')
