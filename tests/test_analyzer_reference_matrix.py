"""Five mandatory real offline backends; no foreign-ABI or skip success path.

Original wheels and interpreters are explicit preinstalled test dependencies.
Synthetic integration texts do not replace the reviewed release corpus.
"""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from language_packaging.build import build_language, wheel_files
from language_packaging.inventory import LANGID, NUMPY
from language_packaging.runtime_matrix import load_runtime_matrix
from language_packaging.verify import verify_package
from support.portable import ROOT
from support.processes import run_python
from test_analyzer_reference import reference_request


TEXTS = [
    'Das System muss alle Änderungen an den gespeicherten Anforderungen vollständig '
    'protokollieren. Benutzer können die ursprünglichen Angaben auch ohne eine '
    'Verbindung zum Internet lesen und auf einem anderen Rechner weiterbearbeiten.',
    'The application must preserve the entire original requirement when a user '
    'exports the project. Every change must remain associated with its author '
    'and the corresponding revision so that another user can inspect the history.',
    'Le système doit conserver toutes les informations du projet pendant son '
    'exportation. Les utilisateurs doivent pouvoir consulter les exigences '
    'enregistrées sans connexion au réseau et retrouver chaque modification.',
    'このシステムは、利用者が入力した要求の全文を保存しなければなりません。'
    'プロジェクトを別のコンピューターへ移す場合にも、変更履歴と元の文章を保持します。'
    '利用者はネットワークに接続していなくても保存した情報を確認できます。',
]

PROBE = r'''
import hashlib, json, math, os, platform, sys, sysconfig, unicodedata
from pathlib import Path
site, request_path, mode, expected_path = sys.argv[1:]
expected = json.loads(Path(expected_path).read_bytes())
assert sys.implementation.name == 'cpython' and sys.platform == 'linux'
assert platform.machine() == 'x86_64' and not sysconfig.get_config_var('Py_GIL_DISABLED')
assert platform.python_version() == expected['version']
assert hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest() == expected['sha256']
assert sysconfig.get_config_var('SOABI').startswith('cpython-' + expected['abi'][2:] + '-')
os.environ['OPENBLAS_NUM_THREADS'] = os.environ['OMP_NUM_THREADS'] = '1'
sys.path.insert(0, site)
if mode.startswith('missing_'):
    missing = mode[len('missing_'):]
    class MissingDependency:
        def find_spec(self, fullname, path=None, target=None):
            if fullname.split('.')[0] == missing:
                raise ModuleNotFoundError(fullname)
    sys.meta_path.insert(0, MissingDependency())
import socket, subprocess
def forbidden(*args, **kwargs):
    raise AssertionError('network, subprocess, model write or candidate filter used')
socket.socket = subprocess.Popen = forbidden
from specroad.analyzers.reference import rank_request
from specroad.analyzers.requests import AnalyzerRequest
from specroad.analyzers._values import AnalyzerError
from specroad import _build
assert _build.BUILD_METADATA == expected['core_build']
raw = Path(request_path).read_bytes()
request = AnalyzerRequest(raw)
if mode != 'positive':
    try:
        rank_request(request)
    except AnalyzerError as error:
        assert error.exit_code == 5
    else:
        raise AssertionError('unavailable backend returned successful rankings')
    assert request.canonical_bytes == raw
    from specroad.analyzers.file_adapter import default_inputs
    from specroad.analyzers.requests import create_request
    from specroad.analyzers.language_text import prepare_request
    unavailable_inputs = {k: request.data[k] for k in ('analyzers', 'subjects', 'context', 'settings', 'extensions')}
    unavailable_inputs['settings'] = default_inputs({})['settings']
    unavailable_request = create_request(**unavailable_inputs, analysis_id=request.data['request_id'])
    unavailable = prepare_request(unavailable_request)
    assert len(unavailable.subjects) == 4 and unavailable.engine is None
    assert all(s.status == 'unavailable' and not s.scores for s in unavailable.subjects)
    assert unavailable.snapshot_sha256 == unavailable_request.data['snapshot_sha256']
    from specroad.analyzers.language_scores import decide_request
    decisions = decide_request(unavailable_request)
    assert all(s.decision.status == 'unavailable' and s.decision.language is None
               for s in decisions.subjects)
    from specroad.analyzers._values import digest
    for subject in unavailable_inputs['subjects']:
        subject['value'], subject['value_sha256'] = '', digest('')
    short_request = create_request(**unavailable_inputs)
    short_result = decide_request(short_request)
    assert short_result.engine is None and len(short_result.subjects) == 4
    assert all(s.decision.reason == 'insufficient_text' for s in short_result.subjects)
    from specroad.analyzers.worker import analyze_language
    unavailable_report = analyze_language(unavailable_request)
    assert unavailable_report.data['exit_code'] == 5
    assert unavailable_report.data['execution_complete'] is False
    assert unavailable_report.data['all_languages_confirmed'] is False
    assert unavailable_report.report.data['coverage']['counts']['open'] == 4
    short_report = analyze_language(short_request)
    assert short_report.data['exit_code'] == 0 and short_report.data['execution_complete'] is True
    assert short_report.data['all_languages_confirmed'] is False
    assert short_report.report.data['coverage']['counts']['undetermined'] == 4
    print(json.dumps({'mode': mode, 'version': platform.python_version(), 'exit_code': 5}))
else:
    import py3langid.langid as library
    import py3langid.modelio as storage
    library.main = storage.save_model = library.LanguageIdentifier.set_languages = forbidden
    assert library.IDENTIFIER is None
    result = rank_request(request)
    assert library.IDENTIFIER is None and request.canonical_bytes == raw
    assert result.request_id == request.data['request_id']
    assert result.snapshot_sha256 == request.data['snapshot_sha256']
    assert result.descriptor_sha256 == request.data['analyzers'][0]['descriptor_sha256']
    engine = result.engine
    assert engine.model_sha256 == expected['model_sha256']
    assert engine.library_versions == (('numpy', expected['numpy']), ('py3langid', '0.4.0'))
    assert engine.adapter_version == request.data['analyzers'][0]['descriptor']['adapter_version']
    assert engine.python_implementation == 'cpython' and engine.python_version == expected['version']
    assert engine.unicode_version == unicodedata.unidata_version
    assert len(engine.candidates) == len(set(engine.candidates)) == 140
    assert engine.candidates_sha256 == hashlib.sha256(json.dumps(list(engine.candidates), separators=(',', ':')).encode()).hexdigest()
    originals = {s['subject_key']: s for s in request.data['subjects']}
    labels = dict(zip((s['subject_key'] for s in request.data['subjects']), ('de', 'en', 'fr', 'ja')))
    assert [s.subject_key for s in result.subjects] == sorted(originals)
    from specroad.analyzers._model_session import ModelSession
    with ModelSession() as session:
        model = session.model()
        assert tuple(model.labels) == engine.candidates
        for subject in result.subjects:
            original = originals[subject.subject_key]
            direct = tuple(sorted(model.rank(original['value']), key=lambda row: (-row[1], row[0])))
            assert subject.scores == direct and subject.value_sha256 == original['value_sha256']
            assert len(subject.scores) == 140 and {k for k, v in subject.scores} == set(engine.candidates)
            assert all(math.isfinite(v) and 0 <= v <= 1 for k, v in subject.scores)
            assert abs(sum(v for k, v in subject.scores) - 1) < 0.00001
            assert subject.scores[0][0] == labels[subject.subject_key]
    assert library.IDENTIFIER is None
    from specroad.analyzers.file_adapter import default_inputs
    from specroad.analyzers.requests import create_request
    from specroad.analyzers.language_text import prepare_request
    materialized = {k: request.data[k] for k in ('analyzers', 'subjects', 'context', 'settings', 'extensions')}
    materialized['settings'] = default_inputs({})['settings']
    language_request = create_request(**materialized, analysis_id=request.data['request_id'])
    language_raw = language_request.canonical_bytes
    prepared = prepare_request(language_request)
    assert prepared.engine == result.engine
    assert prepared.preprocessing_version == 'ascii-edge-codepoints-v1'
    assert prepared.min_text_codepoints == 20
    assert prepared.snapshot_sha256 == language_request.data['snapshot_sha256']
    assert [(s.subject_key, s.value_sha256, s.scores) for s in prepared.subjects] == [
        (s.subject_key, s.value_sha256, s.scores) for s in result.subjects]
    assert all(s.status == 'ranked' and s.reason is None for s in prepared.subjects)
    assert language_request.canonical_bytes == language_raw and request.canonical_bytes == raw
    from decimal import Decimal, ROUND_HALF_EVEN, localcontext
    from specroad.analyzers.language_scores import decide_request
    decision_result = decide_request(language_request)
    assert decision_result.engine == result.engine
    assert decision_result.snapshot_sha256 == language_request.data['snapshot_sha256']
    assert len(decision_result.subjects) == len(result.subjects) == 4
    for chosen, raw_subject in zip(decision_result.subjects, result.subjects):
        assert (chosen.subject_key, chosen.value_sha256) == (raw_subject.subject_key, raw_subject.value_sha256)
        with localcontext() as context:
            context.prec = 32
            quantized = [(code, Decimal(str(score)).quantize(Decimal('0.000000000001'), rounding=ROUND_HALF_EVEN))
                         for code, score in raw_subject.scores]
            quantized.sort(key=lambda pair: (-pair[1], pair[0]))
            top = quantized[:2]
            allowed = {'de','en','es','hi','id','ja','pt','ru','zh'}
            # The existing independent original-library observations include a
            # clear French text and three supported languages on every ABI.
            outside = labels[chosen.subject_key] == 'fr'
            if outside:
                assert top[0][0] == 'fr' and top[0][1] >= Decimal('0.9')
                assert top[0][1] - top[1][1] >= Decimal('0.1')
                assert chosen.decision.reason == 'outside_supported_languages'
            else:
                selected = [(code, score) for code, score in quantized if code in allowed]
                if any(score for code, score in quantized if code not in allowed):
                    total = sum(score for _, score in selected)
                    selected = [(code, (score / total).quantize(Decimal('0.000000000001'),
                                 rounding=ROUND_HALF_EVEN)) for code, score in selected]
                top = sorted(selected, key=lambda pair: (-pair[1], pair[0]))[:2]
            detected = not outside and top[0][1] >= Decimal('0.9') and top[0][1] - top[1][1] >= Decimal('0.1')
        assert chosen.decision.scores == tuple((code, format(score, '.12f')) for code, score in top)
        assert chosen.decision.status == ('detected' if detected else 'undetermined')
        assert chosen.decision.language == (top[0][0] if detected else None)
        assert chosen.decision.data['score_semantics'] == 'normalized_uncalibrated_model_scores'
    assert any(s.decision.status == 'detected' for s in decision_result.subjects)
    from specroad.analyzers.language_comparison import compare_language
    from specroad.storage.language_registry import bundled_language_registry
    registry = bundled_language_registry()
    for chosen in decision_result.subjects:
        declared = originals[chosen.subject_key]['declared_language']
        compared = compare_language(declared, chosen.decision, registry=registry)
        if chosen.decision.status != 'detected':
            assert compared is None
        else:
            assert compared.status == ('compatible' if chosen.decision.language == 'de' else 'mismatch')
            assert compared.declared_language == declared
            assert compared.detected_language == chosen.decision.language
            assert compared.language_resolution == 'primary_language'
            assert compared.data['region_checked'] is compared.data['script_checked'] is False
            assert compared.registry_sha256 == registry.sha256
    from specroad.analyzers.language_comparison import compare_decisions
    joined = compare_decisions(language_request, decision_result, registry=registry)
    assert joined.decision is decision_result and len(joined.subjects) == 4
    for subject in joined.subjects:
        assert subject.declared_language == originals[subject.subject_key]['declared_language']
        assert subject.normative_force == originals[subject.subject_key].get('normative_force')
        assert subject.value_sha256 == originals[subject.subject_key]['value_sha256']
    assert language_request.canonical_bytes == language_raw
    assert language_request.canonical_bytes == language_raw and request.canonical_bytes == raw
    from specroad.analyzers.language_policy import assess_language
    assessed = assess_language(language_request, decision_result, registry=registry)
    report = assessed.report.data
    assert report['run_status'] == 'complete' and report['coverage']['counts']['expected'] == 4
    assert report['engine']['library_versions']['value'] == dict(engine.library_versions)
    assert assessed.data['execution_complete'] is True
    assert assessed.data['exit_code'] == 0 and assessed.data['gate_passed'] is True
    assert assessed.data['all_languages_confirmed'] is False
    assert {s['subject_key'] for s in report['subjects']} == set(originals)
    assert all(f['severity'] in ('warning', 'info') for f in report['findings'])
    from specroad.analyzers.worker import analyze_language
    wire_ready = analyze_language(language_request)
    assert wire_ready.report.result_sha256 == assessed.report.result_sha256
    assert wire_ready.data == assessed.data
    from specroad.analyzers.engine_identity import engine_identity
    fingerprint = engine_identity(engine)
    assert fingerprint.reproducible
    assert fingerprint.inventory['runtime']['python_version'] == expected['version']
    assert fingerprint.inventory['runtime']['executable_sha256'] == expected['sha256']
    assert fingerprint.inventory['numpy']['version'] == expected['numpy']
    assert fingerprint.inventory['runtime']['loaded_numeric_runtime']['libraries']
    assert all(t['thread_count'] == 1 and t['core'] and t['configuration']
               for t in fingerprint.inventory['runtime']['loaded_numeric_runtime']['blas_threads'])
    from specroad.analyzers.engine_identity import bind_engine
    binding = bind_engine(language_request, engine)
    binding.require_current(language_request, prepared.engine)
    for component in ('runtime', 'numpy'):
        inventory_bytes = json.dumps(fingerprint.inventory[component], sort_keys=True, separators=(',', ':')).encode()
        assert fingerprint.data[component + '_fingerprint']['value'] == hashlib.sha256(inventory_bytes).hexdigest()
    from specroad.analyzers._text_policy import request_policy
    from specroad.analyzers._work_observations import check_language_unit
    from specroad.analyzers.language_policy import observe_subject
    _, entry, policy = request_policy(language_request)
    for chosen in decision_result.subjects:
        original = originals[chosen.subject_key]
        subject, findings = observe_subject(original, chosen.decision, policy, registry)
        unit = dict(subject=subject, findings=findings)
        work_engine = dict(engine=report['engine'], reason=None)
        check_language_unit(language_request, entry, work_engine, original, unit)
        if labels[chosen.subject_key] == 'fr':
            subject['payload']['specroad.language_detection']['decision'].update(
                status='detected', language='fr', reason=None)
            try:
                check_language_unit(language_request, entry, work_engine, original, unit)
            except AnalyzerError as error:
                assert error.exit_code == 5
            else:
                raise AssertionError('Work accepted an out-of-scope detected language')
    assert report['engine'] == fingerprint.data
    assert report['extensions']['specroad.engine_inventory'] == fingerprint.inventory
    duplicate = assess_language(language_request, decision_result, registry=registry).report
    assert duplicate.result_sha256 == assessed.report.result_sha256
    assert duplicate.data['run_id'] != report['run_id']
    # Negative request settings must fail before another model can be decoded.
    storage.load_model = forbidden
    for name in ('languages', 'candidates', 'model'):
        bad = AnalyzerRequest(Path(request_path).with_name(name + '.json').read_bytes())
        try:
            rank_request(bad)
        except AnalyzerError as error:
            assert error.exit_code == 2
        else:
            raise AssertionError('forbidden reference settings accepted')
    assert Path(request_path).read_bytes() == raw
    print(json.dumps({'mode': mode, 'version': platform.python_version(), 'ranked': 4,
                      'candidates': 140, 'filters_rejected': 3}))
'''


@pytest.mark.parametrize('minor', ['3.10', '3.11', '3.12', '3.13', '3.14'])
def test_original_backend_and_failures_on_each_supported_runtime(tmp_path, minor):
    matrix = load_runtime_matrix()
    row = matrix['interpreters'][minor]
    archive = tmp_path / ('cp' + minor.replace('.', '') + '.zip')
    build_language(ROOT / 'src', matrix['wheelhouse'], minor, archive)
    manifest, files, _ = verify_package(archive)
    assert manifest['python_minor'] == minor and manifest['abi'] == NUMPY[minor]['abi']
    assert manifest['runtime_verification'] == 'not_run' and manifest['release_approved'] is False
    site = tmp_path / 'site'; site.mkdir()
    payload = {n[len('adapter/'):]: raw for n, raw in files.items() if n.startswith('adapter/')}
    for name, wheel in {'numpy': NUMPY[minor], 'py3langid': LANGID}.items():
        payload.update(wheel_files(files['wheels/' + wheel['filename']], name, wheel))
    for name, raw in payload.items():
        path = site / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    del payload, files
    request = reference_request(TEXTS)
    path = tmp_path / 'request.json'; path.write_bytes(request.canonical_bytes)
    for name, value in (('languages', ['de']), ('candidates', ['en']), ('model', '/foreign/model')):
        (tmp_path / (name + '.json')).write_bytes(reference_request(TEXTS, settings={name: value}).canonical_bytes)
    expected = dict(row, abi=NUMPY[minor]['abi'], numpy=NUMPY[minor]['version'],
                    core_build=manifest['core_build'], model_sha256=manifest['model']['sha256'])
    binding = tmp_path / 'expected.json'; binding.write_text(json.dumps(expected), encoding='utf-8')
    for mode in ('positive', 'missing_numpy', 'missing_py3langid', 'model_hash'):
        if mode == 'model_hash':
            model = site / 'py3langid/data/model.npz.xz'
            original = model.read_bytes()
            model.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        result = run_python(['-I', '-S', '-B', '-c', PROBE, str(site), str(path), mode, str(binding)],
                            tmp_path, python=row['executable'], capture=True)
        assert result.returncode == 0, result.stderr
        observed = json.loads(result.stdout)
        assert observed == (dict(mode=mode, version=row['version'], ranked=4, candidates=140, filters_rejected=3)
                            if mode == 'positive' else dict(mode=mode, version=row['version'], exit_code=5))
    assert sha256(Path(row['executable']).read_bytes()).hexdigest() == row['sha256']
    assert path.read_bytes() == request.canonical_bytes
