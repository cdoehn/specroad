"""Pinned distribution facts; describing them never imports transport code."""

import re


VERSION = '2.0.1'
ARTIFACT_SHA256 = '9aece282a0a68f791929113ca9bc9baeeb5e65e34bfde04e07c31d9fd77fea50'
PYTHONS = ((3, 10), (3, 11), (3, 12), (3, 13), (3, 14))
REQUIRES_PYTHON = '>=3.10'
PROFILE = 'patchharbor-core-no-watcher-v1'
ARTIFACT_FILENAME = 'patchharbor-2.0.1.pyz'
ARTIFACT_SIZE = 1184449
MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
CONTENT_ID = 'ef0326b8a3e99941f83943ab68e7e8789c3222108e1b8b3e0e5ad14ad964dc0f'
SOURCE_COMMIT = '90452415be3d0e522730ad22f07c0be28453734d'
API_VERSIONS = (('contract_version', 2), ('snapshot_contract_version', 2),
                ('guarded_execute_contract_version', 2))
SAFE_REFERENCE_VERSION = 1
SAFE_OPERATIONS = ('context', 'prepare_reference_export', 'repositories', 'configuration')
OPERATIONS = ('bundle', 'inspect_task', 'validate_task', 'pack_task', 'execute', 'execute_guarded',
              'integration_capabilities', 'read_result_snapshot', 'export_runtime')


def valid_digest(value):
    """Both runtime trust and passive Result inputs require a complete digest."""
    return type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def supported_cpython():
    return ['%d.%d' % pair for pair in PYTHONS]


def handoff_descriptor():
    versions = dict(API_VERSIONS)
    return {
        'path': 'reference/result.zip', 'member_path': 'runtime/' + ARTIFACT_FILENAME,
        'tool_version': VERSION, 'artifact_sha256': ARTIFACT_SHA256,
        'requires_python': REQUIRES_PYTHON, 'distribution_profile': PROFILE,
        'supported_cpython': supported_cpython(), 'platform_profile': 'linux-x86_64',
        'integration_contract_version': versions['contract_version'],
        'snapshot_contract_version': versions['snapshot_contract_version'],
    }


def describe_distribution(source_sha256, *, loaded):
    """Return fresh contract values, without asserting validation or acceptance."""
    versions = dict(API_VERSIONS)
    return {
        'distribution': 'patchharbor', 'version': VERSION,
        'artifact_sha256': ARTIFACT_SHA256,
        'profile': PROFILE,
        'artifact_size': ARTIFACT_SIZE, 'content_id': CONTENT_ID, 'source_commit': SOURCE_COMMIT,
        'runtime_profile': 'python-present', 'requires_python': REQUIRES_PYTHON,
        'supported_cpython': supported_cpython(),
        'platform_profiles': ['linux-x86_64'],
        'source_artifact_sha256': source_sha256,
        'runtime_source': 'standalone_pyz',
        'api_capabilities': {name: True for name in OPERATIONS},
        'unavailable_capabilities': [],
        'integration_contract_version': versions['contract_version'],
        'snapshot_contract_version': versions['snapshot_contract_version'],
        'guarded_execute_contract_version': versions['guarded_execute_contract_version'],
        'runtime_loaded': loaded,
        'capability_scope': 'pinned_distribution_contract',
        'full_reference_valid': False,
    }
