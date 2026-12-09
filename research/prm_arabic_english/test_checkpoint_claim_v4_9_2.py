"""Actual controller -> actual worker startup, using synthetic records and no models."""
import ast
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import checkpoint_fit_v4_9_2 as fit
import checkpoint_fit_worker_v4_9_2 as worker
import checkpoint_claim_contract_v4_9_2 as contract
import test_checkpoint_wheel_v4_9_1 as wheel_tests
import test_gpu_fit_v4_7 as primitive
import test_startup_policy_v4_7_1 as startup_fixture
import gpu_fit_worker_v4_7 as protocol

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_checkpoint_claim_windows_v4_9_2 as package


class ClaimIntegrationTests(unittest.TestCase):
    def setUp(self):
        # Only synthetic earlier run identities are substituted by the retained fixtures.
        original_fixture=startup_fixture.fake_plan
        def with_interpreter():
            plan=original_fixture()
            plan['runtime_private']['python_private']=str(Path(sys.executable).resolve())
            return plan
        interpreter=patch.object(startup_fixture,'fake_plan',side_effect=with_interpreter)
        interpreter.start();self.addCleanup(interpreter.stop)
        self.old=wheel_tests.RepairedFitScopeTests();self.old.setUp();self.addCleanup(self.old.doCleanups)
        self.parent=self.old.parent;self.closed=self.old.root
        self.oldplan=self.old.plan
        approved=fit.closed_fit.approval(self.oldplan,'SYNTHETIC fixture',datetime.now(timezone.utc).isoformat())
        fit.closed_fit.claim(self.closed,self.old.report,self.oldplan,approved)
        fit.setup.write_new(self.old.report/'projection_preparation_private.json',{
            'source_sha256':fit.backend.projection.SOURCE_SHA256,
            'matches_approved_wheel':True,'matches_installation_manifest':True})
        (self.old.report/'worker_private.log').write_text('SYNTHETIC traceback\nValueError: new_worker_claim_mismatch\n')
        fit.closed_fit.status(self.old.report,self.oldplan,'new_fit_failed_or_interrupted_preserve_both_claims')
        identity=patch.object(fit,'CLOSED_PLAN',fit.digest(self.oldplan));identity.start();self.addCleanup(identity.stop)
        self.root=self.parent/fit.NAMESPACE;(self.root/'reports').mkdir(parents=True)
        self.report=self.root/'reports'/('e'*32);self.report.mkdir()
        self.release,self.data=fit.capsule()
        self.context=fit.old_context(self.parent,current_report=self.report)
        self.plan=fit.make_plan(self.context,self.release)
        fit.setup.write_new(self.report/'plan_private.json',self.plan)
        self.closed_before=fit.setup.environment_files(self.closed)
        env=patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)});env.start();self.addCleanup(env.stop)
        self.token='SYNTHETIC-session-token'

    def approved(self):
        return fit.approval(self.plan,'SYNTHETIC fixture',datetime.now(timezone.utc).isoformat())

    def actual_claim(self):
        fit.claim(self.root,self.report,self.plan,self.approved())
        fit.setup.write_new(self.report/'worker_authorization_private.json',{
            'plan_sha256':fit.digest(self.plan),'token_sha256':hashlib.sha256(self.token.encode()).hexdigest()})

    def startup(self,token=None):
        # No guard is weakened: call the real model-free boundary used by worker.main.
        # Only ML artifact verification is substituted for synthetic file fixtures.
        with patch.object(fit.frozen,'verify_models'):
            return worker.validate_startup(self.report,self.token if token is None else token)

    def check_old(self):
        self.assertEqual(self.closed_before,fit.setup.environment_files(self.closed))
        fit.verify_original(self.context)

    def consent(self,**kw):
        return fit.consent(self.root,self.report,self.plan,self.release,self.data,guard=lambda:None,
            identity=lambda:'SYNTHETIC fixture',verifier=lambda:fit.verify_original(self.context),
            preflight=lambda:None,**kw)

    def answer(self,_):return 'AUTHORIZE NEW FIT '+fit.digest(self.plan)[:12]

    def fake_worker(self,fail=None):
        def run(report,plan):
            ledger=fit.Ledger(report/'ledger',plan)
            def emit(kind,**event):
                self.assertEqual(kind,'outcome');ledger.finish(event['operation'],event['result'])
            protocol.execute(primitive.FakeEngine(fail),ledger,request=ledger.reserve,emit=emit)
            fit.setup.write_new(report/'device_private.json',{'SYNTHETIC':True})
        return run

    def test_real_controller_claim_passes_real_worker_startup_without_model_imports_or_writes(self):
        self.actual_claim();before=fit.setup.environment_files(self.root)
        with patch.dict(sys.modules,{n:None for n in ('torch','transformers','peft','bitsandbytes')}), \
             patch.object(fit.backend,'Engine',side_effect=AssertionError('model construction')), \
             patch.object(fit.frozen,'verify_environment',side_effect=AssertionError('controller-only metadata probe')), \
             patch.object(subprocess,'Popen',side_effect=AssertionError('unexpected child process')):
            self.assertEqual(self.startup(),self.plan)
        self.assertEqual(before,fit.setup.environment_files(self.root))
        self.assertEqual(fit.Ledger(self.report/'ledger',self.plan).read(),[]);self.check_old()

    def test_original_defect_reproduces_with_actual_closed_controller_claim(self):
        old=fit.load(self.closed/'execution_claim.json')
        self.assertEqual(old['schema'],'arabicprm-new-followup-fit-claim-v4.9.1')
        text=(ROOT/'research/prm_arabic_english/checkpoint_fit_worker_v4_9_1.py').read_text()
        expected=[n.value for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Constant)
            and isinstance(n.value,str) and n.value.startswith('arabicprm-new-followup-fit-claim-')]
        self.assertEqual(expected,['arabicprm-new-followup-fit-claim-v4.9'])
        self.assertNotEqual(old['schema'],expected[0]);self.check_old()

    def test_every_wrong_schema_is_rejected_not_migrated(self):
        self.actual_claim();path=self.root/'execution_claim.json';good=fit.load(path)
        for schema in ('arabicprm-new-followup-fit-claim-v4.9','arabicprm-new-followup-fit-claim-v4.9.1','arbitrary',None):
            with self.subTest(schema=schema):
                path.write_text(json.dumps(good|{'schema':schema}))
                with self.assertRaisesRegex(ValueError,'new_worker_claim_mismatch'):self.startup()
        self.check_old()

    def test_each_changed_missing_and_extra_claim_field_is_rejected(self):
        self.actual_claim();path=self.root/'execution_claim.json';good=fit.load(path)
        cases=[good|{k:'0'*64} for k in good if k!='schema']
        cases+=[{k:v for k,v in good.items() if k!=missing} for missing in good]
        cases+=[good|{'unexpected':False}]
        for value in cases:
            with self.subTest(value=value):
                path.write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError,'new_worker_claim_mismatch'):self.startup()
        self.check_old()

    def test_worker_rejects_invalid_session_approval_plan_and_spent_claim(self):
        self.actual_claim()
        with self.assertRaisesRegex(ValueError,'session_invalid'):self.startup('wrong')
        path=self.report/'approval_private.json';good=path.read_bytes()
        a=fit.load(path);a['approved']=False;path.write_text(json.dumps(a))
        with self.assertRaises(ValueError):self.startup()
        path.write_bytes(good)
        path=self.report/'plan_private.json';good=path.read_bytes()
        path.write_text(json.dumps(self.plan|{'release_sha256':'0'*64}))
        with self.assertRaises(ValueError):self.startup()
        path.write_bytes(good)
        fit.Ledger(self.report/'ledger',self.plan).reserve(fit.OPS[0],{})
        with self.assertRaisesRegex(ValueError,'unspent_claim'):self.startup()
        self.check_old()

    def test_actual_worker_main_validates_before_guard_installation_or_engine_construction(self):
        tree=ast.parse((ROOT/'research/prm_arabic_english/checkpoint_fit_worker_v4_9_2.py').read_bytes())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        line=lambda name:min(n.lineno for n in calls if
            (isinstance(n.func,ast.Name) and n.func.id==name) or
            (isinstance(n.func,ast.Attribute) and n.func.attr==name))
        self.assertLess(line('validate_startup'),line('install_runtime_guard'))
        self.assertLess(line('validate_startup'),line('Engine'))

    def test_closed_failed_claim_and_whole_previous_namespace_are_immutable_inputs(self):
        self.check_old()
        (self.old.report/'worker_private.log').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'closed_v4_9_1_records_changed'):fit.verify_original(self.context)

    def test_missing_or_nonmatching_closed_worker_log_stops_preparation(self):
        path=self.old.report/'worker_private.log'
        for raw in ('unrelated RuntimeError\n','prefix new_worker_claim_mismatch extra\n'):
            path.write_text(raw)
            with self.assertRaisesRegex(ValueError,'not_observed'):fit.old_context(self.parent,current_report=self.report)
        path.unlink()
        with self.assertRaisesRegex(ValueError,'log_unavailable'):fit.old_context(self.parent,current_report=self.report)

    def test_closed_ledger_or_claim_corruption_is_rejected(self):
        path=self.closed/'execution_claim.json';good=path.read_bytes()
        value=fit.load(path);value['schema']='arbitrary';path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'closed_claim_changed'):fit.old_context(self.parent)
        path.write_bytes(good)
        (self.old.report/'ledger/mirror/unrecognized.json').write_text('{}')
        with self.assertRaises(ValueError):fit.old_context(self.parent)

    def test_pending_preparation_never_creates_an_approval_claim_or_dispatch(self):
        inspection={'source_sha256':fit.backend.projection.SOURCE_SHA256,
            'matches_approved_wheel':True,'matches_installation_manifest':True}
        with patch.object(fit.frozen,'real_guard'),patch.object(fit.frozen,'verify_environment'), \
             patch.object(fit.frozen,'verify_models'),patch.object(fit.backend.projection,'inspect_installed',return_value=inspection), \
             patch.object(fit.frozen,'hardware_preflight',return_value={'model_operations':0}), \
             patch.object(fit,'consent',side_effect=AssertionError('automatic consent')):
            self.assertEqual(fit.main([]),0)
        report=next(p for p in (self.root/'reports').iterdir() if p!=self.report)
        share=fit.load(report/'share_status.json')
        self.assertTrue(share['previous_worker_claim_mismatch_observed'])
        self.assertEqual((share['reservations_consumed'],share['operations_dispatched']),(0,0))
        self.assertFalse(fit.load(report/'request_PENDING.json')['approved'])
        self.assertFalse((self.root/'execution_claim.json').exists())
        self.assertFalse((report/'approval_private.json').exists());self.check_old()

    def test_old_approval_or_confirmation_cannot_authorize_new_release(self):
        with self.assertRaises(ValueError):
            fit.validate_approval(fit.load(self.old.report/'approval_private.json'),self.plan)
        result=self.consent(confirm=lambda _:'AUTHORIZE NEW FIT 6147edb6e3c8',
            worker=lambda *_:self.fail('old approval used'))
        self.assertEqual(result['status'],'cancelled_zero_new_model_operations')
        self.assertFalse((self.root/'execution_claim.json').exists());self.check_old()

    def test_old_full_plan_identity_cannot_enter_execution_path(self):
        with patch.object(fit.frozen,'real_guard'),self.assertRaisesRegex(ValueError,'new_exact_plan_authorization_required'):
            fit.main(['--execute-prepared-plan',fit.CLOSED_PLAN])
        self.assertFalse((self.root/'execution_claim.json').exists());self.check_old()

    def test_prepared_execution_reuses_exact_plan_and_cancellation_preserves_preparation(self):
        inspection={'source_sha256':fit.backend.projection.SOURCE_SHA256,
            'matches_approved_wheel':True,'matches_installation_manifest':True}
        fit.setup.write_new(self.report/'projection_preparation_private.json',inspection)
        fit.setup.write_new(self.report/'request_PENDING.json',fit.pending(self.plan))
        fit.status(self.report,self.plan,'preparation_complete_zero_new_model_operations')
        before=fit.setup.environment_files(self.report);original=fit.consent
        def cancel(root,report,plan,release,data,**kw):
            self.assertEqual(plan,self.plan)
            self.assertEqual((report/'plan_private.json').read_bytes(),(self.report/'plan_private.json').read_bytes())
            return original(root,report,plan,release,data,guard=lambda:None,
                confirm=lambda _:'',identity=lambda:self.fail('identity before confirmation'),**kw)
        with patch.object(fit.frozen,'real_guard'),patch.object(fit.frozen,'verify_environment'), \
             patch.object(fit.frozen,'verify_models'),patch.object(fit.backend.projection,'inspect_installed',return_value=inspection), \
             patch.object(sys,'executable',self.plan['runtime_private']['python_private']), \
             patch.object(fit,'make_plan',side_effect=AssertionError('regenerated plan')),patch.object(fit,'consent',side_effect=cancel):
            self.assertEqual(fit.main(['--execute-prepared-plan',fit.digest(self.plan)]),2)
        self.assertEqual(before,fit.setup.environment_files(self.report))
        self.assertFalse((self.root/'execution_claim.json').exists());self.check_old()

    def test_prepared_execution_rejects_wrong_interpreter_before_consent(self):
        with patch.object(fit.frozen,'real_guard'),patch.object(sys,'executable',str(self.parent/'wrong.exe')), \
             patch.object(fit,'consent',side_effect=AssertionError('wrong interpreter')), \
             self.assertRaisesRegex(ValueError,'actual_approved_interpreter_required'):
            fit.main(['--execute-prepared-plan',fit.digest(self.plan)])
        self.assertFalse((self.root/'execution_claim.json').exists());self.check_old()

    def test_new_failure_stays_closed_even_with_zero_reservations(self):
        result=self.consent(confirm=self.answer,worker=lambda *_:(_ for _ in ()).throw(ValueError('fixture')))
        self.assertEqual((result['reservations_consumed'],result['operations_dispatched']),(0,0))
        before=fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError,'preserved_no_retry'):
            self.consent(confirm=lambda _:self.fail('reconsent'))
        with patch.object(fit.frozen,'real_guard'),patch.object(fit,'consent',side_effect=AssertionError('retry')):
            self.assertEqual(fit.main(['--execute-prepared-plan',fit.digest(self.plan)]),0)
        self.assertEqual(before,fit.setup.environment_files(self.root));self.check_old()

    def test_seven_operation_budget_failure_charges_and_completion_remain_strict(self):
        result=self.consent(confirm=self.answer,worker=self.fake_worker(fit.OPS[2]))
        self.assertEqual((result['reservations_consumed'],result['operations_dispatched']),(3,3))
        self.assertFalse(result['model_fit_demonstrated'])
        ledger=fit.Ledger(self.report/'ledger',self.plan)
        with self.assertRaises(ValueError):ledger.reserve(fit.OPS[2],{})
        with self.assertRaises(ValueError):ledger.reserve(fit.OPS[3],{})
        self.check_old()

    def test_success_uses_exact_seven_operations_and_independent_completion_evidence(self):
        result=self.consent(confirm=self.answer,worker=self.fake_worker())
        self.assertEqual((result['reservations_consumed'],result['operations_dispatched']),(7,7))
        self.assertFalse(result['experiment_authorized']);self.assertFalse(result['historical_training_pairing_verified'])
        with self.assertRaises(ValueError):fit.Ledger(self.report/'ledger',self.plan).reserve('extra',{})
        with patch.object(fit.frozen,'verify_models'),patch.object(fit.frozen,'verify_environment'):
            fit.verified_fit(self.report)
        self.check_old()


class CapsuleTests(unittest.TestCase):
    def test_exact_previous_releases_loaders_and_guards_unchanged(self):
        release,data=fit.capsule()
        self.assertEqual(fit.digest(fit.closed_fit.capsule()[0]),fit.CLOSED_RELEASE)
        self.assertEqual(release,package.release(package.source_data()))
        for name,raw in fit.closed_fit.capsule()[1].items():self.assertEqual(raw,data[name])
        self.assertIs(fit.backend,fit.closed_fit.backend)
        self.assertEqual(fit.LIMITS,fit.closed_fit.LIMITS);self.assertEqual(fit.OPS,fit.closed_fit.OPS)
        target=package.DIRECTORY/package.NAME
        self.assertEqual(package.render(),target.read_bytes())
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),target.with_suffix('.cmd.sha256').read_text().split()[0])
        self.assertEqual(package.powershell(),(package.DIRECTORY/'prepare_fit_windows_v4_9_2.ps1').read_bytes())
        with zipfile.ZipFile(io.BytesIO(package.payload())) as z:
            self.assertEqual(z.read('checkpoint_claim_contract_v4_9_2.py'),data['checkpoint_claim_contract_v4_9_2.py'])
            self.assertIn(b'main()',z.read('__main__.py'))

    def test_tampered_source_is_rejected_before_preparation(self):
        original=fit.resource
        with patch.object(fit,'resource',side_effect=lambda n:original(n)+(b' ' if n=='checkpoint_claim_contract_v4_9_2.py' else b'')):
            with self.assertRaisesRegex(ValueError,'source_identity_changed'):fit.capsule()

    def test_real_capsule_and_worker_block_ci_before_any_model_import_or_state(self):
        with tempfile.TemporaryDirectory() as temp:
            capsule=Path(temp)/'new.pyz';capsule.write_bytes(package.payload())
            env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true','LOCALAPPDATA':temp}
            commands=([sys.executable,'-I','-S','-B',str(capsule)],
                [sys.executable,'-I','-S','-B',str(ROOT/'research/prm_arabic_english/checkpoint_fit_worker_v4_9_2.py'),'unused'])
            for cmd in commands:
                r=subprocess.run(cmd,env=env,capture_output=True,text=True)
                self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
                self.assertIn('BLOCKED IN CI',r.stderr)
                self.assertNotIn('No module named',r.stderr)
            self.assertFalse((Path(temp)/'ArabicPRM').exists())

    def test_model_free_diagnostic_emits_only_safe_matching_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'worker_private.log';p.write_text('SECRET PATH /private\nValueError: new_worker_claim_mismatch\n')
            self.assertEqual(fit.failure_marker(p),'new_worker_claim_mismatch')
            self.assertEqual(fit.safe_error(ValueError('/SECRET')),'private_details_require_review')


if __name__=='__main__':unittest.main()
