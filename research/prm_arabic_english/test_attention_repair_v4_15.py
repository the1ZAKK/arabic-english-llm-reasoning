"""Strict new attention-probe contracts; fake engines, no models or new consent."""
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import checkpoint_fit_v4_9_2 as fit
import memory_mmap_v4_12 as memory
import fit_failure_evidence_v4_10 as evidence
import attention_scores_v4_15 as repair
import attention_repair_v4_15 as probe
import attention_repair_worker_v4_15 as worker
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_attention_repair_windows_v4_15 as package


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)/'ArabicPRM'; self.root = self.parent/probe.NAMESPACE
        self.report = self.root/'reports'/('a'*32); self.report.mkdir(parents=True)
        self.plan = probe.proposal(probe.capsule()[0]); self.ledger = probe.ledger_class(fit)
        probe.record(self.report/'plan_private.json', self.plan)
        probe.record(self.report/'request_PENDING.json', {'approved': False,
            'plan_sha256': probe.digest(self.plan), 'authorized_operations': 0})
        probe.record(self.report/'closed_history_snapshot_private.json', {'SYNTHETIC': True})
        probe.record(self.report/'head_bytes_private.json', {'B001': {
            'source_all_finite': True, 'fp16_conversion_all_finite': True}})
        self.env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.parent.parent)})
        self.env.start(); self.addCleanup(self.env.stop)
        for name in ('actual_identity', 'hardware_preflight'):
            p = patch.object(fit.frozen, name, return_value='SYNTHETIC'); p.start(); self.addCleanup(p.stop)
        self.old = SimpleNamespace(); self.previous = (SimpleNamespace(memory=memory), SimpleNamespace(evidence=evidence))
        self.ctx = lambda *_, **kw: ({'SYNTHETIC': True}, {'TOKENIZER_SYNTHETIC': True})
        self.host = lambda: {'available_physical_bytes': 6*1024**3, 'commit_headroom_bytes': 8*1024**3}

    def execute(self, child, answer=None, plan=None):
        return probe.execute(self.root, self.report, self.old, self.previous, fit, plan or self.plan,
            guard=lambda: None, confirm=lambda _: 'AUTHORIZE ATTENTION REPAIR '+probe.digest(self.plan)[:12] if answer is None else answer,
            context=self.ctx, host=self.host, child=child)

    def setup_worker(self, report, plan):
        token = 'SYNTHETIC'
        probe.record(report/'worker_authorization_private.json', {'plan_sha256': probe.digest(plan),
            'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
        with patch.object(probe, 'verify_prepared', side_effect=self.ctx):
            probe.worker_startup(report, token, self.old, self.previous, fit, plan)
        return token

    def child(self, report, model_plan, plan, runtime):
        self.setup_worker(report, plan); ledger = self.ledger(report/'ledger', plan)
        for op in probe.OPS:
            charge = ledger.reserve(op, {'SYNTHETIC': True}); ledger.dispatch(op, charge)
            ledger.finish(op, {'status': 'ok', 'details_private': {'SYNTHETIC': True}})
        probe.record(report/'forward_stages_private.json', {'flags': {'return_probs': True},
            'first_nonfinite_reward_path_stage': None, 'validation': {'finite_all': True,
                'unit_interval_all': True, 'frozen_validation_passes': True, 'frozen_range_check_would_be_evaluated': True}})

    def test_actual_controller_claim_passes_actual_worker_startup_and_only_three_slots(self):
        self.assertEqual(self.execute(self.child), 0)
        share = probe.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'], 3); self.assertFalse(share['full_fit_demonstrated'])
        self.assertTrue(share['validation']['frozen_validation_passes'])
        self.assertEqual(probe.load(self.report/'ledger/identity.json')['operations'], list(probe.OPS))
        self.assertEqual(len(fit.OPS), 7)  # Frozen globals are never changed.
        with self.assertRaisesRegex(ValueError, 'budget_exhausted'):
            self.ledger(self.report/'ledger', self.plan).reserve('base_forward_1024', {})
        before = fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError, 'no_retry'): self.execute(lambda *_: self.fail('retry'))
        self.assertEqual(before, fit.setup.environment_files(self.root))

    def test_cancellation_and_bad_head_audit_create_zero_reservations(self):
        self.assertEqual(self.execute(lambda *_: self.fail('cancelled'), answer='CANCEL'), 0)
        self.assertFalse((self.root/'execution_claim.json').exists())
        p = self.report/'head_bytes_private.json'; p.write_text(json.dumps({'B001': {
            'source_all_finite': True, 'fp16_conversion_all_finite': False}}))
        with self.assertRaisesRegex(ValueError, 'head_numerical_decision'):
            self.execute(self.child)
        self.assertFalse((self.report/'ledger').exists())

    def test_failed_forward_consumes_third_charge_no_replacement_or_full_fit(self):
        def failed(report, model_plan, plan, runtime):
            self.setup_worker(report, plan); ledger = self.ledger(report/'ledger', plan)
            for i, op in enumerate(probe.OPS):
                charge = ledger.reserve(op, {}); ledger.dispatch(op, charge)
                ledger.finish(op, {'status': 'failed' if i == 2 else 'ok'})
            probe.record(report/'forward_stages_private.json', {'first_nonfinite_reward_path_stage': {
                'kind': 'head_input_after_cast', 'stage': 'PRIVATE_MODULE'}, 'flags': {'return_probs': True},
                'validation': {'finite_all': False, 'unit_interval_all': False, 'frozen_validation_passes': False,
                               'frozen_range_check_would_be_evaluated': False}})
            raise ValueError('invalid_reward_values')
        self.assertEqual(self.execute(failed), 1)
        share = probe.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'], 3); self.assertEqual(share['first_bad_stage_kind'], 'head_input_after_cast')
        self.assertFalse(share['full_fit_demonstrated']); self.assertFalse(share['old_claim_reopened'])

    def test_wrong_scope_schema_deadline_or_fourth_operation_rejected(self):
        for edit in ({'schema': 'old'}, {'limits': dict(self.plan['limits'], maximum_reservations=4)},
                     {'limits': dict(self.plan['limits'], max_seconds=601)}):
            with self.assertRaisesRegex(ValueError, 'scope_changed'): self.execute(self.child, plan=self.plan|edit)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_worker_rejects_old_claim_schema_changed_fields_and_token(self):
        def child(report, _, plan, runtime):
            token = self.setup_worker(report, plan); p = self.root/'execution_claim.json'; raw = p.read_bytes(); value = json.loads(raw)
            for edit in ({'schema': 'arabicprm-memory-fit-claim-v4.12'}, {'plan_sha256': '0'*64}, {'extra': True}):
                p.write_text(json.dumps(value|edit))
                with self.assertRaisesRegex(ValueError, 'claim_mismatch'):
                    probe.worker_startup(report, token, self.old, self.previous, fit, plan)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'worker_token'):
                probe.worker_startup(report, 'WRONG', self.old, self.previous, fit, plan)
            raise KeyboardInterrupt()
        self.assertEqual(self.execute(child), 1)
        self.assertTrue((self.root/'execution_claim.json').exists())

    def test_corrupt_charge_mirror_is_not_refunded(self):
        ledger = self.ledger(self.report/'ledger', self.plan, create=True)
        ledger.reserve('tokenizer_load', {})
        (ledger.path/'mirror/00-charge.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'corrupt'): ledger.read()

    def test_interruption_after_reservation_before_dispatch_consumes_without_retry(self):
        def interrupted(report, _, plan, runtime):
            self.setup_worker(report, plan)
            self.ledger(report/'ledger', plan).reserve('tokenizer_load', {})
            raise KeyboardInterrupt()
        self.assertEqual(self.execute(interrupted), 1)
        share = probe.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'], 1)
        self.assertEqual(share['operations_dispatched'], 0)
        before = fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError, 'no_retry'): self.execute(self.child)
        self.assertEqual(before, fit.setup.environment_files(self.root))

    def test_startup_failure_preserves_zero_charge_closed_claim_and_exception(self):
        def failed(*_): raise RuntimeError('SYNTHETIC_STARTUP_FAILURE')
        self.assertEqual(self.execute(failed), 1)
        share = probe.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'], 0)
        self.assertTrue((self.root/'execution_claim.json').is_file())
        self.assertTrue((self.report/'controller_exception_private.json').is_file())
        self.assertFalse((self.root/'completion_anchor.json').exists())


    def test_actual_worker_main_passes_controller_claim_then_stops_before_library_imports(self):
        def child(report, _, plan, runtime):
            token=self.setup_worker(report,plan)
            with patch.object(sys,'platform','win32'), patch.object(sys,'argv',['worker',str(report)]), \
                 patch.dict(os.environ,{'CI':'','GITHUB_ACTIONS':'','ARABICPRM_ATTENTION_REPAIR_TOKEN':token}), \
                 patch.object(probe,'dependencies',return_value=(self.old,self.previous,fit)), \
                 patch.object(probe,'verify_prepared',side_effect=self.ctx), \
                 patch.object(fit.frozen,'real_guard'), \
                 patch.object(fit.backend,'install_runtime_guard',side_effect=RuntimeError('SYNTHETIC_BEFORE_LIBRARIES')):
                with self.assertRaisesRegex(RuntimeError,'SYNTHETIC_BEFORE_LIBRARIES'):worker.main()
            self.assertEqual(probe.load(report/'worker_started.json')['plan_sha256'],probe.digest(plan))
            raise KeyboardInterrupt()
        self.assertEqual(self.execute(child),1)
        self.assertEqual(probe.load(self.report/'execution_share_status.json')['reservations_consumed'],0)


class PackageTests(unittest.TestCase):
    def test_source_release_plan_and_cmd_reproduce_with_unchanged_memory_capsule(self):
        release, data = probe.capsule(); self.assertEqual((release, data), package.contents())
        self.assertEqual(package.render(), (package.DIRECTORY/package.NAME).read_bytes())
        self.assertEqual(probe.proposal(release), probe.load(package.DIRECTORY/'proposal.json'))
        self.assertEqual(hashlib.sha256(data['approved_forward_probe_v4_13.pyz']).hexdigest(),
                         hashlib.sha256(package.old.payload()).hexdigest())

    def test_staged_nested_ancestor_imports_and_cli_guards_import_no_torch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); zipped = root/'probe.pyz'; zipped.write_bytes(package.payload())
            report = root/'report'; report.mkdir(); code = report/'code'; code.mkdir()
            release, data = probe.capsule()
            for name, raw in data.items(): (code/name).write_bytes(raw)
            (code/'release.json').write_text(json.dumps(release))
            env = os.environ|{'CI': 'true', 'GITHUB_ACTIONS': 'true', 'LOCALAPPDATA': str(root/'empty')}
            for entry in (zipped, code/'attention_repair_v4_15.py'):
                run = subprocess.run([sys.executable, '-I', '-S', '-B', str(entry), '--self-check'],
                    capture_output=True, text=True, env=env)
                self.assertEqual(run.returncode, 0, run.stderr); self.assertIn('SOURCE VERIFIED', run.stdout)
                run = subprocess.run([sys.executable, '-I', '-S', '-B', str(entry)], capture_output=True, text=True, env=env)
                self.assertNotEqual(run.returncode, 0); self.assertIn('BLOCKED IN CI', run.stderr)
            # Actual stage/dependency path; no claims, model data or ML imports.
            text = "import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import attention_repair_v4_15 as p; report=Path(sys.argv[2]); report.mkdir(); r,d=p.capsule(); p.stage(report,r,d); old,previous,fit=p.dependencies(report); assert 'torch' not in sys.modules; assert len(fit.OPS)==7; assert len(p.ledger_class(fit).__init__.__globals__['OPS'])==3; print('NESTED SOURCES VERIFIED')"
            run = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', text, str(code), str(root/'staged')],
                capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stderr); self.assertIn('SOURCES VERIFIED', run.stdout)
            self.assertFalse((root/'empty').exists())

class RetainedFailureTests(unittest.TestCase):
    def test_three_spent_reservations_four_exact_files_and_old_history_preserved(self):
        import forward_probe_v4_13 as old
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp)/'ArabicPRM';root=parent/old.NAMESPACE;report=root/'reports'/('b'*32)
            report.mkdir(parents=True);plan=old.proposal(old.capsule()[0]);snapshot={'SYNTHETIC':True}
            approved=old.approval(plan,'SYNTHETIC','2000-01-01T00:00:00+00:00',probe.digest(snapshot))
            probe.record(report/'plan_private.json',plan);probe.record(report/'approval_private.json',approved)
            probe.record(report/'closed_history_snapshot_private.json',snapshot)
            probe.record(root/'execution_claim.json',old.claim_record(plan,approved,report.name))
            ledger=old.ledger_class(fit)(report/'ledger',plan,create=True)
            for index,op in enumerate(old.OPS):
                grant=ledger.reserve(op,{});ledger.dispatch(op,grant)
                result={'status':'ok','details_private':{'TOKENIZER_SYNTHETIC':True}} if index<2 else {'status':'failed','error_type':'ValueError','error_private':'invalid_reward_values'}
                ledger.finish(op,result)
            actual=probe.load(ROOT/'research/forward_evidence_v4_14/retained_execution_summary.json')
            self.assertEqual(probe.digest(actual),probe.FAILED_SHARE)
            probe.record(report/'execution_share_status.json',actual)
            fixture={'input_sha256':{}}
            for name in ('forward_stages_private.json','quantization_initialization_private.json','head_restoration_private.json','head_after_final_cast_private.json'):
                probe.record(report/name,{'SYNTHETIC_ONLY':name})
                fixture['input_sha256'][name]=fit.setup.sha(report/name)
            ancestor=SimpleNamespace(NAMESPACE=old.NAMESPACE,claim_record=old.claim_record,ledger_class=old.ledger_class,
                retained=lambda *a,**k:({'SYNTHETIC_MODEL':True},snapshot,{'TOKENIZER_SYNTHETIC':True}))
            before=fit.setup.environment_files(root)
            # Test-only exact synthetic hashes; production has no override/CLI.
            with patch.object(probe,'resource',return_value=json.dumps(fixture).encode()):
                _,seen,_=probe.retained(parent,ancestor,(None,None),fit)
                self.assertEqual(seen['closed_v4_13_files'],before)
                self.assertEqual(before,fit.setup.environment_files(root))
                (report/'head_after_final_cast_private.json').write_text('{}')
                with self.assertRaisesRegex(ValueError,'retained_attention_statistics_changed'):
                    probe.retained(parent,ancestor,(None,None),fit)


class RepairSafetyTests(unittest.TestCase):
    def test_unknown_source_rejected_and_module_import_is_model_free(self):
        with self.assertRaisesRegex(ValueError,'source_mismatch'):repair.projected_tree(b'arbitrary source')
        run=subprocess.run([sys.executable,'-I','-S','-B','-c',
            "import sys;sys.path.insert(0,sys.argv[1]);import attention_scores_v4_15;assert 'torch' not in sys.modules;assert 'transformers' not in sys.modules",str(Path(repair.__file__).parent)],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_arithmetic_policy_identical_for_both_conditions_and_no_legacy_identity_reuse(self):
        plan=probe.proposal(probe.capsule()[0])
        self.assertTrue(plan['attention_policy']['both_conditions_same_implementation_required'])
        self.assertEqual(plan['attention_policy']['source_sha256'],repair.QWEN_SHA256)
        self.assertNotEqual(probe.digest(plan),probe.FAILED_PLAN)
        self.assertEqual(plan['limits']['maximum_reservations'],3)
        self.assertEqual(plan['limits']['max_seconds'],600)
        self.assertEqual(plan['limits']['adapted_loads'],0)
        self.assertEqual(plan['limits']['generation_requests'],0)
        self.assertEqual(plan['limits']['scoring_cells'],0)
        self.assertTrue(plan['separate_explicit_authorization_required'])




if __name__=='__main__':unittest.main()
