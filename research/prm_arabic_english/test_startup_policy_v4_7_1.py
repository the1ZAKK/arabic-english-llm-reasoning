"""Pure stdlib/fabricated fixtures: no Torch imports, weights or GPU calls."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import gpu_fit_worker_v4_7 as old_worker
import startup_policy_v4_7_1 as policy
import startup_probe_v4_7_1 as probe
from test_gpu_fit_v4_7 import fake_plan

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_startup_probe_windows_v4_7_1 as package

SNAPSHOT = ROOT / 'research/gpu_fit_startup_v4_7_1/evidence/cpython_3119_platform.py'
SNAPSHOT_SHA = '4a3cc68ba7354f8d5cc28c55315a7d77b77dcdbbaa3a092572a636b5fb5b6938'


def fixture_action(mode, root):
    """Each irreversible audit-hook test is isolated in a fresh stdlib child."""
    root = Path(root); root.mkdir(exist_ok=False); (root / 'code').mkdir()
    model = root / 'fake.pt'; model.write_bytes(b'FAKE, NOT A TENSOR')
    snapshot = None
    if mode in ('baseline', 'compat'):
        if hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest() != SNAPSHOT_SHA:
            raise AssertionError('Pinned CPython source changed')
        spec = importlib.util.spec_from_file_location('cpython_platform_fixture', SNAPSHOT)
        snapshot = importlib.util.module_from_spec(spec); spec.loader.exec_module(snapshot)
        class WinVersion(tuple):
            platform_version = (10, 0, 26100)
            service_pack_major = 0; product_type = 1
        sys.getwindowsversion = lambda: WinVersion((10, 0, 26100, 2, ''))
        snapshot.sys = types.SimpleNamespace(platform='win32')
        snapshot.os = types.SimpleNamespace(environ={'PROCESSOR_ARCHITECTURE': 'AMD64'})
        snapshot._node = lambda: 'SYNTHETIC-HOST'
        snapshot._uname_cache = None
        def fake_version_command(cmd, **kwargs):
            # Exercise the REAL pinned stdlib fallback code and REAL audit hooks.
            # Never execute cmd.exe, even on a native Windows runner.
            sys.audit('subprocess.Popen', 'cmd.exe', ['cmd.exe', '/c', cmd], None,
                      {'PRIVATE_ENV_SECRET': 'MUST_NOT_BE_CAPTURED'})
            raise AssertionError('A denied process was unexpectedly allowed')
        subprocess.check_output = fake_version_command
    if mode != 'baseline':
        policy.install(root)
    old_worker.sandbox(root)  # The approved guard itself remains unchanged.
    if mode == 'baseline':
        try:
            snapshot.machine()
        except RuntimeError as exc:
            assert str(exc) == 'Network/process creation blocked during synthetic fit'
            print('BASELINE REPRODUCED: uncaught RuntimeError before machine metadata')
            return
        raise AssertionError('Baseline failure disappeared')
    if mode == 'compat':
        assert snapshot.machine() == 'AMD64'
        assert snapshot.version() == '10.0.26100'
        rows = [json.loads(p.read_bytes()) for p in sorted((root / 'denied_actions_private').glob('*.json'))]
        assert len(rows) == 3 and all(r['exception'] == 'PermissionError' for r in rows)
        assert all(policy.public_event(r)['windows_version_query_caller'] for r in rows)
        assert 'MUST_NOT_BE_CAPTURED' not in json.dumps(rows)
        print('COMPATIBILITY VERIFIED: native metadata fallback, all three process attempts denied')
        return
    if mode == 'process':
        marker = root / 'MUST_NOT_EXIST'
        try:
            subprocess.run([sys.executable, '-c', 'open("MUST_NOT_EXIST","w").close()'], check=True)
        except PermissionError:
            assert not marker.exists(); print('PROCESS CREATION DENIED BEFORE LAUNCH'); return
        raise AssertionError('Process creation allowed')
    if mode == 'network':
        for name in policy.NETWORK_EVENTS:
            try:
                sys.audit(name, 'SYNTHETIC_ADDRESS')
            except RuntimeError:
                continue
            raise AssertionError('Network event allowed: ' + name)
        print('ALL NETWORK EVENTS DENIED'); return
    if mode == 'files':
        for target in (root.parent / 'OUTSIDE', root / 'code/NO_WRITE'):
            try:
                target.write_text('FORBIDDEN', encoding='utf-8')
            except RuntimeError:
                assert not target.exists(); continue
            raise AssertionError('Protected write allowed')
        try:
            model.read_bytes()
        except RuntimeError as exc:
            assert str(exc) == 'startup_model_file_access_denied'
            print('MODEL READ AND PROTECTED WRITES DENIED'); return
        raise AssertionError('Model file read allowed')
    raise AssertionError('Unknown synthetic mode')


class GuardTests(unittest.TestCase):
    def run_case(self, mode, expected):
        with tempfile.TemporaryDirectory() as temp:
            report = Path(temp) / 'report'
            result = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()),
                '--synthetic-fixture', mode, str(report)], capture_output=True, text=True, cwd=temp)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn(expected, result.stdout)

    def test_pinned_cpython_windows_startup_reproduces_the_reported_guard_error(self):
        self.run_case('baseline', 'BASELINE REPRODUCED')

    def test_permission_error_keeps_denials_and_allows_exact_native_fallback(self):
        self.run_case('compat', 'COMPATIBILITY VERIFIED')

    def test_process_never_launches_on_native_windows_or_linux(self):
        self.run_case('process', 'PROCESS CREATION DENIED')

    def test_network_denials_remain_strict(self):
        self.run_case('network', 'ALL NETWORK EVENTS DENIED')

    def test_old_write_boundary_and_new_zero_model_read_boundary_hold(self):
        self.run_case('files', 'MODEL READ AND PROTECTED WRITES DENIED')

    def test_public_evidence_cannot_expose_private_arguments_or_paths(self):
        row = {'event': 'subprocess.Popen', 'exception': 'PermissionError',
            'argv_private': 'SECRET', 'executable_private': 'C:/PRIVATE/name.exe',
            'frames_private': [{'module_private': 'torch.private', 'file_private': 'C:/PRIVATE',
                'function_private': 'PRIVATE_FUNCTION', 'line': 1},
                {'module_private': 'platform', 'function_private': '_syscmd_ver'}]}
        result = policy.public_event(row); text = json.dumps(result)
        self.assertNotIn('PRIVATE', text); self.assertNotIn('SECRET', text)
        self.assertTrue(result['windows_version_query_caller'])
        self.assertEqual(result['caller_groups'], ['torch', 'stdlib.platform'])

    def test_package_preserves_all_approved_v47_sources_and_reproduces(self):
        release, _, _ = probe.capsule()
        self.assertEqual(probe.frozen.digest(probe.frozen.capsule()[0]), probe.OLD_RELEASE)
        p = ROOT / 'research/prm_arabic_english' / package.NAME
        self.assertEqual(package.render(), p.read_bytes())
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), p.with_suffix('.cmd.sha256').read_text().split()[0])
        self.assertEqual(release, package.release(package.source_data()))

    def test_source_tamper_is_rejected_before_any_import_probe(self):
        original = probe.resource
        with patch.object(probe, 'resource', side_effect=lambda n: original(n) + (b' ' if n == 'startup_policy_v4_7_1.py' else b'')):
            with self.assertRaisesRegex(ValueError, 'startup_source_identity_changed'): probe.capsule()

    def test_no_live_probe_runs_in_ci(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'probe.pyz'; path.write_bytes(package.payload())
            env = os.environ | {'CI': 'true', 'GITHUB_ACTIONS': 'true'}
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(path)], env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0); self.assertIn('BLOCKED IN CI', result.stderr)

    def test_probe_worker_has_no_model_dispatch_or_download_path(self):
        p = ROOT / 'research/prm_arabic_english/startup_probe_worker_v4_7_1.py'
        tree = ast.parse(p.read_bytes())
        methods = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertEqual(methods.count('imports_and_device'), 1)
        self.assertFalse(set(methods) & {'operate', 'load_condition', 'load_tokenizer', 'from_pretrained',
            'generate', 'forward', 'backward', 'train', 'fit', 'download', 'snapshot_download'})


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name) / 'ArabicPRM'; self.parent.mkdir()
        fit = self.parent / 'gpu-fit-initial'; (fit / 'reports').mkdir(parents=True)
        self.old_report = fit / 'reports' / ('a' * 32); self.old_report.mkdir()
        self.old_plan = fake_plan()
        patcher = patch.object(probe, 'EXPECTED_FAILED_PLAN', probe.frozen.digest(self.old_plan))
        patcher.start(); self.addCleanup(patcher.stop)
        self.old_approval = probe.frozen.approval(self.old_plan, 'SYNTHETIC fixture',
            probe.datetime.now(probe.timezone.utc).isoformat())
        probe.frozen.setup.write_new(self.old_report / 'plan_private.json', self.old_plan)
        probe.frozen.claim(fit, self.old_report, self.old_plan, self.old_approval)
        probe.frozen.status(self.old_report, self.old_plan, 'fit_failed_or_interrupted_preserve_claim')
        self.context = probe.old_context(self.parent)
        self.release, self.data, _ = probe.capsule(); self.plan = probe.make_plan(self.context, self.release)
        self.root = self.parent / 'startup-diagnostic-v4-7-1'; (self.root / 'reports').mkdir(parents=True)
        self.report = self.root / 'reports/new'; self.report.mkdir()

    def verify(self):
        probe.verify_original(self.context)

    def test_original_fit_claim_approval_and_empty_ledger_are_preserved(self):
        self.verify()
        self.assertEqual(self.context['snapshot_private']['claim_sha256'],
                         probe.frozen.setup.sha(self.parent / 'gpu-fit-initial/execution_claim.json'))
        self.assertFalse(probe.frozen.Ledger(self.old_report / 'ledger', self.old_plan).read())

    def test_any_old_claim_or_record_change_stops_diagnosis(self):
        (self.old_report / 'unexpected.txt').write_text('changed', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'original_fit_records_changed'): self.verify()

    def test_probe_scope_cannot_add_model_operations_or_multiple_probes(self):
        probe.validate_plan(self.plan, self.release)
        for limits in (probe.LIMITS | {'model_loads': 1}, probe.LIMITS | {'maximum_import_probes': 2},
                       probe.LIMITS | {'forward_passes': 1}, probe.LIMITS | {'downloads': 1}):
            with self.assertRaises(ValueError): probe.validate_plan(self.plan | {'limits': limits}, self.release)

    def test_old_fit_approval_cannot_authorize_model_free_probe(self):
        with self.assertRaises(ValueError): probe.validate_approval(self.old_approval, self.plan)

    def test_cancellation_is_zero_imports_and_creates_no_probe_claim(self):
        result = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: '', identity=lambda: self.fail('identity before consent'), guard=lambda: None,
            verify=self.verify, probe=lambda *_: self.fail('probe before consent'))
        self.assertEqual(result['status'], 'cancelled_zero_import_probes')
        self.assertFalse((self.root / 'probe_claim.json').exists()); self.verify()

    def test_separate_one_shot_probe_cannot_be_renewed_or_touch_old_fit(self):
        called = []
        def fake(report, plan):
            called.append('SYNTHETIC_IMPORT_PROBE'); return {'status': 'ok', 'model_operations': 0}
        result = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: 'AUTHORIZE STARTUP ' + probe.frozen.digest(self.plan)[:12],
            identity=lambda: 'SYNTHETIC fixture', guard=lambda: None, verify=self.verify, probe=fake)
        self.assertEqual(called, ['SYNTHETIC_IMPORT_PROBE'])
        self.assertEqual(result['model_operations'], 0); self.assertFalse(result['model_fit_demonstrated'])
        self.assertTrue((self.parent / 'gpu-fit-initial/execution_claim.json').exists()); self.verify()
        other = self.root / 'reports/other'; other.mkdir()
        with self.assertRaisesRegex(ValueError, 'existing_startup_probe_claim'):
            probe.consent(self.root, other, self.plan, self.release, self.data, guard=lambda: None,
                          confirm=lambda _: self.fail('renewal prompt'))

    def test_failed_probe_keeps_both_claims_and_never_retries(self):
        def fail(*args): raise RuntimeError('SYNTHETIC_FAILURE')
        result = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: 'AUTHORIZE STARTUP ' + probe.frozen.digest(self.plan)[:12],
            identity=lambda: 'SYNTHETIC fixture', guard=lambda: None, verify=self.verify, probe=fail)
        self.assertEqual(result['status'], 'startup_probe_stopped_preserve_claim')
        self.assertTrue((self.root / 'probe_claim.json').exists()); self.verify()

    def test_non_audit_import_failure_has_safe_type_without_claiming_a_denied_event(self):
        def fail_without_denial(*args):
            return {'status': 'blocked_or_failed', 'model_operations': 0, 'error_type': 'ImportError',
                    'error_private': 'PRIVATE USER PATH AND MESSAGE'}
        result = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: 'AUTHORIZE STARTUP ' + probe.frozen.digest(self.plan)[:12],
            identity=lambda: 'SYNTHETIC fixture', guard=lambda: None, verify=self.verify, probe=fail_without_denial)
        self.assertEqual(result['status'], 'startup_probe_failed_no_model_fit')
        self.assertEqual(result['probe_error_type'], 'ImportError')
        self.assertFalse(result['denied_actions'])
        self.assertNotIn('PRIVATE USER', json.dumps(result)); self.verify()


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--synthetic-fixture':
        fixture_action(sys.argv[2], sys.argv[3])
    else:
        unittest.main()
