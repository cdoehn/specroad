"""Exercise both tool managers and both install scopes in a disposable offline Linux container."""
import argparse
from email.parser import BytesParser
from hashlib import sha256
import json
import os
from pathlib import Path
import pwd
import shutil
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile

INSTALLER = Path(__file__).with_name('install_specroad.py')
SYSTEM_PATH = '/usr/local/bin:/usr/bin:/bin'

INSTALLED_CHECK = """
from hashlib import sha256
from importlib.metadata import version
from importlib.resources import files
import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from specroad.transport import PatchHarborRuntime
from specroad.transport._core_artifact import core_identity
resources = files('specroad')
assert json.loads((resources / 'profile_data' / 'core.json').read_bytes())
assert json.loads((resources / 'language_data' / 'packages' / 'de.json').read_bytes())
assets = Path(str(resources)) / '_installed'
manifest = json.loads((assets / 'runtime-manifest.json').read_bytes())
assert manifest['format_version'] == 2 and manifest['version'] == '2.0.6'
pin = 'e764f3ba0853a4a5c6a1e9d16a8c36d43486b60e0be39a9e8557a33a27cff8a6'
source = assets / 'patchharbor-2.0.6.pyz'
assert sha256(source.read_bytes()).hexdigest() == pin == manifest['runtime']['sha256']
portable = core_identity((assets / 'specroad.pyz').read_bytes())
with TemporaryDirectory() as work:
    runtime = PatchHarborRuntime(source, trusted_artifact_sha256=pin, workspace=Path(work)/'runtime')
    api = runtime.load_api(required=('read_reference_snapshot','pack_task','inspect_task','validate_task','execute_guarded'))
    assert api.integration_capabilities().guarded_execute_contract_version == 2
if sys.argv[1] == 'language':
    import py3langid.langid, numpy
    assert version('py3langid') == '0.4.0'
print(json.dumps(dict(uid=os.getuid(), package=version('specroad'), build=portable['build_sha256'],
                      transport=runtime.describe()['version'], language=sys.argv[1])))
"""


def wheel_info(path):
    if path.suffix != '.whl':
        raise ValueError(f'Expected a SpecRoad wheel: {path}')
    with ZipFile(path) as archive:
        metadata, = [name for name in archive.namelist() if name.endswith('.dist-info/METADATA')]
        headers = BytesParser().parsebytes(archive.read(metadata))
        if headers['Name'].lower() != 'specroad' or not headers['Version']:
            raise ValueError('Expected SpecRoad package metadata')
    return {'filename':path.name, 'version':headers['Version'], 'sha256':sha256(path.read_bytes()).hexdigest()}


def fresh_container(accounts):
    if (sys.platform != 'linux' or os.geteuid() != 0
            or not any(Path(p).is_file() for p in ('/.dockerenv', '/run/.containerenv'))
            or {p.name for p in Path('/sys/class/net').iterdir()} != {'lo'}):
        raise ValueError('Run in a disposable root container with --network=none')
    if len({a.pw_uid for a in accounts}) != 2 or any(a.pw_uid == 0 for a in accounts):
        raise ValueError('Choose two different unprivileged user accounts')
    if any(shutil.which(name,path=SYSTEM_PATH) is None for name in ('uv','pipx')):
        raise ValueError('The test image must supply both tool managers')


def as_account(account, args, cwd, *, json_output=False):
    home = Path(account.pw_dir)
    env = {'HOME':str(home), 'USER':account.pw_name, 'LOGNAME':account.pw_name,
           'PATH':str(home/'.local/bin')+':'+SYSTEM_PATH if account.pw_uid else SYSTEM_PATH,
           'LANG':'C.UTF-8', 'PYTHONNOUSERSITE':'1'}
    result = subprocess.run([str(x) for x in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, user=account.pw_uid, group=account.pw_gid, extra_groups=())
    if result.returncode:
        raise ValueError(f'{account.pw_name}: {args[0]} returned {result.returncode}: '
                         +result.stderr.decode(errors='replace')[-1000:])
    return json.loads(result.stdout) if json_output else None


def inventory(root):
    return {p.relative_to(root).as_posix(): (stat.S_IMODE(p.stat().st_mode), sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob('*')) if p.is_file()}


def verify_variant(manager, scope, accounts, previous, current, media, root, language):
    owner = pwd.getpwuid(0) if scope == 'system' else accounts[0]
    reader = accounts[1] if scope == 'system' else owner
    root.mkdir(mode=0o755)
    cwd = root/'outside-source'
    cwd.mkdir()
    os.chown(cwd, reader.pw_uid, reader.pw_gid)
    path = (Path(reader.pw_dir)/'.local/bin' if scope == 'user' else Path('/usr/local/bin'))/'specroad'
    if os.path.lexists(path) or shutil.which('specroad', path=SYSTEM_PATH):
        raise ValueError('A pre-existing command would mask the installation under test')
    opts = ['/usr/bin/python3', INSTALLER]
    common = ['--manager',manager,'--scope',scope]
    as_account(owner, [*opts,'install',*common,'--python','/usr/bin/python3',
                       '--wheelhouse',media[0],*(['--language'] if language else [])], root)
    version = lambda: as_account(reader,['specroad','version','--format=json'],cwd,json_output=True)['result']
    if version()['program_version'] != previous['version'] or not path.is_file():
        raise ValueError('Previous version was not installed')
    user_files = cwd/'project'
    as_account(reader, ['specroad','init',user_files,'--format=json'], cwd, json_output=True)
    sentinel = cwd/'user-settings.txt'
    as_account(reader,['/usr/bin/python3','-c',"from pathlib import Path; Path('user-settings.txt').write_bytes(b'preserve')"],cwd)
    before = inventory(cwd)
    if not any(n.startswith('project/') for n in before):
        raise ValueError('The project fixture was not initialized')
    as_account(owner, [*opts,'upgrade',*common,'--wheelhouse',media[1]],root)
    upgraded = version()
    if upgraded['program_version'] != current['version']:
        raise ValueError('The manager did not upgrade to the requested wheel')
    env_python = path.resolve().with_name('python')
    features = as_account(reader, [env_python,'-I','-c',INSTALLED_CHECK,'language' if language else 'core'],
                          cwd,json_output=True)
    if (features['uid'] != reader.pw_uid or features['package'] != current['version']
            or features['build'] != upgraded['build_sha256'] or features['transport'] != '2.0.6'):
        raise ValueError('Unexpected installed package identity or reader')
    if inventory(cwd) != before:
        raise ValueError('Upgrade changed user data')
    as_account(owner,[*opts,'uninstall',*common],root)
    if os.path.lexists(path) or inventory(cwd) != before or not sentinel.is_file():
        raise ValueError('Uninstall left the command or changed user data')
    as_account(reader,['/usr/bin/python3','-c',
                       "import shutil, sys; sys.exit(shutil.which('specroad') is not None)"],cwd)
    return dict(manager=manager, scope=scope, owner_uid=owner.pw_uid, reader_uid=reader.pw_uid,
                previous=previous['version'], current=current['version'], features=features,
                project_files=len(before), data_preserved=True, command_removed=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path, required=True)
    parser.add_argument('--current', type=Path, required=True)
    parser.add_argument('--users', nargs=2, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--language-wheels', type=Path)
    args = parser.parse_args()
    evidence = {'status':'incomplete','completed':[]}
    with args.report.open('x',encoding='utf-8') as output:
        try:
            accounts = [pwd.getpwnam(name) for name in args.users]
            fresh_container(accounts)
            previous,current = [wheel_info(p) for p in (args.previous,args.current)]
            from packaging.version import Version
            if Version(previous['version']) >= Version(current['version']):
                raise ValueError('The target must be a strictly newer package version')
            evidence.update(previous=previous,current=current)
            with tempfile.TemporaryDirectory() as directory:
                temp = Path(directory)
                temp.chmod(0o755)
                media = [temp/'previous',temp/'current']
                for path,release in zip(media,(args.previous,args.current)):
                    path.mkdir(mode=0o755)
                    shutil.copyfile(release,path/release.name)
                    (path/release.name).chmod(0o644)
                    if args.language_wheels:
                        for dep in args.language_wheels.glob('*.whl'):
                            if dep.name.lower().startswith('specroad-'):
                                raise ValueError('Language wheelhouse must contain only dependencies')
                            shutil.copyfile(dep,path/dep.name)
                            (path/dep.name).chmod(0o644)
                for manager in ('uv','pipx'):
                    for scope in ('user','system'):
                        case = verify_variant(manager,scope,accounts,previous,current,media,temp/(manager+'-'+scope),
                                              args.language_wheels is not None)
                        evidence['completed'].append(case)
            evidence['status']='passed'
        except (OSError,ValueError,KeyError,ImportError,subprocess.SubprocessError) as error:
            evidence['error']=str(error)
        finally:
            json.dump(evidence,output,indent=2,ensure_ascii=False)
            output.write('\n')
    return 0 if evidence['status']=='passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
