"""Synthetic exceptions/closed ledgers only; no checkpoint tensors or model calls."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import fit_failure_evidence_v4_10 as review
import checkpoint_fit_v4_9_2 as fit
import test_checkpoint_claim_v4_9_2 as fixtures
import gpu_fit_worker_v4_7 as protocol

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_fit_failure_inspector_windows_v4_10 as package
WRAPPER="Unable to load weights from pytorch checkpoint file '/PRIVATE/model.bin'. If TF 2.0, set from_tf=True."


class CauseTests(unittest.TestCase):
    def wrapped(self,inner):
        try:
            try:raise inner
            except BaseException:
                try:raise UnicodeDecodeError('utf8',b'\xff',0,1,'SYNTHETIC text probe failed')
                except UnicodeDecodeError:raise OSError(WRAPPER)
        except OSError as exc:return exc

    def test_generic_tf_hint_is_not_a_diagnosis_for_three_distinct_causes(self):
        for inner in (PermissionError('PRIVATE permission reason'),EOFError('PRIVATE EOF reason'),
                      RuntimeError('CUDA out of memory; SYNTHETIC')):
            e=self.wrapped(inner);g=review.exception_graph(e)
            self.assertEqual(g['nodes'][0]['type_private'],'OSError')
            self.assertEqual(g['nodes'][-1]['type_private'],type(inner).__name__)
            self.assertEqual(g['nodes'][0]['__context__'],1)
            self.assertEqual(g['nodes'][1]['__context__'],2)
            self.assertEqual(str(e),WRAPPER)
        self.assertEqual(review.signals([WRAPPER]),['generic_transformers_checkpoint_wrapper'])

    def test_explicit_cause_suppressed_context_and_cycle_are_preserved_bounded(self):
        a=ValueError('PRIVATE a');b=RuntimeError('PRIVATE b');a.__cause__=b;b.__context__=a
        g=review.exception_graph(a)
        self.assertEqual(len(g['nodes']),2);self.assertEqual(g['nodes'][1]['__context__'],0)
        self.assertTrue(g['nodes'][0]['suppress_context']);self.assertFalse(g['truncated'])
        group=ExceptionGroup('SYNTHETIC',[ValueError(str(i)) for i in range(20)])
        limited=review.exception_graph(group,limit=4)
        self.assertEqual(len(limited['nodes']),4);self.assertTrue(limited['truncated'])
        self.assertEqual(limited['nodes'][0]['group_children'][:4],[1,2,3,'not_captured_due_to_limit'])

    def test_one_future_authorized_callback_no_retry_and_same_exception_rethrown(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp);e=self.wrapped(EOFError('PRIVATE root'))
            calls=[]
            def call():calls.append(1);raise e
            with self.assertRaises(OSError) as got:review.observe_one_authorized_load(call,report)
            self.assertIs(got.exception,e);self.assertEqual(calls,[1])
            result=json.loads((report/'load_exception_private.json').read_bytes())
            self.assertEqual(result['nodes'][-1]['type_private'],'EOFError')

    def test_existing_private_capture_is_never_overwritten_or_original_error_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'load_exception_private.json').write_text('ORIGINAL CAPTURE')
            error=OSError('SYNTHETIC failure')
            with self.assertRaises(OSError) as got:
                review.observe_one_authorized_load(lambda:(_ for _ in ()).throw(error),p)
            self.assertIs(got.exception,error)
            self.assertEqual((p/'load_exception_private.json').read_text(),'ORIGINAL CAPTURE')

    def test_closed_history_callback_is_not_invoked_and_success_has_no_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            closed=Path(tmp)/'gpu-fit-followup-v4-9-2/reports/old';closed.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'never_write_closed_history'):
                review.observe_one_authorized_load(lambda:self.fail('closed callback executed'),closed)
            fresh=Path(tmp)/'new';fresh.mkdir()
            self.assertEqual(review.observe_one_authorized_load(lambda:42,fresh),42)
            self.assertEqual(list(fresh.iterdir()),[])

    def test_message_markers_distinguish_reported_restrictions_without_format_inference(self):
        self.assertEqual(review.signals(['weights_only=True; regular configuration']),[])
        self.assertIn('weights_only_restriction_reported',review.signals(['WeightsUnpickler error: Unsupported global: PRIVATE']))
        self.assertIn('write_denial_reported',review.signals(['Write outside new fit report blocked']))
        self.assertNotIn('cuda_oom_reported',review.signals([WRAPPER]))


class ClosedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.case=fixtures.ClaimIntegrationTests();self.case.setUp();self.addCleanup(self.case.doCleanups)
        self.root=self.case.root;self.report=self.case.report
        patcher=patch.object(review,'PLAN',fit.digest(self.case.plan));patcher.start();self.addCleanup(patcher.stop)
        fit.setup.write_new(self.report/'projection_preparation_private.json',{
            'source_sha256':fit.backend.projection.SOURCE_SHA256,
            'matches_approved_wheel':True,'matches_installation_manifest':True})
        def worker(report,plan):
            ledger=fit.Ledger(report/'ledger',plan)
            class Fake:
                inputs={}
                def operate(self,op):
                    if op=='tokenizer_load':return {'SYNTHETIC':True}
                    raise OSError(WRAPPER)
            protocol.execute(Fake(),ledger,request=ledger.reserve,
                emit=lambda kind,**e:ledger.finish(e['operation'],e['result']))
        self.case.consent(confirm=self.case.answer,worker=worker)

    def test_actual_frozen_ledger_approval_claim_validated_readonly_and_private_paths_not_shared(self):
        before=fit.setup.environment_files(self.root)
        with patch.dict(sys.modules,{n:None for n in ('torch','transformers','peft','bitsandbytes')}), \
             patch.object(fit,'consent',side_effect=AssertionError('consent')), \
             patch.object(fit,'run_worker',side_effect=AssertionError('worker')), \
             patch.object(subprocess,'Popen',side_effect=AssertionError('new process')):
            public,private=review.retained(self.root,fit)
        self.assertEqual(public['reservations_consumed'],2);self.assertTrue(public['ledger_integrity_verified'])
        self.assertEqual(public['completed_tokenizer_loads'],1)
        self.assertEqual(public['completed_condition_loads'],0)
        self.assertEqual(public['status'],'underlying_exception_not_retained_in_available_artifacts')
        self.assertFalse(public['root_cause_established']);self.assertFalse(public['TensorFlow_format_established'])
        self.assertNotIn('PRIVATE',json.dumps(public));self.assertIn('PRIVATE',json.dumps(private))
        self.assertEqual(before,fit.setup.environment_files(self.root))
        self.assertEqual(public['new_model_operations'],0);self.assertEqual(public['model_tensor_reads'],0)

    def test_retained_guard_denials_are_reported_without_argv_paths_or_environment(self):
        p=self.report/'denied_actions_private';p.mkdir()
        fit.setup.write_new(p/'0000.json',{'event':'subprocess.Popen','exception':'PermissionError',
            'argv_private':'SECRET user path','executable_private':'SECRET exe',
            'frames_private':[{'module_private':'torch.serialization','filename_private':'SECRET filename'}]})
        public,_=review.retained(self.root,fit)
        self.assertEqual(public['denied_actions'],[{'event':'subprocess.Popen','exception':'PermissionError','caller_groups':['torch']}])
        self.assertEqual(public['status'],'retained_loader_signals_found_needs_review')
        self.assertNotIn('SECRET',json.dumps(public));self.assertFalse(public['root_cause_established'])

    def test_ledger_corruption_is_not_treated_as_a_valid_failed_run(self):
        (self.report/'ledger/mirror/01-charge.json').write_text('{}')
        with self.assertRaises(ValueError):review.retained(self.root,fit)

    def test_changed_claim_or_report_counters_stop_before_diagnostic_conclusions(self):
        path=self.root/'execution_claim.json';good=path.read_bytes();value=fit.load(path)
        path.write_text(json.dumps(value|{'schema':'arbitrary'}))
        with self.assertRaisesRegex(ValueError,'claim_mismatch'):review.retained(self.root,fit)
        path.write_bytes(good)
        path=self.report/'share_status.json';value=fit.load(path)
        path.write_text(json.dumps(value|{'reservations_consumed':0}))
        with self.assertRaisesRegex(ValueError,'status_changed'):review.retained(self.root,fit)

    def test_input_change_during_read_is_detected(self):
        original=fit.setup.environment_files;count=0
        def altered(p):
            nonlocal count
            result=original(p)
            if Path(p)==self.root:
                count+=1
                if count>1:result['SYNTHETIC concurrent edit']={'sha256':'0'*64,'bytes':0}
            return result
        with patch.object(fit.setup,'environment_files',side_effect=altered),self.assertRaisesRegex(ValueError,'during_readonly'):
            review.retained(self.root,fit)


class PackageTests(unittest.TestCase):
    def test_new_readonly_package_and_unchanged_model_source_reproduce(self):
        p=package.DIRECTORY/package.NAME
        self.assertEqual(package.render(),p.read_bytes())
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),p.with_suffix('.cmd.sha256').read_text().split()[0])
        self.assertEqual(fit.digest(fit.capsule()[0]),review.RELEASE)
        self.assertEqual(review.verify_source(package.old.payload()),fit.capsule()[0])
        with self.assertRaises(ValueError):review.verify_source(package.old.payload()+b'x')

    def test_capsule_selfcheck_and_default_CI_guard_never_create_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            capsule=Path(tmp)/'review.pyz';capsule.write_bytes(package.payload())
            env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true','LOCALAPPDATA':tmp}
            ok=subprocess.run([sys.executable,'-I','-S','-B',str(capsule),'--self-check'],capture_output=True,text=True,env=env)
            self.assertEqual(ok.returncode,0,ok.stderr)
            stopped=subprocess.run([sys.executable,'-I','-S','-B',str(capsule)],capture_output=True,text=True,env=env)
            self.assertNotEqual(stopped.returncode,0);self.assertNotIn('No module named',stopped.stderr)
            self.assertFalse((Path(tmp)/'ArabicPRM').exists())

    def test_module_import_is_stdlib_only(self):
        script="import sys;sys.path.insert(0,sys.argv[1]);import fit_failure_evidence_v4_10;assert not any(n in sys.modules for n in ('torch','transformers','peft','bitsandbytes'));print('STDLIB ONLY')"
        r=subprocess.run([sys.executable,'-I','-S','-B','-c',script,str(ROOT/'research/prm_arabic_english')],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertIn('STDLIB ONLY',r.stdout)

    def test_actual_verified_controller_can_be_read_without_torch_or_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'approved.pyz';p.write_bytes(package.old.payload())
            script="import sys;sys.path.insert(0,sys.argv[1]);import fit_failure_evidence_v4_10 as r;f=r.load_controller(sys.argv[2]);assert f.digest(f.capsule()[0])==r.RELEASE;assert not any(n in sys.modules for n in ('torch','transformers','peft','bitsandbytes'));print('FROZEN CONTROLLER READ ONLY')"
            out=subprocess.run([sys.executable,'-I','-S','-B','-c',script,
                str(ROOT/'research/prm_arabic_english'),str(p)],capture_output=True,text=True)
            self.assertEqual(out.returncode,0,out.stderr);self.assertIn('CONTROLLER READ ONLY',out.stdout)


if __name__=='__main__':unittest.main()
