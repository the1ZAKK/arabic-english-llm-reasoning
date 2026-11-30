"""Pinned source and fabricated runtimes only. No ML library imports or models."""
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import gpu_fit_worker_v4_7 as original_worker
import startup_policy_v4_7_1 as policy
import startup_probe_v4_7_1 as previous
import startup_probe_v4_7_2 as probe
import startup_projection_v4_7_2 as projection
import test_startup_policy_v4_7_1 as old_tests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_startup_projection_windows_v4_7_2 as package
SNAPSHOT = ROOT / 'research/gpu_fit_startup_v4_7_2/evidence/bnb_0482_backend_utils.py'


def fake_modules():
    def tensor(values, **kwargs):
        return {'values': values, **kwargs}  # Plain Python data, never a tensor.
    torch = types.ModuleType('torch'); torch.tensor = tensor; torch.float32 = 'FAKE_FLOAT32'
    torch.__version__ = '2.8.0+cu126'
    torch.version = types.SimpleNamespace(cuda='12.6', hip=None)
    torch._C = types.SimpleNamespace(_has_xpu=False)
    packing = types.ModuleType('packaging'); version = types.ModuleType('packaging.version')
    version.parse = lambda x: x; packing.version = version
    bnb = types.ModuleType('bitsandbytes'); bnb.__path__ = []
    backends = types.ModuleType('bitsandbytes.backends'); backends.__path__ = []
    return {'torch': torch, 'packaging': packing, 'packaging.version': version,
            'bitsandbytes': bnb, 'bitsandbytes.backends': backends}


def fixture_action(mode, directory):
    root = Path(directory); root.mkdir(exist_ok=False); (root / 'code').mkdir()
    source = SNAPSHOT.read_bytes()
    assert hashlib.sha256(source).hexdigest() == projection.SOURCE_SHA256
    modules = fake_modules(); sys.modules.update(modules)
    # Prevent an installed Triton from entering an entirely synthetic fixture.
    sys.modules['triton'] = None
    if mode in ('original', 'projected'):
        policy.install(root); original_worker.sandbox(root)
        if mode == 'original':
            try:
                exec(compile(source, 'pinned_bnb_fixture.py', 'exec'), {'__name__': 'bitsandbytes.backends.utils'})
            except PermissionError as exc:
                assert str(exc) == 'startup_process_creation_denied_no_launch'
                print('PINNED GAUDI IMPORT FAILURE REPRODUCED; NO PROCESS LAUNCHED'); return
            raise AssertionError('Unprojected Gaudi query unexpectedly succeeded')
        namespace = {'__name__': 'bitsandbytes.backends.utils'}
        exec(compile(projection.project(source), 'projected_bnb_fixture.py', 'exec'), namespace)
        assert namespace['GAUDI_SW_VER'] is None
        assert len(namespace['_NF4_QUANT_TABLE']['values']) == 16
        assert len(namespace['_FP4_QUANT_TABLE']['values']) == 16
        assert not list((root / 'denied_actions_private').glob('*.json'))
        # The function itself is unchanged and still denied if called explicitly.
        try:
            namespace['get_gaudi_sw_version']()
        except PermissionError:
            print('EXACT PROJECTION SKIPS GAUDI IMPORT QUERY; PROCESS DENIAL STILL HOLDS'); return
        raise AssertionError('Explicit Gaudi subprocess escaped the guard')
    raise AssertionError('Unknown fixture mode')


class ProjectionTests(unittest.TestCase):
    def run_case(self, mode, expected):
        with tempfile.TemporaryDirectory() as temp:
            r = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()),
                '--synthetic-fixture', mode, str(Path(temp) / 'report')],
                cwd=temp, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(expected, r.stdout)

    def test_exact_upstream_gaudi_query_reproduces_denied_startup(self):
        self.run_case('original', 'PINNED GAUDI IMPORT FAILURE REPRODUCED')

    def test_projection_preserves_quantization_tables_and_process_denial(self):
        self.run_case('projected', 'EXACT PROJECTION SKIPS GAUDI IMPORT QUERY')

    def test_only_one_ast_assignment_changes_in_verified_source(self):
        source = SNAPSHOT.read_bytes(); output = projection.project(source)
        self.assertEqual(output, source.replace(projection.ORIGINAL, projection.PROJECTED, 1))
        a = ast.parse(source); b = ast.parse(output)
        a.body[-1].value = ast.Constant(value=None)
        self.assertEqual(ast.dump(a), ast.dump(b))
        self.assertEqual(hashlib.sha256(source).hexdigest(), projection.SOURCE_SHA256)

    def test_modified_or_unexpected_source_is_never_projected(self):
        for source in (SNAPSHOT.read_bytes() + b'\n', b'GAUDI_SW_VER = other_query()\n',
                       SNAPSHOT.read_bytes().replace(b'0.696192', b'0.666666')):
            with self.assertRaisesRegex(ValueError, 'gaudi_projection_source_mismatch'):
                projection.project(source)

    def test_preparation_checks_installed_bytes_without_library_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'Lib/site-packages/bitsandbytes/backends/utils.py'
            source.parent.mkdir(parents=True); source.write_bytes(SNAPSHOT.read_bytes())
            before = set(sys.modules)
            evidence = projection.inspect_installed(temp)
            self.assertEqual(evidence['source_sha256'], projection.SOURCE_SHA256)
            self.assertEqual(evidence['library_imports'], 0)
            self.assertEqual(source.read_bytes(), SNAPSHOT.read_bytes())
            self.assertEqual(set(sys.modules), before)
            source.write_bytes(source.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'source_mismatch'):
                projection.inspect_installed(temp)

    def test_profile_requires_exact_windows_cuda_build_and_excludes_hip_xpu(self):
        modules = fake_modules(); torch = modules['torch']
        with patch.dict(sys.modules, modules), patch.object(sys, 'platform', 'win32'), \
                patch.object(sys, 'version_info', (3, 11, 9)), \
                patch.object(projection.importlib.metadata, 'version', return_value='0.48.2'):
            projection.check_profile()
            for obj, field, wrong in ((torch.version, 'cuda', '12.8'), (torch.version, 'hip', '6.4'),
                                     (torch._C, '_has_xpu', True), (torch, '__version__', '2.8.0+cpu')):
                with patch.object(obj, field, wrong), self.assertRaisesRegex(ValueError, 'unsupported_profile'):
                    projection.check_profile()
            with patch.object(sys, 'platform', 'linux'), self.assertRaisesRegex(ValueError, 'unsupported_profile'):
                projection.check_profile()

    def test_import_projection_is_one_module_and_never_writes_installed_source(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp); source = folder / 'utils.py'; source.write_bytes(SNAPSHOT.read_bytes())
            report = folder / 'report'; report.mkdir()
            modules = fake_modules(); modules['bitsandbytes.backends'].__path__ = [str(folder)]
            finder = projection.ProjectionFinder(source, report)
            self.assertIsNone(finder.find_spec('other.module'))
            with patch.dict(sys.modules, modules | {'triton': None}), \
                    patch.object(projection, 'check_profile'), patch.object(sys, 'meta_path', [finder] + sys.meta_path):
                imported = importlib.import_module(projection.MODULE)
                self.assertIsNone(imported.GAUDI_SW_VER)
                self.assertEqual(source.read_bytes(), SNAPSHOT.read_bytes())
                self.assertTrue((report / 'gaudi_projection_completed.json').is_file())
                with self.assertRaisesRegex(ValueError, 'reload_forbidden'):
                    finder.find_spec(projection.MODULE, [str(folder)], target=imported)
            self.assertFalse((folder / '__pycache__').exists())

    def test_wrong_import_origin_and_preimported_module_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp); (folder / 'utils.py').write_bytes(SNAPSHOT.read_bytes())
            finder = projection.ProjectionFinder(folder / 'different.py', folder)
            with self.assertRaisesRegex(ValueError, 'import_origin_mismatch'):
                finder.find_spec(projection.MODULE, [str(folder)])
        with patch.dict(sys.modules, {projection.MODULE: types.ModuleType(projection.MODULE)}):
            with self.assertRaisesRegex(ValueError, 'already_imported'):
                projection.install(Path('UNUSED'))

    def test_both_previous_releases_are_unchanged_and_new_capsule_reproduces(self):
        self.assertEqual(probe.frozen.digest(previous.capsule()[0]), probe.PREVIOUS_RELEASE)
        self.assertEqual(probe.frozen.digest(probe.frozen.capsule()[0]), probe.OLD_RELEASE)
        self.assertEqual(probe.capsule()[0], package.release(package.source_data()))
        p = ROOT / 'research/prm_arabic_english' / package.NAME
        self.assertEqual(package.render(), p.read_bytes())
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), p.with_suffix('.cmd.sha256').read_text().split()[0])

    def test_source_tampering_and_ci_model_free_execution_are_blocked(self):
        original = probe.resource
        with patch.object(probe, 'resource', side_effect=lambda n: original(n) + (b' ' if n == 'startup_projection_v4_7_2.py' else b'')):
            with self.assertRaisesRegex(ValueError, 'startup_source_identity_changed'):
                probe.capsule()
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'probe.pyz'; p.write_bytes(package.payload())
            r = subprocess.run([sys.executable, '-I', '-S', '-B', str(p)], capture_output=True, text=True,
                               env=os.environ | {'CI': 'true', 'GITHUB_ACTIONS': 'true'})
            self.assertNotEqual(r.returncode, 0); self.assertIn('BLOCKED IN CI', r.stderr)

    def test_worker_has_only_one_import_device_call_and_no_model_operation_path(self):
        tree = ast.parse((ROOT / 'research/prm_arabic_english/startup_probe_worker_v4_7_2.py').read_bytes())
        calls = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertEqual(calls.count('imports_and_device'), 1)
        self.assertFalse(set(calls) & {'operate', 'load_condition', 'load_tokenizer', 'from_pretrained',
            'generate', 'forward', 'backward', 'train', 'fit', 'download', 'snapshot_download'})


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.old = old_tests.ScopeTests(); self.old.setUp(); self.addCleanup(self.old.doCleanups)
        self.old.report = self.old.root / 'reports' / ('b' * 32); self.old.report.mkdir()
        probe.frozen.setup.write_new(self.old.report / 'startup_plan_private.json', self.old.plan)
        answer = 'AUTHORIZE STARTUP ' + probe.frozen.digest(self.old.plan)[:12]
        previous.consent(self.old.root, self.old.report, self.old.plan, self.old.release, self.old.data,
            confirm=lambda _: answer, identity=lambda: 'SYNTHETIC fixture', guard=lambda: None,
            verify=self.old.verify, probe=lambda *_: {'status': 'blocked_or_failed', 'model_operations': 0,
                'error_type': 'PermissionError', 'error_private': 'startup_process_creation_denied_no_launch'})
        for name, value in (('EXPECTED_FAILED_PLAN', probe.frozen.digest(self.old.old_plan)),
                            ('EXPECTED_PREVIOUS_STARTUP_PLAN', probe.frozen.digest(self.old.plan))):
            p = patch.object(probe, name, value); p.start(); self.addCleanup(p.stop)
        self.context = probe.old_context(self.old.parent)
        self.root = self.old.parent / 'startup-projection-v4-7-2'; (self.root / 'reports').mkdir(parents=True)
        self.report = self.root / 'reports' / ('c' * 32); self.report.mkdir()
        self.release, self.data, _ = probe.capsule(); self.plan = probe.make_plan(self.context, self.release)

    def verify(self):
        probe.verify_original(self.context)

    def test_both_claims_and_all_original_reports_are_preserved(self):
        self.verify()
        (self.old.report / 'NEW_UNEXPECTED_FILE').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'previous_startup_records_changed'):
            self.verify()

    def test_scope_cannot_add_models_allow_subprocesses_or_change_projection(self):
        probe.validate_plan(self.plan, self.release)
        for changes in ({'limits': probe.LIMITS | {'model_loads': 1}},
                        {'limits': probe.LIMITS | {'allowed_library_subprocesses': 1}},
                        {'limits': probe.LIMITS | {'maximum_import_probes': 2}},
                        {'projection': projection.SPEC | {'source_sha256': '0' * 64}}):
            with self.assertRaises(ValueError): probe.validate_plan(self.plan | changes, self.release)

    def test_old_approval_is_invalid_and_cancellation_creates_no_new_claim(self):
        with self.assertRaises(ValueError):
            probe.validate_approval(probe.frozen.load(self.old.report / 'startup_approval_private.json'), self.plan)
        r = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: '', identity=lambda: self.fail('identity before consent'), guard=lambda: None,
            verify=self.verify, probe=lambda *_: self.fail('probe before consent'))
        self.assertEqual(r['status'], 'cancelled_zero_import_probes')
        self.assertFalse((self.root / 'probe_claim.json').exists()); self.verify()

    def test_new_one_shot_failure_does_not_renew_either_previous_claim(self):
        calls = []
        def fail(*_):
            calls.append(1)
            return {'status': 'blocked_or_failed', 'model_operations': 0,
                    'error_type': 'ValueError', 'error_private': 'gaudi_projection_source_mismatch'}
        answer = 'AUTHORIZE STARTUP PATCH ' + probe.frozen.digest(self.plan)[:12]
        result = probe.consent(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: answer, identity=lambda: 'SYNTHETIC fixture', guard=lambda: None,
            verify=self.verify, probe=fail)
        self.assertEqual(result['error_code'], 'gaudi_projection_source_mismatch')
        self.assertEqual(result['model_operations'], 0)
        self.assertFalse(result['gaudi_assignment_projected_in_memory'])
        self.assertTrue(result['previous_startup_records_preserved']); self.verify()
        with self.assertRaisesRegex(ValueError, 'existing_startup_probe_claim_preserved'):
            probe.consent(self.root, self.report, self.plan, self.release, self.data,
                confirm=lambda _: answer, guard=lambda: None, probe=fail)
        self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--synthetic-fixture':
        fixture_action(sys.argv[2], sys.argv[3])
    else:
        unittest.main()
