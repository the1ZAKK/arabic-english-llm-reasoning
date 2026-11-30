"""Synthetic-only fit protocol tests. Never import an ML package or model."""
import ast
import base64
import copy
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile

import gpu_fit_v4_7 as f
import gpu_fit_worker_v4_7 as w
from test_checkpoint_compat_v4_6 import fixture, checkpoint, state

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_gpu_fit_windows_v4_7 as package


def fake_plan():
    release, _, _ = f.capsule()
    return {'schema': 'arabicprm-synthetic-fit-plan-v4.7', 'release_sha256': f.digest(release),
        'selection_sha256': release['files']['selection.json'], 'limits': copy.deepcopy(f.LIMITS),
        'operations': list(f.OPS), 'seed': 42,
        'runtime_private': {'installation_plan_sha256': f.PLAN_INSTALL, 'lock_sha256': f.LOCK},
        'models_private': {'selected': {'base': 'B001', 'adapter': 'A002', 'head': 'H002'},
                          'historical_training_pairing_verified': False, 'development_only': True,
                          'tokenizer_sha256': '3' * 64,
                          'artifacts_private': [{'id': 'B001', 'sha256': '1' * 64},
                            {'id': 'A002', 'weights_sha256': '2' * 64},
                            {'id': 'H002', 'checkpoint_file_sha256': '4' * 64}]},
        'quantization': {'type': 'nf4', 'double_quant': True, 'compute_dtype': 'float16',
                        'attention': 'eager', 'device': 'cuda:0', 'cpu_disk_offload': False},
        'model_components': {'base_body_loads': 2, 'adapter_attaches': 1,
                            'original_head_restores': 1, 'trained_head_restores': 1},
        'synthetic_text_sha256': hashlib.sha256(f.SYNTHETIC.encode()).hexdigest(),
        'controlled_experiment_authorized': False, 'benchmark_results': None}


def config():
    return {'peft_version': '0.21.2', 'peft_type': 'LORA', 'task_type': 'CAUSAL_LM',
        'r': 8, 'lora_alpha': 16, 'target_modules': ['q_proj', 'v_proj'], 'bias': 'none',
        **dict.fromkeys(f.NULL_FIELDS)}


class FakeEngine:
    def __init__(self, fail=None):
        self.inputs = {32: [1] * 32, 1024: [1] * 1024}; self.calls = []; self.fail = fail
    def operate(self, op):
        self.calls.append(op)
        if op == self.fail:
            raise RuntimeError('synthetic transport/crash/OOM failure')
        return {'fixture_only': True}


class FitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'gpu-fit-initial'; self.root.mkdir()
        (self.root / 'reports').mkdir()
        self.report = self.root / 'reports/run'; self.report.mkdir()
        self.plan = fake_plan(); self.release, self.data, _ = f.capsule()

    def approved(self):
        return f.approval(self.plan, 'SYNTHETIC\\fixture-person', datetime.now(timezone.utc).isoformat())

    def ledger(self):
        return f.Ledger(self.report / 'ledger', self.plan, create=True)

    def execute(self, ledger, engine):
        def emit(kind, **event):
            self.assertEqual(kind, 'outcome'); ledger.finish(event['operation'], event['result'])
        return w.execute(engine, ledger, request=ledger.reserve, emit=emit)

    def test_capsule_is_exact_and_reproducible(self):
        raw = package.render(); target = ROOT / 'research/prm_arabic_english' / package.NAME
        self.assertEqual(raw, target.read_bytes())
        self.assertEqual(package.release(package.source_data()), self.release)
        with zipfile.ZipFile(io.BytesIO(package.payload())) as z:
            self.assertTrue(all(r.create_system == 3 and r.compress_type == 0 for r in z.infolist()))
            self.assertEqual(z.read('selection.json'), f.resource('selection.json'))
        self.assertEqual(hashlib.sha256(raw).hexdigest(), target.with_suffix('.cmd.sha256').read_text().split()[0])

    def test_capsule_rejects_source_tampering(self):
        original = f.resource
        with patch.object(f, 'resource', side_effect=lambda n: original(n) + (b' ' if n == 'gpu_fit_worker_v4_7.py' else b'')):
            with self.assertRaisesRegex(ValueError, 'release_file_mismatch'): f.capsule()

    def test_selection_is_ai_delegated_development_only(self):
        d = json.loads(f.resource('selection.json'))
        self.assertEqual((d['adapter_candidate'], d['reward_head_candidate']), ('A002', 'H002'))
        self.assertFalse(d['historical_training_pairing_verified'])
        self.assertFalse(d['human_quality_approval']); self.assertFalse(d['model_execution_authorized'])
        self.assertIn('AI', d['decision_actor'])

    def test_exact_null_projection_preserves_original_and_producer_label(self):
        cfg = config(); old = copy.deepcopy(cfg); r = f.projection(cfg)
        self.assertEqual(cfg, old); self.assertEqual(r['omitted_null_keys'], list(f.NULL_FIELDS))
        self.assertEqual(r['original_producer_version_label'], '0.21.2')
        self.assertEqual(r['projected_config_private'], {k: v for k, v in cfg.items() if k not in f.NULL_FIELDS})
        self.assertFalse(r['source_file_modified']); self.assertFalse(r['historical_compatibility_proven'])

    def test_active_new_missing_or_unknown_extensions_stop(self):
        for change in ({f.NULL_FIELDS[0]: {}}, {f.NULL_FIELDS[1]: False}, {'new_extension': None},
                       {'new_extension': 7}, {'r': 16}, {'bias': 'all'}, {'use_dora': True}):
            with self.subTest(change=change), self.assertRaises(ValueError): f.projection(config() | change)
        missing = config(); missing.pop(f.NULL_FIELDS[0])
        with self.assertRaises(ValueError): f.projection(missing)

    def test_approval_binds_exact_plan_release_and_limits(self):
        a = self.approved(); f.validate_approval(a, self.plan)
        for k, v in (('approved', False), ('schema', 'arabicprm-runtime-approval-v4.5'),
                     ('scope', 'installation'), ('plan_sha256', '0' * 64), ('release_sha256', '1' * 64),
                     ('limits', f.LIMITS | {'synthetic_forwards': 5}), ('controlled_experiment_authorized', True)):
            with self.subTest(key=k), self.assertRaises(ValueError): f.validate_approval(a | {k: v}, self.plan)

    def test_identity_missing_future_or_naive_time_rejected(self):
        for identity, when in (('', datetime.now(timezone.utc).isoformat()),
            ('fixture', '2026-01-01T00:00:00'), ('fixture', (datetime.now(timezone.utc) + timedelta(days=1)).isoformat())):
            with self.assertRaises(ValueError): f.approval(self.plan, identity, when)

    def test_limits_model_identity_and_quantization_cannot_change(self):
        f.validate_plan(self.plan, self.release)
        for key, value in (('seed', 43), ('operations', list(reversed(f.OPS))),
            ('limits', f.LIMITS | {'condition_loads': 3}), ('limits', f.LIMITS | {'condition_loads': 2.0}),
            ('quantization', self.plan['quantization'] | {'cpu_disk_offload': True}),
            ('runtime_private', self.plan['runtime_private'] | {'lock_sha256': '0' * 64}),
            ('models_private', self.plan['models_private'] | {'selected': {'base': 'B002'}})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                f.validate_plan(self.plan | {key: value}, self.release)

    def test_cancel_or_eof_has_zero_operations_no_claim_or_approval(self):
        for answer in ('', 'yes', 'INSTALL 572cfb6922df'):
            with patch.object(f, 'status') as share:
                result = f.consent_and_run(self.root, self.report, self.plan, self.release, self.data,
                    confirm=lambda _: answer, guard=lambda: None, worker=lambda *_: self.fail('worker called'))
                self.assertEqual(result, 2); share.assert_called_once()
        self.assertFalse((self.root / 'execution_claim.json').exists())
        self.assertFalse((self.report / 'approval_private.json').exists())

    def test_no_approval_if_post_confirmation_identity_check_fails(self):
        def reject(): raise ValueError('protected bytes changed')
        with self.assertRaisesRegex(ValueError, 'protected bytes'):
            f.consent_and_run(self.root, self.report, self.plan, self.release, self.data,
                confirm=lambda _: 'AUTHORIZE FIT ' + f.digest(self.plan)[:12], guard=lambda: None,
                verifier=reject, identity=lambda: self.fail('identity requested before byte check'))
        self.assertFalse((self.root / 'execution_claim.json').exists())

    def test_success_is_exactly_seven_reserved_dispatched_operations(self):
        ledger = self.ledger(); engine = FakeEngine(); self.execute(ledger, engine); ledger.complete()
        self.assertEqual(engine.calls, list(f.OPS)); self.assertEqual(len(ledger.read()), 7)
        self.assertEqual(len(list(ledger.path.glob('*-dispatch.json'))), 7)
        with self.assertRaises(ValueError): ledger.reserve('tokenizer_load', {})

    def test_failure_is_consumed_stops_and_cannot_retry(self):
        for op in f.OPS:
            with self.subTest(op=op), tempfile.TemporaryDirectory() as temp:
                ledger = f.Ledger(Path(temp) / 'ledger', self.plan, create=True); engine = FakeEngine(op)
                with self.assertRaises(RuntimeError): self.execute(ledger, engine)
                i = f.OPS.index(op); self.assertEqual(engine.calls, list(f.OPS[:i+1]))
                self.assertEqual(len(ledger.read()), i+1)
                with self.assertRaises(ValueError): ledger.reserve(op, {})

    def test_interruption_after_reservation_never_refunds_or_redispatches(self):
        ledger = self.ledger(); charge = ledger.reserve(f.OPS[0], {})
        restarted = f.Ledger(ledger.path, self.plan)
        self.assertEqual(len(restarted.read()), 1)
        with self.assertRaises(ValueError): restarted.reserve(f.OPS[0], {})
        restarted.dispatch(f.OPS[0], charge)
        with self.assertRaises(FileExistsError): restarted.dispatch(f.OPS[0], charge)
        with self.assertRaises(FileNotFoundError): restarted.reserve(f.OPS[1], {})

    def test_corrupt_mirror_gap_or_outcome_is_rejected(self):
        ledger = self.ledger(); charge = ledger.reserve(f.OPS[0], {}); ledger.dispatch(f.OPS[0], charge)
        mirror = ledger.path / 'mirror/00-charge.json'; raw = mirror.read_bytes()
        mirror.write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError): ledger.read()
        mirror.write_bytes(raw); ledger.finish(f.OPS[0], {'status': 'ok'})
        (ledger.path / '00-dispatch.json').unlink()
        with self.assertRaises(ValueError): ledger.read()

    def test_partial_charge_write_fail_closed(self):
        ledger = self.ledger(); original = f.setup.write_new
        def fail_mirror(p, v):
            if p.parent.name == 'mirror': raise OSError('synthetic power loss')
            original(p, v)
        with patch.object(f.setup, 'write_new', side_effect=fail_mirror), self.assertRaises(OSError):
            ledger.reserve(f.OPS[0], {})
        self.assertEqual(len(list(ledger.path.glob('*-charge.json'))), 1)
        with self.assertRaises(ValueError): ledger.read()

    def test_one_shot_claim_cannot_be_renewed_by_new_report(self):
        a = self.approved(); f.claim(self.root, self.report, self.plan, a)
        other = self.root / 'reports/other'; other.mkdir()
        with self.assertRaises(FileExistsError): f.claim(self.root, other, self.plan, a)
        self.assertFalse((other / 'ledger').exists())

    def test_existing_claim_does_not_prompt_or_call_worker(self):
        f.claim(self.root, self.report, self.plan, self.approved())
        with self.assertRaisesRegex(ValueError, 'existing_one_shot'):
            f.consent_and_run(self.root, self.report, self.plan, self.release, self.data,
                guard=lambda: None, confirm=lambda _: self.fail('asked to renew allowance'))

    def test_fit_does_not_claim_success_on_incomplete_worker(self):
        code = f.consent_and_run(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: 'AUTHORIZE FIT ' + f.digest(self.plan)[:12], identity=lambda: 'SYNTHETIC\\fixture',
            verifier=lambda: None, guard=lambda: None, worker=lambda *_: None)
        self.assertEqual(code, 1)
        result = f.load(self.report / 'share_status.json')
        self.assertFalse(result['model_fit_demonstrated']); self.assertFalse(result['experiment_authorized'])
        self.assertEqual(result['generation_requests'], 0)

    def test_synthetic_inputs_are_identical_across_conditions_and_bounded(self):
        self.assertEqual(w.repeat_ids([2, 3, 4], 32, 8), w.repeat_ids([2, 3, 4], 32, 8))
        for n in (32, 1024): self.assertEqual(len(w.repeat_ids([1, 2], n, 8)), n)
        for ids, n in (([], 32), ([True], 32), ([8], 32), ([1], 1025)):
            with self.assertRaises(ValueError): w.repeat_ids(ids, n, 8)

    def test_each_condition_restores_only_its_own_head_with_no_redundant_restore(self):
        records = []
        class Head:
            def load_state_dict(self, value, strict): records.append((value, strict))
            def to(self, **kwargs): return self
        class Parameter:
            device = types.SimpleNamespace(type='cuda')
            def requires_grad_(self, value): self.frozen = value is False
        class Model:
            def __init__(self, body): self.pretrained_model = body; self.v_head = Head()
            def parameters(self): return [Parameter()]
            def eval(self): return self
        body = types.SimpleNamespace(is_loaded_in_4bit=True, hf_device_map={'': 0})
        loads = []
        class Auto:
            @staticmethod
            def from_pretrained(path, **kwargs):
                loads.append(kwargs); return body, {}
        class Lora:
            def __init__(self, **kwargs): self.values = kwargs
        class Adapter:
            @staticmethod
            def from_pretrained(model, path, **kwargs): return body
        class Value:
            dtype = 'FAKE-F32'
            def detach(self): return self
            def cpu(self): return self
            def to(self, **kwargs): return self
        class Safe:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def keys(self): return ['fake_lora_tensor']
            def get_tensor(self, name): return Value()
        torch = types.SimpleNamespace(float16='FAKE-F16', equal=lambda *args: True,
            cuda=types.SimpleNamespace(mem_get_info=lambda _: (6 * 1024**3, 6 * 1024**3), empty_cache=lambda: None))
        modules = {'torch': torch,
            'transformers': types.SimpleNamespace(AutoModelForCausalLM=Auto, BitsAndBytesConfig=lambda **kw: kw),
            'peft': types.SimpleNamespace(PeftModel=Adapter, LoraConfig=Lora,
                get_peft_model_state_dict=lambda _: {'fake_lora_tensor': Value()}),
            'safetensors': types.SimpleNamespace(safe_open=lambda *a, **kw: Safe()),
            'model_utils': types.ModuleType('model_utils'),
            'model_utils.prm_model': types.SimpleNamespace(PRM_MODEL=Model)}
        models = [{'id': name, 'path_private': 'SYNTHETIC/' + name} for name in ('B001', 'A002', 'H002')]
        models[1]['projection'] = f.projection(config())
        engine = w.Engine({'limits': f.LIMITS, 'models_private': {'artifacts_private': models}})
        with patch.dict(sys.modules, modules), patch.object(f, 'verify_models'), \
             patch.object(f, 'load', return_value=config()), \
             patch.object(engine, 'head', side_effect=lambda item, prefix: (item['id'], prefix)):
            engine.load_condition(False)
            engine.load_condition(True)
        self.assertEqual(records, [(('B001', 'v_head.summary.'), True), (('H002', 'summary.'), True)])
        self.assertEqual(len(loads), 2)
        self.assertTrue(all(x['local_files_only'] and x['weights_only'] and not x['trust_remote_code'] and
                            x['device_map'] == {'': 0} and x['use_safetensors'] is False for x in loads))

    def test_ci_blocks_controller_and_worker_before_imports(self):
        env = os.environ | {'CI': 'true', 'GITHUB_ACTIONS': 'true'}
        for name, arg in (('gpu_fit_v4_7.py', '--offer-fit'), ('gpu_fit_worker_v4_7.py', 'anything')):
            result = subprocess.run([sys.executable, '-I', '-S', '-B', str(ROOT / 'research/prm_arabic_english' / name), arg],
                env=env, capture_output=True, text=True)
            # -I forbids project imports for the direct controller; the packaged
            # entry below exercises its real guard. The worker guard is standalone.
            self.assertNotEqual(result.returncode, 0)
        capsule = self.report / 'capsule.pyz'; capsule.write_bytes(package.payload())
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(capsule)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0); self.assertIn('BLOCKED IN CI', result.stderr)
        self.assertNotIn('No module named', result.stderr)

    def test_worker_has_no_generation_training_download_or_head_torch_load_path(self):
        tree = ast.parse((ROOT / 'research/prm_arabic_english/gpu_fit_worker_v4_7.py').read_bytes())
        forbidden = {'generate', 'backward', 'save_pretrained', 'snapshot_download', 'hf_hub_download', 'load_state_dict_from_url'}
        calls = [n.func for n in ast.walk(tree) if isinstance(n, ast.Call)]
        self.assertFalse({n.attr for n in calls if isinstance(n, ast.Attribute)} & forbidden)
        self.assertFalse(any(isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and
            n.value.id == 'torch' and n.attr == 'load' for n in calls))

    def test_full_controller_success_requires_complete_ledger_and_keeps_experiment_closed(self):
        def worker(report, plan): self.execute(f.Ledger(report / 'ledger', plan), FakeEngine())
        code = f.consent_and_run(self.root, self.report, self.plan, self.release, self.data,
            confirm=lambda _: 'AUTHORIZE FIT ' + f.digest(self.plan)[:12], identity=lambda: 'SYNTHETIC\\fixture',
            verifier=lambda: None, guard=lambda: None, worker=worker)
        result = f.load(self.report / 'share_status.json')
        self.assertEqual(code, 0); self.assertEqual(result['reservations_consumed'], 7)
        self.assertTrue(result['model_fit_demonstrated']); self.assertTrue(result['ledger_integrity'])
        self.assertFalse(result['experiment_authorized']); self.assertFalse(result['active_experiment_budget'])

    def test_restart_summary_writes_only_a_new_report(self):
        ledger = self.ledger(); ledger.reserve(f.OPS[0], {})
        original = {p: p.read_bytes() for p in self.report.rglob('*') if p.is_file()}
        new = self.root / 'reports/inspection'; new.mkdir()
        result = f.status(self.report, self.plan, 'fit_interrupted_preserve_claim', output=new)
        self.assertEqual(result['reservations_consumed'], 1)
        self.assertFalse((self.report / 'share_status.json').exists())
        self.assertEqual({p: p.read_bytes() for p in original}, original)

    def test_report_boundary_preserves_models_in_separate_localappdata_subfolders(self):
        root = self.root.parent
        model = {'artifacts_private': [{'path_private': str(root / 'models/retained')} ]}
        with patch.object(f, 'runtime', return_value=self.plan['runtime_private']), \
             patch.object(f, 'model_binding', return_value=model), \
             patch.object(f.shutil, 'disk_usage', return_value=type('Space', (), {'free': 10 * 1024**3})()):
            self.assertEqual(f.make_plan(root, self.release, {})['models_private'], model)
            model['artifacts_private'][0]['path_private'] = str(root / 'gpu-fit-initial/protected')
            with self.assertRaisesRegex(ValueError, 'report_root_overlaps_checkpoint'):
                f.make_plan(root, self.release, {})

    def test_real_pipe_protocol_loses_no_reservation_on_child_exit(self):
        # A stdlib-only child asks for one reservation, then exits before dispatch.
        # This exercises the real parent pipes/timeouts, never any ML backend.
        code = self.report / 'code'; code.mkdir()
        (code / 'gpu_fit_worker_v4_7.py').write_text(
            'import sys,json\nprint("ARABICPRM_FIT_EVENT "+json.dumps({"kind":"reserve",'
            '"operation":"tokenizer_load","payload":{"fixture":True}}),flush=True)\n'
            'grant=sys.stdin.readline()\nsys.exit(3)\n', encoding='utf-8')
        self.ledger(); plan = copy.deepcopy(self.plan)
        plan['runtime_private']['python_private'] = sys.executable
        # The ledger plan must bind this synthetic interpreter too.
        (self.report / 'ledger/identity.json').write_text(json.dumps(
            {'plan_sha256': f.digest(plan), 'operations': list(f.OPS)}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'interrupted_failed_or_timeout'): f.run_worker(self.report, plan)
        self.assertEqual(len(f.Ledger(self.report / 'ledger', plan).read()), 1)
        self.assertFalse((self.report / 'ledger/00-dispatch.json').exists())


class RuntimeEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.release, _, self.bundle = f.capsule()
        reports = self.root / 'runtime-setup-v4-5/reports'
        self.install = reports / 'install'; self.install.mkdir(parents=True)
        self.qual = reports / 'qualification'; self.qual.mkdir()
        dest = self.root / 'synthetic-venv'; (dest / 'Scripts').mkdir(parents=True)
        (dest / 'Scripts/python.exe').write_bytes(b'NOT AN EXECUTABLE: synthetic fixture')
        self.plan = {'destination': str(dest), 'base': {'executable': 'fake-base.exe'},
            'lock_sha256': f.LOCK, 'bundle_sha256': f.digest(self.bundle), 'packages': dict(f.prior.PINS)}
        self.plan_sha = f.digest(self.plan)
        files = f.setup.environment_files(dest)
        f.setup.write_new(self.install / 'installed_files_private.json', files)
        receipt = {'schema': 'arabicprm-runtime-install-receipt-v4.5', 'status': 'installed_not_qualified',
            'model_operations': 0, 'plan': self.plan, 'plan_sha256': self.plan_sha,
            'package_versions': self.plan['packages'],
            'installed_files_sha256': f.setup.sha(self.install / 'installed_files_private.json')}
        f.setup.write_new(self.install / 'installation_receipt_private.json', receipt)
        auth = f.setup.approval_request(self.plan, 'non_model_imports_cuda_metadata',
                                      f.setup.sha(self.install / 'installation_receipt_private.json'))
        auth.update(approved=True, approved_by='SYNTHETIC fixture', approved_at=datetime.now(timezone.utc).isoformat())
        f.setup.write_new(self.qual / 'qualification_authorization_private.json', auth)
        (self.qual / 'runtime_qualify_v4_5.py').write_bytes(base64.b64decode(self.bundle['qualification_source']['base64']))
        for n, r in self.bundle['legacy_sources'].items():
            p = self.qual / n; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(base64.b64decode(r['base64']))
        self.result = {'schema': 'arabicprm-library-qualification-v4.5',
            'status': 'libraries_cuda_metadata_qualified_no_model_fit', 'model_operations': 0,
            'model_fit_demonstrated': False, 'versions': dict(f.prior.PINS), 'cuda_available': True,
            'torch_cuda_build': '12.6', 'python': {'version': '3.11.9', 'bits': 64}}
        f.setup.write_new(self.qual / 'qualification_private.json', self.result)
        p = patch.object(f, 'PLAN_INSTALL', self.plan_sha); p.start(); self.addCleanup(p.stop)

    def test_actual_receipt_manifest_and_qualification_schema_are_reused(self):
        with patch.object(f.setup, 'inspect_base', return_value=self.plan['base']):
            r = f.runtime(self.root, self.bundle)
            f.verify_environment(r)
        self.assertEqual(r['qualification_sha256'], f.setup.sha(self.qual / 'qualification_private.json'))
        self.assertEqual(r['lock_sha256'], f.LOCK)

    def test_changed_environment_stops_before_consent(self):
        (Path(self.plan['destination']) / 'unexpected.pth').write_text('altered', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'environment_changed_since_installation'):
            f.runtime(self.root, self.bundle)

    def test_changed_qualification_approval_is_detected_after_preparation(self):
        r = f.runtime(self.root, self.bundle, full=False)
        p = self.qual / 'qualification_authorization_private.json'
        p.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'runtime_evidence_changed'): f.verify_environment(r)

    def test_wrong_receipt_authorization_or_library_version_is_rejected(self):
        p = self.qual / 'qualification_private.json'
        p.write_text(json.dumps(self.result | {'torch_cuda_build': None}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'qualification_evidence'): f.runtime(self.root, self.bundle, full=False)
        p.write_text(json.dumps(self.result), encoding='utf-8')
        a = self.qual / 'qualification_authorization_private.json'
        value = f.load(a); value['installation_receipt_sha256'] = '0' * 64
        a.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Approval identity'): f.runtime(self.root, self.bundle, full=False)


class ArabicReviewTests(unittest.TestCase):
    def test_packet_has_twelve_original_questions_and_no_fabricated_assessments(self):
        import prepare_arabic_review_v4_7 as r
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'review'; summary = r.prepare(root)
            self.assertEqual((summary['development_problems'], summary['technical_endpoint_keys'], summary['conditional_excluded']), (12, 11, 1))
            self.assertEqual(summary['human_reviews_completed'], 0)
            self.assertEqual(summary['human_step_labels'], 0)
            self.assertEqual(summary['original_arabic_traces_created'], 0)
            for name in r.TEMPLATES:
                with (root / name).open(encoding='utf-8-sig', newline='') as handle:
                    self.assertEqual(len(list(csv.reader(handle))), 1)
            for role in ('developer', 'reviewer_a', 'reviewer_b'):
                with (root / (role + '_reference_review.csv')).open(encoding='utf-8-sig', newline='') as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(len(rows), 12)
                self.assertTrue(all(not row['decision'] and not row['reviewer_ref'] and not row['recorded_at_utc'] for row in rows))
            page = (root / 'questions_first_pass.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('<article>'), 12)
            self.assertNotIn('derivation_ar', page)
            with self.assertRaises(ValueError): r.prepare(root)

    def test_review_packet_bytes_are_reproducible(self):
        import prepare_arabic_review_v4_7 as r
        with tempfile.TemporaryDirectory() as temp:
            a = r.prepare(Path(temp) / 'a'); b = r.prepare(Path(temp) / 'b')
            self.assertEqual(a, b)


class ModelEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _, inv = fixture(self.root / 'fixture'); self.inv = inv
        b = inv['bases'][0]; base = Path(b['path_private'])
        storage = f.slices.legacy.Storage('2', 'F32', 4, 6, 'cpu')
        checkpoint(base / 'pytorch_model.bin', state() | {
            'model.embed_tokens.weight': f.slices.legacy.Tensor(storage, 0, (2, 3), (3, 1))})
        (base / 'tokenizer.json').write_text('{"synthetic":true}', encoding='utf-8')
        b.update(f.prior.artifact(base))
        for a in inv['checkpoints']['adapters']:
            p = Path(a['path_private']) / 'adapter_config.json'; cfg = config(); p.write_text(json.dumps(cfg), encoding='utf-8')
            a.update(f.prior.artifact(p.parent)); a['config'] = cfg
        h1, h2 = inv['checkpoints']['heads']
        Path(h2['path_private']).write_bytes(Path(h1['path_private']).read_bytes())
        h2.update(f.prior.artifact(h2['path_private']))
        result = f.slices.investigate(inv); result['helper_sha256'] = f.INSPECTOR
        self.report = self.root / 'checkpoint-compat-v4-6-1/reports/synthetic/report_private.json'
        self.report.parent.mkdir(parents=True); f.setup.write_new(self.report, result)
        self.expected = {'base': b['sha256'], 'tokenizer': f.prior.digest([r for r in b['files'] if r['name'] == 'tokenizer.json'])}
        self.patcher = patch.object(f.prior, 'REPORTED', self.expected); self.patcher.start(); self.addCleanup(self.patcher.stop)

    def test_real_metadata_path_selects_complete_development_copy_without_tensor_loads(self):
        old = {p: f.setup.sha(p) for p in (self.root / 'fixture').rglob('*') if p.is_file()}
        result = f.model_binding(self.root); f.verify_models(result)
        self.assertEqual(result['selected']['adapter'], 'A002')
        self.assertEqual({p: f.setup.sha(p) for p in old}, old)
        self.assertFalse(result['historical_training_pairing_verified'])

    def test_changed_base_tokenizer_or_checkpoint_report_is_rejected(self):
        result = f.model_binding(self.root)
        base = Path(self.inv['bases'][0]['path_private'])
        (base / 'tokenizer.json').write_text('changed', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'protected_checkpoint_changed'): f.verify_models(result)
        with self.assertRaisesRegex(ValueError, 'checkpoint_bundle_changed'): f.model_binding(self.root)

    def test_wrong_expected_base_identity_stops(self):
        with patch.object(f.prior, 'REPORTED', self.expected | {'base': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'base_identity'): f.model_binding(self.root)

    def test_multiple_successful_reports_require_explicit_disambiguation(self):
        extra = self.report.parent.parent / 'another'; extra.mkdir()
        (extra / 'report_private.json').write_bytes(self.report.read_bytes())
        with self.assertRaisesRegex(ValueError, 'unique_successful_checkpoint_report'): f.model_binding(self.root)


if __name__ == '__main__':
    unittest.main()
