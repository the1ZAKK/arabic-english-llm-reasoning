"""Synthetic-only exact-plan handoff; never run a model or an actual interpreter stub."""
import copy
import functools
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/prm_arabic_english'))

import execute_prepared_fit_v4_9_1 as h
import checkpoint_fit_v4_9_1 as fit
import test_checkpoint_wheel_v4_9_1 as fixtures

sys.path.insert(0,str(ROOT/'scripts'))
import build_checkpoint_wheel_windows_v4_9_1 as capsule
import build_prepared_fit_handoff_v4_9_1 as handoff


class ExactPlanTests(unittest.TestCase):
    def setUp(self):
        self.case=fixtures.RepairedFitScopeTests();self.case.setUp();self.addCleanup(self.case.doCleanups)
        self.source=self.case.report;self.root=self.case.root
        self.plan=copy.deepcopy(self.case.plan);self.release,self.data=fit.capsule()
        env=self.case.parent/'SYNTHETIC-runtime';exe=env/'Scripts/python.exe';exe.parent.mkdir(parents=True);exe.write_bytes(b'SYNTHETIC executable; never run')
        manifest=self.case.parent/'installed_files_private.json'
        manifest.write_text(json.dumps({'Scripts/python.exe':{'sha256':fit.setup.sha(exe),'bytes':exe.stat().st_size}}))
        runtime=self.plan['runtime_private'];runtime.update(python_private=str(exe),destination_private=str(env),
            installed_manifest_path_private=str(manifest),installed_manifest_sha256=fit.setup.sha(manifest),
            base_identity_private={'bootstrap_files_sha256':{str(exe):fit.setup.sha(exe)}})
        self.plan['legacy_model_plan_private']['runtime_private']=runtime
        parent=fit.digest(self.plan['legacy_model_plan_private']);self.plan['parent_failed_plan_sha256']=parent
        p=patch.object(fit.previous,'EXPECTED_FAILED_PLAN',parent);p.start();self.addCleanup(p.stop)
        (self.source/'plan_private.json').write_text(json.dumps(self.plan,sort_keys=True,indent=2)+'\n')
        self.sha=fit.digest(self.plan)
        fit.setup.write_new(self.source/'share_status.json',{'plan_sha256':self.sha,'release_sha256':h.RELEASE_SHA,
            'status':'preparation_complete_zero_new_model_operations','installed_source_matches_approved_wheel':True,
            'installed_source_matches_installation_manifest':True,'ledger_integrity':True,'preparation_is_model_free':True,
            'active_experiment_budget':False,'experiment_authorized':False,'installed_packages_modified':False,
            'old_claim_reopened':False,'model_fit_demonstrated':False,'reservations_consumed':0,'operations_dispatched':0,
            'generation_requests':0,'benchmark_scoring_cells':0})
        fit.setup.write_new(self.source/'request_PENDING.json',{'plan_sha256':self.sha,'approved':False,'approved_by':None,
            'approved_at_utc':None,'new_model_reservations_authorized':0,'proposed_limits':dict(fit.LIMITS),'controlled_experiment_authorized':False})
        self.inspection={'source_sha256':fit.backend.projection.SOURCE_SHA256,'matches_approved_wheel':True,'matches_installation_manifest':True}
        fit.setup.write_new(self.source/'projection_preparation_private.json',self.inspection)
        for p in [patch.object(h,'PLAN_SHA',self.sha),patch.object(h,'READY_REPORT_SHA',fit.setup.sha(self.source/'share_status.json')),
                  patch.dict(os.environ,{'LOCALAPPDATA':str(self.case.parent.parent)}),
                  patch.object(fit,'verify_original'),patch.object(fit.frozen,'verify_environment'),patch.object(fit.frozen,'verify_models'),
                  patch.object(fit.backend.projection,'inspect_installed',return_value=self.inspection)]:
            p.start();self.addCleanup(p.stop)
        self.snapshot=fit.setup.environment_files(self.source)

    def execute(self,answer='',fail=None):
        consent=functools.partial(fit.consent,guard=lambda:None,identity=lambda:'SYNTHETIC fixture',
            preflight=lambda:None,worker=self.case.run_fake(fail))
        with patch.object(sys,'executable',self.plan['runtime_private']['python_private']),patch.object(sys,'version_info',(3,11,9)):
            return h.execute(fit,self.release,self.data,confirm=lambda _:answer,consent=consent)

    def test_inspection_is_read_only_and_returns_bound_interpreter(self):
        root,source,plan,snap=h.inspect_prepared(fit,self.release)
        self.assertEqual(source,self.source);self.assertEqual(snap,self.snapshot)
        self.assertEqual(fit.digest(plan),self.sha);self.assertEqual(fit.setup.environment_files(self.source),self.snapshot)
        self.assertFalse((root/'execution_claim.json').exists())

    def test_altered_plan_or_scope_stops_without_regeneration(self):
        plan=copy.deepcopy(self.plan);plan['limits']['synthetic_forwards']=5
        (self.source/'plan_private.json').write_text(json.dumps(plan))
        with patch.object(fit,'make_plan',side_effect=AssertionError('regenerated')),self.assertRaises(ValueError):h.inspect_prepared(fit,self.release)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_changed_reviewed_report_or_pending_request_is_not_accepted(self):
        for name in ('share_status.json','request_PENDING.json'):
            p=self.source/name;raw=p.read_bytes();p.write_text('{}')
            with self.assertRaises(ValueError):h.inspect_prepared(fit,self.release)
            p.write_bytes(raw)

    def test_duplicate_prepared_identity_is_ambiguous_and_stops(self):
        other=self.root/'reports'/('e'*32);other.mkdir();(other/'plan_private.json').write_bytes((self.source/'plan_private.json').read_bytes())
        with self.assertRaisesRegex(ValueError,'Exactly one'):h.inspect_prepared(fit,self.release)

    def test_any_prior_followup_claim_blocks_without_overwriting_it(self):
        p=self.root/'execution_claim.json';fit.setup.write_new(p,{'fixture_only':'already spent'})
        old=p.read_bytes()
        with self.assertRaisesRegex(ValueError,'Existing follow-up claim'):h.inspect_prepared(fit,self.release)
        self.assertEqual(p.read_bytes(),old)

    def test_changed_interpreter_bytes_fail_before_invocation(self):
        Path(self.plan['runtime_private']['python_private']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'interpreter bytes'):h.inspect_prepared(fit,self.release)

    def test_cancellation_preserves_preparation_and_creates_no_model_claim(self):
        self.assertEqual(self.execute(),2)
        reports=[p for p in (self.root/'reports').iterdir() if p!=self.source];self.assertEqual(len(reports),1)
        result=fit.load(reports[0]/'share_status.json')
        self.assertEqual(result['reservations_consumed'],0);self.assertFalse((self.root/'execution_claim.json').exists())
        self.assertEqual((reports[0]/'plan_private.json').read_bytes(),(self.source/'plan_private.json').read_bytes())
        self.assertEqual(fit.setup.environment_files(self.source),self.snapshot)

    def test_success_uses_same_plan_and_real_seven_operation_protocol_with_fake_engine(self):
        with patch.object(fit,'main',side_effect=AssertionError('CLI regenerates')),patch.object(fit,'make_plan',side_effect=AssertionError('regenerates')):
            self.assertEqual(self.execute('AUTHORIZE NEW FIT '+self.sha[:12]),0)
        claim=fit.load(self.root/'execution_claim.json');self.assertEqual(claim['plan_sha256'],self.sha)
        target=self.root/'reports'/claim['report_id'];fit.verified_fit(target)
        self.assertEqual((target/'plan_private.json').read_bytes(),(self.source/'plan_private.json').read_bytes())
        self.assertEqual(len(fit.Ledger(target/'ledger',self.plan).read()),7)
        self.assertEqual(fit.setup.environment_files(self.source),self.snapshot)

    def test_failure_keeps_spent_reservations_and_relaunch_cannot_repeat(self):
        self.assertEqual(self.execute('AUTHORIZE NEW FIT '+self.sha[:12],fit.OPS[2]),1)
        claim=fit.load(self.root/'execution_claim.json');report=self.root/'reports'/claim['report_id']
        self.assertEqual(len(fit.Ledger(report/'ledger',self.plan).read()),3)
        before=fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError,'Existing follow-up claim'):self.execute('AUTHORIZE NEW FIT '+self.sha[:12])
        self.assertEqual(fit.setup.environment_files(self.root),before)

    def test_protected_precheck_failure_cannot_create_an_execution_report(self):
        before=set((self.root/'reports').iterdir())
        with patch.object(fit.frozen,'verify_environment',side_effect=ValueError('changed')):
            with self.assertRaisesRegex(ValueError,'changed'):self.execute('AUTHORIZE NEW FIT '+self.sha[:12])
        self.assertEqual(set((self.root/'reports').iterdir()),before)


class PackagingTests(unittest.TestCase):
    def test_unchanged_capsule_identity_is_the_one_already_approved(self):
        self.assertEqual(hashlib.sha256(capsule.payload()).hexdigest(),h.CAPSULE_SHA)
        self.assertEqual(fit.digest(fit.capsule()[0]),h.RELEASE_SHA)

    def test_pasteable_handoff_is_reproducible_and_contains_only_the_reviewed_helper(self):
        import base64
        target=handoff.TARGET
        self.assertEqual(target.read_bytes(),handoff.render())
        text=target.read_text();encoded=text.split("$AP_HelperEncoded = @'\n",1)[1].split("\n'@",1)[0]
        self.assertEqual(base64.b64decode(encoded),Path(h.__file__).read_bytes())
        self.assertIn(hashlib.sha256(Path(h.__file__).read_bytes()).hexdigest(),text)
        self.assertNotIn('Invoke-WebRequest',text);self.assertNotIn('Invoke-RestMethod',text)
        self.assertNotIn('Set-ExecutionPolicy',text);self.assertNotIn('Remove-Item',text)

    def test_exact_approved_capsule_can_be_imported_as_data_without_running_its_main(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'source.pyz';p.write_bytes(capsule.payload())
            code="import importlib.util,sys; s=importlib.util.spec_from_file_location('handoff',sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); f,r,d=m.load_controller(sys.argv[2]); assert f.digest(r)==m.RELEASE_SHA; assert 'torch' not in sys.modules; print('EXACT SOURCE IMPORT VERIFIED; ZERO MODEL IMPORTS')"
            r=subprocess.run([sys.executable,'-I','-S','-B','-c',code,str(Path(h.__file__)),str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn('ZERO MODEL IMPORTS',r.stdout)

    def test_ci_guard_blocks_before_reading_capsule_or_state(self):
        with tempfile.TemporaryDirectory() as temp:
            r=subprocess.run([sys.executable,'-I','-S','-B',str(Path(h.__file__)),
                '--execute-approved-plan','--capsule',str(Path(temp)/'missing.pyz')],
                env=os.environ|{'CI':'true','LOCALAPPDATA':temp},capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0);self.assertIn('BLOCKED IN CI',r.stderr)
            self.assertFalse(list(Path(temp).iterdir()))


if __name__=='__main__':unittest.main()
