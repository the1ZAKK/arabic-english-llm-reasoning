"""Model-free contracts, budgets, metadata and immutable package regression tests."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock
import zipfile

import memory_fit_v4_12 as controller
import memory_mmap_v4_12 as memory
import checkpoint_fit_v4_9_2 as fit
import gpu_fit_worker_v4_7 as protocol
import fit_failure_evidence_v4_10 as evidence
from test_checkpoint_compat_v4_6 import checkpoint, state
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
import build_memory_fit_windows_v4_12 as package


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)/'ArabicPRM'; self.root = self.parent/controller.NAMESPACE
        self.report = self.root/'reports'/('a'*32); self.report.mkdir(parents=True)
        self.plan = controller.proposal(controller.capsule()[0])
        controller.record(self.report/'plan_private.json', self.plan)
        controller.record(self.report/'request_PENDING.json', {'approved': False,
            'plan_sha256': controller.digest(self.plan), 'authorized_operations': 0})
        controller.record(self.report/'closed_history_snapshot_private.json', {'SYNTHETIC': True})
        self.env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.parent.parent)})
        self.env.start(); self.addCleanup(self.env.stop)
        for name in ('actual_identity', 'hardware_preflight'):
            p = patch.object(fit.frozen, name, return_value='SYNTHETIC'); p.start(); self.addCleanup(p.stop)
        self.host = lambda: {'available_physical_bytes': 6*memory.GIB, 'commit_headroom_bytes': 8*memory.GIB}

    def run_fit(self, child, answer=None, plan=None, host=None):
        return controller.execute(self.root, self.report, SimpleNamespace(evidence=evidence), fit, plan or self.plan,
            confirm=lambda _: 'AUTHORIZE MEMORY FIT '+controller.digest(self.plan)[:12] if answer is None else answer,
            guard=lambda: None, context=lambda *_: {'SYNTHETIC': True}, host=host or self.host, child=child)

    def complete(self, report, old, plan, runtime):
        controller.record(report/'worker_authorization_private.json', {'plan_sha256': controller.digest(plan),
            'token_sha256': hashlib.sha256(b'SYNTHETIC').hexdigest()})
        with patch.object(controller, 'verify_prepared', return_value=old):
            controller.worker_startup(report, 'SYNTHETIC', None, fit, plan)
        ledger = fit.Ledger(report/'ledger', plan)
        class Engine:
            inputs = {32: [1]*32, 1024: [1]*1024}
            def operate(self, op): return {'SYNTHETIC': True}
        def emit(kind, **fields):
            self.assertEqual(kind, 'outcome'); ledger.finish(fields['operation'], fields['result'])
        protocol.execute(Engine(), ledger, request=ledger.reserve, emit=emit)

    def test_actual_controller_claim_and_worker_contract_complete_seven_once(self):
        self.assertEqual(self.run_fit(self.complete), 0)
        share = controller.load(self.report/'execution_share_status.json')
        self.assertEqual(share['completed_operations'], list(controller.OPS))
        self.assertEqual(share['reservations_consumed'], 7); self.assertTrue(share['model_fit_demonstrated'])
        self.assertEqual(share['generation_requests'], 0); self.assertEqual(share['scoring_cells'], 0)
        with self.assertRaisesRegex(ValueError, 'budget_exhausted'):
            fit.Ledger(self.report/'ledger', self.plan).reserve('tokenizer_load', {})
        before = fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError, 'no_retry'): self.run_fit(lambda *_: self.fail('retry'))
        self.assertEqual(before, fit.setup.environment_files(self.root))

    def test_cancellation_is_zero_claims_and_zero_reservations(self):
        self.assertEqual(self.run_fit(lambda *_: self.fail('cancelled'), answer='CANCEL'), 0)
        self.assertFalse((self.root/'execution_claim.json').exists()); self.assertFalse((self.report/'ledger').exists())

    def test_failure_preserves_two_spent_reservations_no_forward(self):
        def fail(report, old, plan, runtime):
            ledger = fit.Ledger(report/'ledger', plan)
            for op, outcome in (('tokenizer_load', 'ok'), ('base_load', 'failed')):
                charge = ledger.reserve(op, {}); ledger.dispatch(op, charge); ledger.finish(op, {'status': outcome})
            raise RuntimeError('SYNTHETIC base failure')
        self.assertEqual(self.run_fit(fail), 1)
        share = controller.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'], 2); self.assertEqual(share['completed_operations'], ['tokenizer_load'])
        with self.assertRaisesRegex(ValueError, 'previous_operation'):
            fit.Ledger(self.report/'ledger', self.plan).reserve('base_forward_32', {})

    def test_changed_plan_or_pending_request_stops_before_claim(self):
        for change in ({'schema': 'wrong'}, {'limits': dict(self.plan['limits'], maximum_reservations=8)}):
            with self.assertRaisesRegex(ValueError, 'plan_changed'): self.run_fit(self.complete, plan=self.plan|change)
        (self.report/'request_PENDING.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'pending_changed'): self.run_fit(self.complete)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_commit_and_physical_gates_are_independent(self):
        for host, error in (({'available_physical_bytes': 5*memory.GIB, 'commit_headroom_bytes': 20*memory.GIB}, 'physical_ram'),
                            ({'available_physical_bytes': 10*memory.GIB, 'commit_headroom_bytes': 7*memory.GIB}, 'windows_commit')):
            with self.assertRaisesRegex(ValueError, error): self.run_fit(self.complete, host=lambda: host)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_changed_worker_schema_plan_nonce_and_scope_are_rejected(self):
        def child(report, old, plan, runtime):
            token = 'SYNTHETIC'
            controller.record(report/'worker_authorization_private.json', {'plan_sha256': controller.digest(plan),
                'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
            p = self.root/'execution_claim.json'; good = p.read_bytes(); value = json.loads(good)
            for change in ({'schema': 'arabicprm-one-base-load-claim-v4.11'}, {'plan_sha256': '0'*64}, {'extra': True}):
                p.write_text(json.dumps(value|change))
                with self.assertRaisesRegex(ValueError, 'claim_mismatch'):
                    controller.worker_startup(report, token, None, fit, plan)
            p.write_bytes(good)
            with self.assertRaisesRegex(ValueError, 'worker_token'):
                controller.worker_startup(report, 'WRONG', None, fit, plan)
            raise KeyboardInterrupt()
        self.assertEqual(self.run_fit(child), 1)
        self.assertTrue((self.root/'execution_claim.json').exists())

    def test_actual_runner_launch_failure_is_not_retried(self):
        old = {'runtime_private': {'python_private': sys.executable}}
        def child(report, _, plan, runtime):
            with patch.object(subprocess, 'Popen', side_effect=OSError('SYNTHETIC launch')) as launch:
                with self.assertRaises(OSError): controller.run_worker(report, old, plan, runtime)
                self.assertEqual(launch.call_count, 1)
            raise RuntimeError('SYNTHETIC launch closed')
        self.assertEqual(self.run_fit(child), 1)
        self.assertTrue((self.root/'execution_claim.json').exists())

    def test_completed_fit_seals_sources_outcomes_and_claim_before_share(self):
        self.assertEqual(self.run_fit(self.complete), 0)
        self.assertTrue(controller.verify_completion(self.root, self.report, fit, self.plan))
        self.assertTrue(controller.load(self.report/'execution_share_status.json')['completion_seal_verified'])
        p = self.report/'ledger/00-outcome.json'; raw = p.read_bytes()
        p.write_text(json.dumps({'charge_sha256': controller.load(p)['charge_sha256'],
            'result': {'status': 'ok', 'details_private': {'SYNTHETIC_CHANGED': True}}}))
        with self.assertRaisesRegex(ValueError, 'completion_evidence_changed'):
            controller.verify_completion(self.root, self.report, fit, self.plan)
        p.write_bytes(raw)
        p = self.root/'completion_anchor.json'; p.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'anchor_changed'):
            controller.verify_completion(self.root, self.report, fit, self.plan)

    def test_failure_summary_keeps_allocator_bytes_but_never_private_text(self):
        controller.record(self.report/'load_exception_private.json', {'nodes': [
            {'type_private': 'RuntimeError', 'message_private': 'PRIVATE_PATH DefaultCPUAllocator: not enough memory: you tried to allocate 3087316992 bytes.'}]})
        value = controller.public_failure(self.report, SimpleNamespace(evidence=evidence))
        self.assertTrue(value['cpu_allocation_failure'])
        self.assertEqual(value['allocation_requested_bytes'], [3087316992])
        self.assertNotIn('PRIVATE_PATH', json.dumps(value))


class MetadataTests(unittest.TestCase):
    def test_storage_audit_uses_only_existing_metadata_validator(self):
        with tempfile.TemporaryDirectory() as temp:
            p = checkpoint(Path(temp)/'synthetic.bin', state())
            original = zipfile.ZipFile.open
            def read(archive, member, *a, **k):
                name = member if isinstance(member, str) else member.filename
                if '/data/' in name: self.fail('storage data read')
                return original(archive, member, *a, **k)
            with patch.object(zipfile.ZipFile, 'open', read): layout = memory.storage_layout(p)
            self.assertEqual(layout['unique_storages'], 2); self.assertEqual(layout['storage_payloads_read'], 0)

    def test_arbitrary_source_fails_closed_before_ast_compilation(self):
        with self.assertRaisesRegex(ValueError, 'source_mismatch'):
            memory.project(b'def load_state_dict(*a, **k): pass\n')

    def test_hash_bound_engine_leaves_head_and_forward_methods_inherited(self):
        class Old:
            def restore_condition_head(self): pass
            def forward(self): pass
        cls = memory.engine_class(type('Backend', (), {'Engine': Old}), Path('.'))
        self.assertIs(cls.restore_condition_head, Old.restore_condition_head)
        self.assertIs(cls.forward, Old.forward)


class PackageTests(unittest.TestCase):
    def test_release_plan_and_launcher_reproduce_without_ancestor_edits(self):
        release, data = controller.capsule()
        self.assertEqual((release, data), package.contents())
        self.assertEqual(package.render(), (package.DIRECTORY/package.NAME).read_bytes())
        self.assertEqual(controller.proposal(release), controller.load(package.DIRECTORY/'proposal.json'))
        self.assertEqual(hashlib.sha256(data['approved_base_load_v4_11.pyz']).hexdigest(),
                         hashlib.sha256(package.old.payload()).hexdigest())

    def test_plain_staged_and_zip_selfcheck_and_ci_stop_import_no_ML(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); zipped = root/'new.pyz'; zipped.write_bytes(package.payload())
            code = root/'code'; code.mkdir(); release, data = controller.capsule()
            for name, raw in data.items(): (code/name).write_bytes(raw)
            (code/'release.json').write_text(json.dumps(release))
            env = os.environ|{'CI': 'true', 'GITHUB_ACTIONS': 'true', 'LOCALAPPDATA': str(root/'empty')}
            for entry in (zipped, code/'memory_fit_v4_12.py'):
                run = subprocess.run([sys.executable, '-I', '-S', '-B', str(entry), '--self-check'],
                    capture_output=True, text=True, env=env)
                self.assertEqual(run.returncode, 0, run.stderr); self.assertIn('SOURCE VERIFIED', run.stdout)
                run = subprocess.run([sys.executable, '-I', '-S', '-B', str(entry)], capture_output=True, text=True, env=env)
                self.assertNotEqual(run.returncode, 0); self.assertIn('BLOCKED IN CI', run.stderr)
            # Exercise the real nested frozen-capsule imports, not just hashing.
            code_text = "import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import memory_fit_v4_12 as c; old,fit=c.dependencies(Path(sys.argv[1]).parent); assert 'torch' not in sys.modules; print('FROZEN DEPENDENCIES VERIFIED')"
            run = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code_text, str(code)],
                capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stderr); self.assertIn('DEPENDENCIES VERIFIED', run.stdout)
            self.assertFalse((root/'empty').exists())


if __name__ == '__main__': unittest.main()
