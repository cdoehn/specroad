"""Small cross-checks for the owned v2 documents and the JSON delivery boundary."""
from contextlib import ExitStack
from errno import ENOSPC
from hashlib import sha256
from io import StringIO
import json
from unittest.mock import patch

import pytest

from specroad.cli import main
from specroad.cli.application import CommandResponse
from specroad.cli.results import CommandResult, FailureKind, serialize_result
from specroad.model._jcs_encoder import _chunks
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.model.errors import ModelError
from specroad.planning import _readiness_gates, assess_release_readiness
from specroad.storage.json_syntax import parse_json_object
from specroad.verification import aggregation, read_input, run_assessment, run_replacements
from test_release_readiness import POLICY, context, release_case, services
from test_release_readiness_right import refresh_reviews


def _sealed(producer):
    def reference(*args, **kwargs):
        return parse_json_object(canonical_json_bytes(producer(*args, **kwargs)))
    return reference


@pytest.mark.parametrize('case', ['ready', 'failed', 'shared', 'missing'])
def test_readiness_matches_public_roundtrips_and_machine_bytes(case):
    records, _ = release_case()
    evidence = [v for v in records if v['artifact_type'] == 'evidence']
    if case == 'failed':
        evidence[0]['result'] = 'failed'
    elif case == 'shared':
        evidence[0]['run_context'].update(subject_state_sha256='e' * 64, run_id='ci:history')
        evidence[1].update(run_context=None, unbound_reason='Run not captured')
    elif case == 'missing':
        records[0]['readiness_policy'] = dict(POLICY)
    if case != 'ready':
        records = refresh_reviews(records)

    # Model the previous sealing and re-reading of every embedded report.
    # Each stage still has to produce its own valid canonical object.
    with ExitStack() as stack:
        for module, name in ((run_assessment, '_selection_document'),
                             (run_replacements, '_assessment_document'),
                             (aggregation, '_replacement_document'),
                             (read_input, '_aggregation_document'),
                             (_readiness_gates, '_coverage_document')):
            stack.enter_context(patch.object(module, name, _sealed(getattr(module, name))))
        original = context(records)
        expected = assess_release_readiness(original, gates=services(original))

    ctx = context(records)
    outcome = assess_release_readiness(ctx, gates=services(ctx))
    assert ctx._verification.sha256 == original._verification.sha256
    assert ctx._verification.work_input == original._verification.work_input
    assert outcome.exit_code == expected.exit_code == (0 if case == 'ready' else 3)
    assert canonical_json_bytes(outcome.data) == canonical_json_bytes(expected.data)
    assert outcome.sha256 == expected.sha256 == canonical_json_sha256(outcome.data)
    gate, = (g for g in outcome.data['gates'] if g['gate_id'] == 'coverage')
    binding, = (b for b in gate['evidence_bindings'] if 'observation' in b)
    nested = binding['observation']
    assert binding['sha256'] == sha256(canonical_json_bytes(nested)).hexdigest()
    for key in ('aggregation', 'replacement_assessment', 'assessment', 'selection'):
        hashes = nested['summary'] if key == 'aggregation' else nested
        nested = nested[key]
        assert hashes[key + '_sha256'] == sha256(canonical_json_bytes(nested)).hexdigest()
    summary = ctx._verification.summary
    summary['scope_descriptor'].clear()
    assert ctx._verification.summary == original._verification.summary
    with patch('specroad.planning.readiness.parse_json_object', side_effect=AssertionError):
        assert outcome.exit_code == expected.exit_code
        assert outcome.sha256 == expected.sha256

    if case == 'ready':
        result = CommandResult('release.readiness', result=outcome.data)
    else:
        result = CommandResult.failed('release.readiness', FailureKind.MODEL,
                                      complete=True, result=outcome.data)
    expected_json = serialize_result(result) + '\n'

    class ShortStream(StringIO):
        def write(self, text):
            assert 0 < len(text) <= 65536
            return super().write(text[:257])

    output = ShortStream()
    assert _deliver(result, output) == outcome.exit_code
    assert output.getvalue() == expected_json


def _deliver(result, output):
    with patch('specroad.cli.execute', return_value=CommandResponse(result, {'--format': 'json'})):
        return main(['release', 'readiness', '--format=json'], stdout=output, stderr=StringIO())


def test_large_scalar_and_unicode_preserve_wire_and_jcs_order():
    # UTF-16 sort in JCS and Python's sort in the CLI intentionally differ.
    value = {'\ue000': 1e-7, '😀': 'ü' * 11000, 'number': -0.0}
    encoded = canonical_json_bytes(value)
    assert encoded.startswith('{"number":0,"😀":"'.encode())
    assert canonical_json_sha256(value) == sha256(encoded).hexdigest()
    # A single heavily escaped name or value can exceed the block size.
    long = '\x01' * 11000 + '"😀\\'
    document = {long: long}
    expected = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode()
    assert max(map(len, _chunks(document))) <= 65536
    assert canonical_json_bytes(document) == expected
    assert canonical_json_sha256(document) == sha256(expected).hexdigest()
    result = CommandResult('release.readiness', result=value)
    output = StringIO()
    assert _deliver(result, output) == 0
    assert output.getvalue() == json.dumps(result.as_dict(), sort_keys=True, allow_nan=False) + '\n'
    for invalid in (float('nan'), '\ud800', long + '\ud800', 2**53 + 1):
        with pytest.raises(ModelError):
            canonical_json_bytes([value, invalid])
        with pytest.raises(ModelError):
            canonical_json_sha256([value, invalid])


@pytest.mark.parametrize('failure', ['stalled', 'full', 'flush'])
def test_output_faults_never_report_readiness_or_append_another_result(failure):
    result = CommandResult('release.readiness', result={'note': 'a' * 65536})

    class BrokenStream(StringIO):
        def write(self, text):
            if self.tell() and failure != 'flush':
                if failure == 'stalled':
                    return 0
                raise OSError(ENOSPC, 'Simulated full disk')
            return super().write(text)

        def flush(self):
            if failure == 'flush':
                raise OSError(ENOSPC, 'Simulated flush failure')

    output = BrokenStream()
    assert _deliver(result, output) == 5
    expected = serialize_result(result) + '\n'
    assert output.getvalue() == (expected if failure == 'flush' else expected[:65536])


def test_late_encoder_error_precedes_first_write():
    result = CommandResult('release.readiness', result={'ok': True})
    output = StringIO()

    def rejected(self, value, *args, **kwargs):
        yield 'x' * 65537
        raise ValueError('Late JSON conversion failure')

    with patch.object(json.JSONEncoder, 'iterencode', rejected):
        assert _deliver(result, output) == 5
    assert not output.getvalue()
