"""Reconcile the published candidate inventory with its original native check."""
from .common import CatalogError, _hash, read_object


def candidate_evidence(directory, candidate, receipt_sha256):
    manifest, manifest_sha = read_object(directory / 'candidate-manifest.json')
    receipt, receipt_sha = read_object(directory / 'candidate-verification.json')
    if (receipt_sha != receipt_sha256 or manifest_sha != candidate['manifest_sha256']
            or receipt.get('manifest_sha256') != manifest_sha
            or not _hash(candidate['candidate_sha256'])
            or receipt['candidate_sha256'] != candidate['candidate_sha256']
            or receipt['integrity_verified'] is not True or receipt['release_approved'] is not False
            or manifest['release_approved'] is not False or receipt['core_build'] != manifest['core_build']
            or manifest['core_build']['build_sha256'] != candidate['core_build_sha256']):
        raise CatalogError('Final candidate differs from the original integrity check')
    files = manifest['files']
    addons = {minor: files[row['path']]['sha256'] for minor, row in manifest['language_packages'].items()}
    if (manifest['program_version'] != candidate['version']
            or manifest['python_support']['declared_minors'] != candidate['declared_minors']
            or files['core/specroad.pyz']['sha256'] != candidate['zipapp_sha256']
            or manifest['patchharbor']['runtime']['sha256'] != candidate['patchharbor_runtime_sha256']
            or addons != candidate['addon_sha256'] or set(addons) != set(candidate['declared_minors'])):
        raise CatalogError('Final candidate metadata differs from its verified inventory')
    return {'receipt_sha256': receipt_sha, 'manifest_sha256': manifest_sha,
            'candidate_sha256': receipt['candidate_sha256'], 'integrity_verified': True}
