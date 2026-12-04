"""Install, upgrade or remove the SpecRoad wheel with an explicitly selected tool manager."""
import argparse
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


def manager_command(action, manager, scope, wheelhouse, python, language, *, environment):
    env = dict(environment)
    if scope == 'system':
        if manager == 'uv':
            env.update(UV_TOOL_DIR='/opt/uv/tools', UV_TOOL_BIN_DIR='/usr/local/bin')
        else:
            env.update(PIPX_GLOBAL_HOME='/opt/pipx', PIPX_GLOBAL_BIN_DIR='/usr/local/bin',
                       PIPX_GLOBAL_MAN_DIR='/usr/local/share/man')
    if action != 'uninstall':
        if wheelhouse is None or not wheelhouse.is_dir():
            raise ValueError('A local release wheelhouse is required')
        location = wheelhouse.resolve().as_uri()
        env.update(UV_NO_INDEX='1', UV_FIND_LINKS=location, UV_OFFLINE='1', UV_NO_CONFIG='1', UV_NO_BUILD='1',
                   UV_PYTHON_DOWNLOADS='never', UV_LINK_MODE='copy', PIP_NO_INDEX='1',
                   PIP_FIND_LINKS=location, PIP_ONLY_BINARY=':all:', PIP_DISABLE_PIP_VERSION_CHECK='1',
                   PIP_CONFIG_FILE=os.devnull)
    requirement = 'specroad[language]' if language else 'specroad'
    command = [manager, 'tool', action] if manager == 'uv' else [manager, action]
    if manager == 'pipx' and scope == 'system':
        command.append('--global')
    if action == 'install':
        command += ['--python', str(python), requirement]
    else:
        command.append('specroad')
    return command, env


def admin_executable(path):
    path = Path(path)
    resolved = path.resolve(strict=True)
    for candidate in (path, resolved):
        if not any(prefix in candidate.parents for prefix in (Path('/usr'), Path('/opt'), Path('/bin'))):
            raise ValueError('System tools need an administratively maintained shared interpreter or executable')
        for part in (candidate, *candidate.parents):
            info = part.stat()
            if info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
                raise ValueError('System executable path is writable outside the administrator account')
    if not os.access(resolved, os.X_OK) or not resolved.is_file():
        raise ValueError('System executable is unavailable')
    return path


def installer_examples():
    lines = ["Install uv or pipx and a supported CPython 3.10-3.14 on Linux x86-64.",
             "Run the examples from the installer directory. Place the released wheels in ./wheels.",
             "For a language installation, include the",
             "verified wheels for the interpreter ABI and add --language to the install command.",
             "Run user actions as the intended account with ~/.local/bin on PATH. System actions",
             "require an administrator, a trusted installer, wheelhouse, manager and shared Python.",
             "System uv uses /opt/uv/tools and pipx uses /opt/pipx. Both expose /usr/local/bin/specroad.",
             "Choose one manager for each command directory. Run specroad version to check the result."]
    for manager in ("uv", "pipx"):
        for scope in ("user", "system"):
            lines.extend(("", f"{manager} / {scope}"))
            prefix = "sudo " if scope == "system" else ""
            for action in ("install", "upgrade", "uninstall"):
                wheel = " --wheelhouse ./wheels" if action != "uninstall" else ""
                lines.append(f"{prefix}python3 {Path(__file__).name} {action} --manager {manager} --scope {scope}{wheel}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog=installer_examples())
    parser.add_argument('action', choices=('install', 'upgrade', 'uninstall'),
                        help='Create, update or remove the managed SpecRoad environment.')
    parser.add_argument('--manager', required=True, choices=('uv', 'pipx'), help='Already installed tool manager.')
    parser.add_argument('--scope', required=True, choices=('user', 'system'), help='Personal or shared installation.')
    parser.add_argument('--wheelhouse', type=Path, help='Local release wheels, required for install and upgrade.')
    parser.add_argument('--python', type=Path, help='Absolute interpreter for install. Defaults to the running '
                        'Python for user scope and /usr/bin/python3 for system scope.')
    parser.add_argument('--language', action='store_true', help='Install the optional language extra (install only).')
    args = parser.parse_args(argv)
    if (args.python is not None or args.language) and args.action != 'install':
        parser.error('--python and --language apply to install only')
    if args.scope == 'system' and os.geteuid() != 0:
        parser.error('System-scoped package management requires an administrator')
    if args.scope == 'user' and os.geteuid() == 0:
        parser.error('Run a user-scoped action as the intended user')
    python = args.python or (Path('/usr/bin/python3') if args.scope == 'system' else Path(sys.executable))
    try:
        if args.action == 'install':
            if not python.is_absolute() or not python.is_file() or not os.access(python, os.X_OK):
                raise ValueError('Choose an accessible absolute interpreter path')
        command, env = manager_command(args.action, args.manager, args.scope, args.wheelhouse,
                                       python, args.language, environment=os.environ)
        executable = shutil.which(command[0])
        if executable is None:
            raise ValueError(f'{command[0]} is not installed')
        command[0] = executable
        if args.scope == 'system':
            admin_executable(executable)
            if args.action == 'install':
                admin_executable(python)
            # Tool environments, including newly created ancestors, must be readable by other users.
            os.umask(0o022)
        return subprocess.run(command, env=env, check=False).returncode
    except (OSError, ValueError) as error:
        parser.exit(2, f'SpecRoad installation: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
