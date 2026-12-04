"""Bind a frozen-corpus run to the actual offered ABI package and isolated runtime."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from analyzer_benchmark.acceptance import evaluate as resource_acceptance
from t10_corpus import evaluate
from verification_support.publication import publish_report
from .archive import encoded
from .verify import install_verified, probe_site, verify_package


def evaluate_package(root, output, package, minor, interpreter, expected_core):
    manifest, files, package_hash = verify_package(package, expected_core_sha256=expected_core)
    if manifest['python_minor'] != minor:
        raise ValueError('The offered package has a different ABI')
    with TemporaryDirectory(prefix='specroad-offline-acceptance-') as scratch:
        site = Path(scratch) / 'site'
        install_verified(site, manifest, files)
        observation = probe_site(site, manifest, interpreter['executable'])
        if observation['python_version'] != interpreter['version']:
            raise ValueError('The selected interpreter version differs')
        result = evaluate(root, output, interpreter['executable'], site)
    if result['interpreter_sha256'] != interpreter['sha256']:
        raise ValueError('The selected interpreter digest differs')
    dependencies = {row['name']: {'version': row['version'], 'wheel_sha256': row['sha256'],
                                  'licenses': {name: manifest['files'][name]['sha256']
                                               for name in row['licenses']}}
                    for row in manifest['dependencies']}
    resources = resource_acceptance(root, expected_build=expected_core)
    receipt = {'format_version': 1, 'package_sha256': package_hash,
               'manifest_sha256': sha256(encoded(manifest)).hexdigest(), 'abi': manifest['abi'],
               'core_build_sha256': expected_core, 'model_sha256': manifest['model']['sha256'],
               'dependencies': dependencies, 'probe': observation, 'interpreter_sha256': result['interpreter_sha256'],
               'frozen_file_sha256': result['frozen_file_sha256'],
               'outcome_sha256': sha256((output / 'outcome.json').read_bytes()).hexdigest(),
               'resources': {key: resources[key] for key in ('policy_id', 'status', 'measurement_status',
                                                              'final_required', 'final_obligation')},
               'passed': result['passed'], 'release_approved': False}
    publish_report(output / 'offline-package.json', root, receipt)
    return manifest, result, receipt
