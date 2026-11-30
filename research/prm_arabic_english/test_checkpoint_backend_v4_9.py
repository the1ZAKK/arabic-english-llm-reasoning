"""Synthetic-only new-claim, shared-loader and native package regressions."""
import ast
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile

import checkpoint_backend_v4_9 as backend
import checkpoint_fit_v4_9 as fit
import gpu_fit_worker_v4_7 as original
import test_gpu_fit_v4_7 as old_tests
import test_startup_projection_v4_7_2 as startup_tests
from test_scoring_diagnosis_v3_1 import recorded

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_checkpoint_backend_windows_v4_9 as package


def guarded_fixture(folder):
    report=Path(folder);report.mkdir();(report/'code').mkdir()
    source=report.parent/'original.pt';source.write_bytes(b'SYNTHETIC: no tensor')
    with patch.object(backend.projection,'install',return_value=None):
        backend.install_runtime_guard(report)
    assert source.read_bytes()==b'SYNTHETIC: no tensor'
    try:source.write_bytes(b'changed')
    except RuntimeError:pass
    else:raise AssertionError('Checkpoint write escaped')
    try:(report/'code/x').write_bytes(b'changed')
    except RuntimeError:pass
    else:raise AssertionError('Source capsule write escaped')
    try:subprocess.Popen(['unapproved-child'])
    except PermissionError:pass
    else:raise AssertionError('Child escaped')
    try:socket.getaddrinfo('unapproved.invalid',80)
    except RuntimeError:pass
    else:raise AssertionError('Network escaped')
    assert source.read_bytes()==b'SYNTHETIC: no tensor'
    assert len(list((report/'denied_actions_private').glob('*.json')))==2
    print('APPROVED MODEL READS; CHECKPOINT/CODE WRITES, PROCESS AND NETWORK BLOCKED')


class NewFitTests(unittest.TestCase):
    def setUp(self):
        # Real immutable-ledger fixture with deliberately failed old fit/probe;
        # only identities of these synthetic inputs are substituted.
        self.old=startup_tests.ScopeTests();self.old.setUp();self.addCleanup(self.old.doCleanups)
        self.parent=self.old.old.parent
        self.root=self.parent/fit.NAMESPACE;(self.root/'reports').mkdir(parents=True)
        self.report=self.root/'reports'/('d'*32);self.report.mkdir()
        self.release,self.data=fit.capsule()
        self.context=fit.old_context(self.parent)
        self.plan=fit.make_plan(self.context,self.release)
        fit.setup.write_new(self.report/'plan_private.json',self.plan)

    def verify(self):fit.verify_original(self.context)
    def approved(self):return fit.approval(self.plan,'SYNTHETIC fixture',datetime.now(timezone.utc).isoformat())
    def answer(self,_):return 'AUTHORIZE NEW FIT '+fit.digest(self.plan)[:12]
    def run_fake(self,fail=None):
        def worker(report,plan):
            ledger=fit.Ledger(report/'ledger',plan)
            def emit(kind,**event):
                self.assertEqual(kind,'outcome');ledger.finish(event['operation'],event['result'])
            original.execute(old_tests.FakeEngine(fail),ledger,request=ledger.reserve,emit=emit)
            fit.setup.write_new(report/'device_private.json',{'fixture_only':True})
        return worker
    def consent(self,**kwargs):
        return fit.consent(self.root,self.report,self.plan,self.release,self.data,
            guard=lambda:None,identity=lambda:'SYNTHETIC fixture',verifier=self.verify,
            preflight=lambda:None,**kwargs)

    def test_distinct_scope_and_old_records_are_immutable_inputs(self):
        fit.validate_plan(self.plan,self.release);self.verify()
        self.assertEqual(self.plan['operations'],list(fit.frozen.OPS))
        self.assertFalse(self.plan['old_claim_reopened'])
        self.assertFalse(self.plan['controlled_experiment_authorized'])
        self.assertEqual(fit.digest(self.plan['legacy_model_plan_private']),fit.previous.EXPECTED_FAILED_PLAN)

    def test_limits_scope_parent_and_backend_cannot_be_substituted(self):
        for change in ({'limits':fit.LIMITS|{'synthetic_forwards':5}},
            {'limits':fit.LIMITS|{'synthetic_forwards':4.0}}, {'operations':list(reversed(fit.OPS))},
            {'startup_checks':2},{'controlled_experiment_authorized':True},
            {'generation_requests_authorized':1},{'scoring_cells_authorized':1},
            {'old_claim_reopened':True},{'release_sha256':'0'*64},
            {'parent_failed_plan_sha256':'0'*64}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                fit.validate_plan(self.plan|change,self.release)

    def test_old_fit_startup_and_install_approvals_cannot_grant_new_fit(self):
        valid=self.approved();fit.validate_approval(valid,self.plan)
        old=fit.frozen.approval(self.plan,'SYNTHETIC fixture',datetime.now(timezone.utc).isoformat())
        for value in (old,valid|{'scope':'installation'},valid|{'plan_sha256':'0'*64},
            valid|{'new_reservations_maximum':8},valid|{'approved':False}):
            with self.assertRaises(ValueError):fit.validate_approval(value,self.plan)

    def test_actual_identity_and_timezone_required(self):
        for name,stamp in (('',datetime.now(timezone.utc).isoformat()),('fixture','2026-01-01T00:00:00'),
            ('fixture',(datetime.now(timezone.utc)+timedelta(days=1)).isoformat())):
            with self.assertRaises(ValueError):fit.approval(self.plan,name,stamp)

    def test_cancel_or_old_confirmation_creates_no_approval_charge_or_worker(self):
        for answer in ('','yes','AUTHORIZE FIT '+fit.digest(self.plan)[:12]):
            with tempfile.TemporaryDirectory() as tmp:
                report=Path(tmp);result=fit.consent(self.root,report,self.plan,self.release,self.data,
                    guard=lambda:None,confirm=lambda _:answer,identity=lambda:self.fail('identity before consent'),
                    worker=lambda *_:self.fail('worker before consent'))
                self.assertEqual(result['reservations_consumed'],0)
                self.assertEqual(result['status'],'cancelled_zero_new_model_operations')
                self.assertFalse((report/'approval_private.json').exists())
        self.assertFalse((self.root/'execution_claim.json').exists());self.verify()

    def test_recheck_failure_before_claim_consumes_no_allowance(self):
        def reject():raise ValueError('model bytes changed')
        with self.assertRaisesRegex(ValueError,'model bytes changed'):
            fit.consent(self.root,self.report,self.plan,self.release,self.data,guard=lambda:None,
                confirm=self.answer,verifier=reject,identity=lambda:self.fail('identity before check'))
        self.assertFalse((self.root/'execution_claim.json').exists());self.verify()

    def test_success_has_seven_charges_and_independent_completion_anchor(self):
        result=self.consent(confirm=self.answer,worker=self.run_fake())
        self.assertEqual(result['status'],'new_bounded_nf4_fit_demonstrated_development_only')
        self.assertEqual((result['reservations_consumed'],result['operations_dispatched']),(7,7))
        self.assertTrue((self.root/'completion_anchor.json').exists())
        self.assertFalse(result['experiment_authorized']);self.verify()
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}), \
             patch.object(fit.frozen,'verify_models'),patch.object(fit.frozen,'verify_environment'):
            fit.verified_fit(self.report)
            (self.report/'device_private.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'completed_fit_evidence_changed'):fit.verified_fit(self.report)

    def test_failure_consumes_reservation_and_never_reopens_old_or_new_claim(self):
        result=self.consent(confirm=self.answer,worker=self.run_fake(fit.OPS[2]))
        self.assertEqual(result['status'],'new_fit_failed_or_interrupted_preserve_both_claims')
        self.assertEqual((result['reservations_consumed'],result['operations_dispatched']),(3,3))
        self.assertFalse((self.root/'completion_anchor.json').exists());self.verify()
        with self.assertRaisesRegex(ValueError,'existing_followup_claim_preserved_no_retry'):
            self.consent(confirm=lambda _:self.fail('retry prompted'),worker=self.run_fake())
        other=self.root/'reports'/('e'*32);other.mkdir()
        with self.assertRaises(FileExistsError):fit.claim(self.root,other,self.plan,self.approved())

    def test_relaunch_of_failed_claim_is_read_only_and_never_offers_new_consent(self):
        self.consent(confirm=self.answer,worker=self.run_fake(fit.OPS[0]))
        before=fit.setup.environment_files(self.root)
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}), \
             patch.object(fit.frozen,'real_guard'),patch.object(fit,'consent',side_effect=AssertionError('repeated consent')):
            self.assertEqual(fit.main(['--offer-new-fit']),0)
        self.assertEqual(before,fit.setup.environment_files(self.root));self.verify()

    def test_relaunch_detects_corrupt_ledger_before_showing_old_success_report(self):
        self.consent(confirm=self.answer,worker=self.run_fake())
        (self.report/'ledger/mirror/00-charge.json').write_text('{}')
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}), \
             patch.object(fit.frozen,'real_guard'),self.assertRaises(ValueError):fit.main([])

    def test_crash_after_charge_is_spent_and_cannot_be_repeated(self):
        fit.claim(self.root,self.report,self.plan,self.approved())
        ledger=fit.Ledger(self.report/'ledger',self.plan);charge=ledger.reserve(fit.OPS[0],{})
        self.assertEqual(len(fit.Ledger(ledger.path,self.plan).read()),1)
        with self.assertRaises(ValueError):ledger.reserve(fit.OPS[0],{})
        ledger.dispatch(fit.OPS[0],charge)
        with self.assertRaises(FileExistsError):ledger.dispatch(fit.OPS[0],charge)
        self.verify()

    def test_corruption_is_not_reported_as_fit_success(self):
        self.consent(confirm=self.answer,worker=self.run_fake())
        (self.report/'ledger/mirror/00-charge.json').write_text('{}')
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}),self.assertRaises(ValueError):
            fit.verified_fit(self.report)
        output=self.root/'fresh-report';output.mkdir()
        result=fit.status(self.report,self.plan,'integrity_review_required',output=output)
        self.assertFalse(result['ledger_integrity']);self.assertFalse(result['model_fit_demonstrated'])

    def test_changed_original_checkpoint_history_prevents_next_preparation(self):
        (self.old.old.old_report/'unapproved-file').write_text('changed')
        with self.assertRaises(ValueError):self.verify()


class BackendTests(unittest.TestCase):
    def test_real_strict_loader_methods_are_shared_without_copy_or_model_import(self):
        self.assertIs(backend.Engine.load_condition,original.Engine.load_condition)
        self.assertIs(backend.Engine.head,original.Engine.head)
        self.assertIs(backend.Engine.load_tokenizer,original.Engine.load_tokenizer)
        old=old_tests.FitTests('test_each_condition_restores_only_its_own_head_with_no_redundant_restore')
        with patch.object(old_tests.w,'Engine',backend.Engine),patch.object(backend,'validate_model_plan'):
            old.test_each_condition_restores_only_its_own_head_with_no_redundant_restore()

    def test_selected_checkpoints_and_unknown_lineage_are_fixed(self):
        p=old_tests.fake_plan();backend.validate_model_plan(p)
        for change in ({'selected':{'base':'B001','adapter':'A001','head':'H001'}},
                       {'historical_training_pairing_verified':True}):
            with self.assertRaises(ValueError):backend.validate_model_plan(p|{'models_private':p['models_private']|change})

    def test_guard_allows_reads_but_blocks_process_network_and_external_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),
                '--guarded-fixture',str(Path(temp)/'report')],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn('APPROVED MODEL READS',r.stdout)

    def test_preallocation_token_or_alignment_failure_never_imports_torch(self):
        e=object.__new__(backend.Engine);e.model=None
        bad=recorded()['items'][0]
        extra=1025-len(bad['input_ids'])
        bad['input_ids'] += [1]*extra;bad['response_offsets'] += [None]*extra
        bad['input_sha256']=fit.digest(bad['input_ids'])
        with patch.dict(sys.modules,{'torch':None}),self.assertRaisesRegex(ValueError,'scoring_token_limit'):
            e.score_values(bad)
        item=recorded()['items'][0]
        with patch.dict(sys.modules,{'torch':None}),self.assertRaisesRegex(ValueError,'condition_not_loaded'):
            e.score_values(item)

    def test_scoring_exact_reward_positions_and_finite_validation_with_fake_arrays(self):
        item=recorded()['items'][0];e=object.__new__(backend.Engine)
        length=len(item['input_ids'])
        class Value:
            shape=(1,length)
            def __init__(self,v):self.v=v
            def all(self):return self
            def item(self):return self.v
            def __getitem__(self,idx):return Value(idx[1]/100)
            def __ge__(self,n):return Value(True)
            def __le__(self,n):return Value(True)
            def __and__(self,v):return Value(True)
        class Context:
            def __enter__(self):return self
            def __exit__(self,*a):pass
        values=Value(True);e.model=lambda **kw:(object(),None,values)
        fake=types.SimpleNamespace(long='FAKE',tensor=lambda *a,**k:object(),ones_like=lambda _:object(),
            inference_mode=Context,isfinite=lambda _:Value(True))
        with patch.dict(sys.modules,{'torch':fake}):
            self.assertEqual(e.score_values(item),[i/100 for i in item['reward_positions']])
            fake.isfinite=lambda _:Value(False)
            with self.assertRaisesRegex(ValueError,'nonfinite'):e.score_values(item)
            values.shape=(1,1)
            with self.assertRaisesRegex(ValueError,'shape'):e.score_values(item)

    def test_both_conditions_share_precision_inputs_and_extraction_but_keep_distinct_heads(self):
        p=old_tests.fake_plan();a=p['models_private']['artifacts_private']
        a[0].update(checkpoint_file_sha256='5'*64,checkpoint={'head':{'fixture':True}})
        a[1].update(sha256='6'*64)
        device=dict(name='SYNTHETIC GPU',compute_capability=[7,5],total_gpu_bytes=6*1024**3,
            torch='2.8.0+cu126',cuda_build='12.6')
        c=backend.conditions(p,device,'7'*64)
        base,adapted=c['base_nf4'],c['adapter_nf4']
        for key in base:
            if key not in ('adapter_bundle_sha256','reward_head_sha256'):self.assertEqual(base[key],adapted[key])
        self.assertIsNone(base['adapter_bundle_sha256']);self.assertNotEqual(base['reward_head_sha256'],adapted['reward_head_sha256'])

    def test_release_launcher_and_all_previous_fingerprints_reproduce(self):
        release,data=fit.capsule();self.assertEqual(release,package.release(package.source_data()))
        p=ROOT/'research/prm_arabic_english'/package.NAME
        self.assertEqual(package.render(),p.read_bytes())
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),p.with_suffix('.cmd.sha256').read_text().split()[0])
        self.assertEqual(fit.digest(fit.previous.capsule()[0]),fit.PREVIOUS_RELEASE)
        self.assertEqual(fit.digest(fit.frozen.capsule()[0]),backend.OLD_RELEASE)
        with zipfile.ZipFile(io.BytesIO(package.payload())) as z:
            self.assertTrue(all(i.compress_type==0 and i.create_system==3 for i in z.infolist()))
            self.assertEqual(z.read('checkpoint_backend_v4_9.py'),data['checkpoint_backend_v4_9.py'])

    def test_changed_capsule_rejected_before_preparation(self):
        old=fit.resource
        with patch.object(fit,'resource',side_effect=lambda n:old(n)+(b' ' if n=='checkpoint_backend_v4_9.py' else b'')):
            with self.assertRaisesRegex(ValueError,'source_identity_changed'):fit.capsule()

    def test_worker_and_packaged_default_block_ci_before_any_model_import(self):
        env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true'}
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'capsule.pyz';p.write_bytes(package.payload())
            for command in ([sys.executable,'-I','-S','-B',str(p)],
                [sys.executable,'-I','-S','-B',str(ROOT/'research/prm_arabic_english/checkpoint_fit_worker_v4_9.py'),'anything']):
                r=subprocess.run(command,capture_output=True,text=True,env=env)
                self.assertNotEqual(r.returncode,0);self.assertIn('BLOCKED IN CI',r.stderr)
                self.assertNotIn('No module named',r.stderr)

    def test_no_generation_training_download_scheduling_or_budget_activation_api(self):
        for name in ('checkpoint_backend_v4_9.py','checkpoint_fit_v4_9.py','checkpoint_fit_worker_v4_9.py'):
            tree=ast.parse((ROOT/'research/prm_arabic_english'/name).read_bytes())
            calls=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
            self.assertFalse(set(calls)&{'generate','backward','save_pretrained','snapshot_download','hf_hub_download','activate'})


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--guarded-fixture':guarded_fixture(sys.argv[2])
    else:unittest.main()
