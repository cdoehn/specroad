from pathlib import Path

import pytest

from install_specroad import manager_command


@pytest.mark.parametrize('manager', ('uv', 'pipx'))
@pytest.mark.parametrize('scope', ('user', 'system'))
@pytest.mark.parametrize('action', ('install', 'upgrade', 'uninstall'))
def test_manager_owns_each_lifecycle_action(tmp_path, manager, scope, action):
    command, env = manager_command(action, manager, scope, tmp_path, Path('/usr/bin/python3'),
                                   False, environment={'PATH': '/usr/bin'})
    expected = [manager, 'tool', action] if manager == 'uv' else [manager, action]
    if manager == 'pipx' and scope == 'system':
        expected.append('--global')
    if action == 'install':
        expected += ['--python', '/usr/bin/python3']
    assert command == [*expected, 'specroad']
    if scope == 'system':
        key = 'UV_TOOL_BIN_DIR' if manager == 'uv' else 'PIPX_GLOBAL_BIN_DIR'
        assert env[key] == '/usr/local/bin'
    if action != 'uninstall':
        assert env['UV_NO_INDEX'] == env['PIP_NO_INDEX'] == '1'
        assert env['UV_FIND_LINKS'] == env['PIP_FIND_LINKS'] == tmp_path.as_uri()


def test_uninstall_succeeds_without_release_media():
    command, env = manager_command('uninstall', 'uv', 'user', None, None, False, environment={})
    assert command == ['uv', 'tool', 'uninstall', 'specroad']
    assert env == {}


def test_language_extra_is_part_of_the_original_named_requirement(tmp_path):
    command, _ = manager_command('install', 'pipx', 'user', tmp_path, Path('/usr/bin/python3'),
                                 True, environment={})
    assert command[-1] == 'specroad[language]'


def test_manager_refuses_a_missing_wheelhouse_before_a_process_can_start(tmp_path):
    with pytest.raises(ValueError, match='wheelhouse'):
        manager_command('upgrade', 'pipx', 'user', tmp_path/'missing', None, False, environment={})


def test_system_interpreter_cannot_live_in_a_private_home(tmp_path):
    from install_specroad import admin_executable
    private = tmp_path / 'python'
    private.touch(mode=0o755)
    with pytest.raises(ValueError):
        admin_executable(private)


def test_matrix_requires_distinct_reader_accounts(monkeypatch):
    from types import SimpleNamespace
    import verify_install_matrix as matrix

    monkeypatch.setattr(matrix.os, 'geteuid', lambda:0)
    monkeypatch.setattr(matrix.Path, 'is_file', lambda _p:True)
    monkeypatch.setattr(matrix.Path, 'iterdir', lambda _p:iter([Path('lo')]))
    with pytest.raises(ValueError, match='different'):
        matrix.fresh_container([SimpleNamespace(pw_uid=1000)]*2)

def test_installer_help_finishes_before_host_or_manager_access(monkeypatch, tmp_path):
    import install_specroad
    def forbidden(*args, **kwargs):
        pytest.fail("installer help attempted an operating action")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(install_specroad.os, "geteuid", forbidden)
    monkeypatch.setattr(install_specroad.shutil, "which", forbidden)
    monkeypatch.setattr(install_specroad.subprocess, "run", forbidden)
    for spelling in ("--help", "-h"):
        with pytest.raises(SystemExit) as caught:
            install_specroad.main([spelling])
        assert caught.value.code == 0
    assert list(tmp_path.iterdir()) == []
