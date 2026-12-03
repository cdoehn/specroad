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
