"""Native snapshot/ZIP evidence keeps catalog rebinding and budgets together."""
import base64
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import zipfile

from specroad_control.errors import ControlError
from specroad_control.job_contract import new_contract
from specroad_control.mixed_contract import MIXED
from specroad_control.mixed_evidence import verify_handoff
from codex_control_tests.apply_reconcile_support import patch_package
from codex_control_tests.mixed_support import MixedCase, write_result
from support.clarification_catalog import SPEC, REG, catalog, rebind, payload, changed_catalog


class ClarificationCatalogTests(MixedCase):
    def result(self, name, **kwargs):
        if name == 'seed.zip':
            self.files[REG] = catalog(self.files[SPEC])
        return super().result(name, **kwargs)

    def data(self, source=None, *, mixed=False):
        value = super().data(source, mixed=mixed)
        if mixed:
            first = value['stages'][0]
            new_spec = base64.b64decode(first['payloads'][SPEC])
            first['before'][REG] = sha256(self.files[REG]).hexdigest()
            payload(first, REG, rebind(self.files[REG], new_spec))
        return value

    def test_complete_catalog_prefix_renews_only_after_all_native_gates(self):
        self.assertFalse(self.dispatch(True)['halted'])
        self.outcome(completed=1); self.engine.tick()
        self.assertEqual(self.ledger().request_contract(), new_contract(2, allowed=False, version=4))
        rest = self.correction()
        self.assertEqual([s['commit_id'] for s in rest['stages']], ['feature.W', 'feature.R', 'feature.C'])
        self.assertFalse(self.dispatch(data=rest)['halted'])
        self.outcome(); self.engine.tick()
        self.assertEqual(self.ledger().request_contract(), new_contract(version=4))
        self.assertEqual(self.ledger().current()['sha'], self.following['sha256'])

    def test_partially_written_specification_keeps_catalog_preimage_and_open_roles(self):
        self.assertFalse(self.dispatch(True)['halted'])
        self.outcome(completed=0)
        with zipfile.ZipFile(self.following['path']) as archive:
            log = archive.read('logs/execution.log')
        work = dict(self.files)
        work[SPEC] = base64.b64decode(self.latest_data['stages'][0]['payloads'][SPEC])
        self.following = write_result(self.following, self.files, work, log)
        self.engine.tick()
        selected = new_contract(2, allowed=False, version=4, continuation=True)
        self.assertEqual(self.ledger().request_contract(), selected)
        rest = self.correction()
        self.assertEqual(rest['stages'][0]['before'][REG], sha256(self.files[REG]).hexdigest())
        self.assertEqual(rest['stages'][0]['before'][SPEC], rest['stages'][0]['after'][SPEC])
        self.assertEqual(rest['stages'][0]['payloads'], self.latest_data['stages'][0]['payloads'])
        self.assertFalse(self.dispatch(True, rest)['halted'])
        self.outcome(); self.engine.tick()
        self.assertEqual(self.ledger().request_contract(), new_contract(version=4))
        self.assertEqual(self.codex.calls, 2)

    def test_changed_acceptance_cannot_enter_the_original_handoff(self):
        value = self.data(mixed=True)
        first = value['stages'][0]
        raw = changed_catalog(base64.b64decode(first['payloads'][REG]), 'contract')
        payload(first, REG, raw)
        self.assertTrue(self.dispatch(True, value)['halted'])
        self.assertIsNone(self.ledger().output_kind())
        self.assertEqual(self.ledger().current()['sha'], self.seed['sha256'])
        self.assertEqual(self.ledger().request_contract(), new_contract(version=4))

    def test_open_catalog_targets_are_immutable_even_with_new_self_consistent_hashes(self):
        self.assertFalse(self.dispatch(True)['halted'])
        self.outcome(completed=0, dirty=False); self.engine.tick()
        rest = self.correction()
        changed = deepcopy(rest)
        first = changed['stages'][0]
        new_spec = b'Different normative decision\n'
        payload(first, SPEC, new_spec)
        payload(first, REG, rebind(self.files[REG], new_spec))
        fact = patch_package(self.exchange / 'changed-catalog-target.zip', changed)
        with self.assertRaises(ControlError):
            verify_handoff(self.engine, self.following, fact, self.ledger().request_contract(), MIXED)
        Path(fact['path']).unlink()
        self.assertFalse(self.dispatch(True, rest)['halted'])
        self.outcome(); self.engine.tick()
        self.assertEqual(self.ledger().request_contract(), new_contract(version=4))
