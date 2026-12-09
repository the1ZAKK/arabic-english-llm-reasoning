"""Approved-wheel bytes plus synthetic runtime/ledger fixtures; no real models."""
import ast
import base64
import copy
import hashlib
import importlib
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

import checkpoint_fit_v4_9_1 as fit
import checkpoint_backend_v4_9_1 as backend
import startup_wheel_projection_v4_9_1 as projection
import startup_projection_v4_7_2 as git_projection
import test_checkpoint_backend_v4_9 as old_tests
import test_startup_projection_v4_7_2 as startup_tests

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'research/checkpoint_wheel_v4_9_1/evidence/bnb_0482_windows_wheel_utils.py'
EVIDENCE=ROOT/'research/checkpoint_wheel_v4_9_1/wheel_source_evidence.json'
sys.path.insert(0,str(ROOT/'scripts'))
import build_checkpoint_wheel_windows_v4_9_1 as package
import audit_bnb_wheel_source_v4_9_1 as wheel_audit


def guarded_fixture(folder):
    report=Path(folder);report.mkdir();(report/'code').mkdir()
    original=report.parent/'checkpoint.pt';original.write_bytes(b'SYNTHETIC: no tensor')
    with patch.object(projection,'install',return_value=None):backend.install_runtime_guard(report)
    assert original.read_bytes()==b'SYNTHETIC: no tensor'
    for action,exception in ((lambda:original.write_bytes(b'changed'),RuntimeError),
        (lambda:(report/'code/new.py').write_bytes(b'changed'),RuntimeError),
        (lambda:subprocess.Popen(['unapproved']),PermissionError),
        (lambda:socket.getaddrinfo('unapproved.invalid',80),RuntimeError)):
        try:action()
        except exception:pass
        else:raise AssertionError('Guard weakened')
    print('UNCHANGED WRITE, PROCESS AND NETWORK GUARDS VERIFIED')


class WheelProjectionTests(unittest.TestCase):
    def test_fixture_binds_actual_approved_wheel_and_RECORD_not_git_source(self):
        raw=SOURCE.read_bytes();e=json.loads(EVIDENCE.read_bytes());w=wheel_audit.approved()
        self.assertEqual(e['wheel']['sha256'],w['sha256']);self.assertEqual(e['approved_lock_sha256'],fit.frozen.LOCK)
        self.assertEqual((len(raw),raw.count(b'\r\n'),raw.count(b'\n')),(1892,83,83))
        self.assertEqual(hashlib.sha256(raw).hexdigest(),projection.SOURCE_SHA256)
        self.assertEqual(e['member']['record_hash'],'sha256='+base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip('='))
        self.assertEqual(e['member']['record_size'],str(len(raw)))
        # This reproduces the actual defect: Git-fixture-only tests could not
        # reveal that the approved Windows wheel was rejected before any plan.
        with self.assertRaisesRegex(ValueError,'source_mismatch'):git_projection.project(raw)
        projection.project(raw)

    def test_wheel_and_git_differ_only_in_eol_not_statements(self):
        raw=SOURCE.read_bytes();git=(ROOT/'research/gpu_fit_startup_v4_7_2/evidence/bnb_0482_backend_utils.py').read_bytes()
        self.assertEqual(raw.replace(b'\r\n',b'\n'),git)
        self.assertEqual(ast.dump(ast.parse(raw)),ast.dump(ast.parse(git)))
        self.assertNotEqual(hashlib.sha256(raw).digest(),hashlib.sha256(git).digest())

    def test_projection_changes_exactly_one_AST_assignment_and_preserves_CRLF_bytes(self):
        raw=SOURCE.read_bytes();result=projection.project(raw)
        self.assertEqual(result,raw.replace(projection.ORIGINAL,projection.PROJECTED,1))
        self.assertEqual(result.count(b'\r\n'),83)
        a,b=ast.parse(raw),ast.parse(result);a.body[-1].value=ast.Constant(value=None)
        self.assertEqual(ast.dump(a),ast.dump(b))
        self.assertEqual(result.replace(projection.PROJECTED,projection.ORIGINAL,1),raw)

    def test_no_normalized_mixed_newline_or_other_arbitrary_source_is_accepted(self):
        raw=SOURCE.read_bytes()
        for bad in (raw.replace(b'\r\n',b'\n'),raw.replace(b'\r\n',b'\n',1),raw+b'\r\n',
                    b'\xef\xbb\xbf'+raw,raw.replace(b'0.696192',b'0.666666')):
            with self.subTest(sha=hashlib.sha256(bad).hexdigest()),self.assertRaisesRegex(ValueError,'source_mismatch'):
                projection.project(bad)

    def make_installed(self,temp):
        root=Path(temp);source=root/'env'/projection.INSTALLED_MEMBER;source.parent.mkdir(parents=True)
        source.write_bytes(SOURCE.read_bytes());manifest=root/'installed_files_private.json'
        manifest.write_text(json.dumps({projection.INSTALLED_MEMBER:{'sha256':projection.SOURCE_SHA256,'bytes':1892}}))
        runtime={'destination_private':str(root/'env'),'installed_manifest_path_private':str(manifest),
            'installed_manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'lock_sha256':fit.frozen.LOCK}
        return source,manifest,runtime

    def test_installed_source_is_checked_against_original_manifest_without_imports_or_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            source,manifest,runtime=self.make_installed(temp)
            before={str(p):p.read_bytes() for p in Path(temp).rglob('*') if p.is_file()};modules=set(sys.modules)
            result=projection.inspect_installed(runtime)
            self.assertTrue(result['matches_installation_manifest']);self.assertTrue(result['matches_approved_wheel'])
            self.assertEqual(result['source_sha256'],projection.SOURCE_SHA256)
            self.assertEqual(result['library_imports'],0);self.assertEqual(set(sys.modules),modules)
            self.assertEqual(before,{str(p):p.read_bytes() for p in Path(temp).rglob('*') if p.is_file()})

    def test_tampered_manifest_or_file_and_different_lock_fail_closed(self):
        for mode in ('manifest','file','lock','record'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as temp:
                source,manifest,runtime=self.make_installed(temp)
                if mode=='manifest':manifest.write_text('{}')
                elif mode=='file':source.write_bytes(source.read_bytes()+b'\r\n')
                elif mode=='lock':runtime['lock_sha256']='0'*64
                else:
                    manifest.write_text(json.dumps({projection.INSTALLED_MEMBER:{'sha256':'0'*64,'bytes':1892}}))
                    runtime['installed_manifest_sha256']=hashlib.sha256(manifest.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):projection.inspect_installed(runtime)

    def test_actual_wheel_source_runs_in_memory_with_fake_modules_and_original_bytes_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);source=folder/'utils.py';source.write_bytes(SOURCE.read_bytes())
            report=folder/'report';report.mkdir()
            modules=startup_tests.fake_modules();modules['bitsandbytes.backends'].__path__=[str(folder)]
            finder=projection.ProjectionFinder(source,report)
            with patch.dict(sys.modules,modules|{'triton':None}),patch.object(projection,'check_profile'), \
                 patch.object(sys,'meta_path',[finder]+sys.meta_path):
                imported=importlib.import_module(projection.MODULE)
                self.assertIsNone(imported.GAUDI_SW_VER)
                self.assertEqual(fit.load(report/'gaudi_projection_completed.json'),{'spec':projection.SPEC})
                self.assertEqual(source.read_bytes(),SOURCE.read_bytes())
                with self.assertRaisesRegex(ValueError,'reload_forbidden'):finder.find_spec(projection.MODULE,[str(folder)],target=imported)
            self.assertFalse((folder/'__pycache__').exists())

    def test_profile_and_import_origin_are_not_weakened(self):
        # Same exact Windows CPython/CUDA/BNB qualification function as before.
        a=git_projection.check_profile;b=projection.check_profile
        self.assertEqual(a.__code__.co_code,b.__code__.co_code)
        with patch.object(sys,'platform','linux'),self.assertRaisesRegex(ValueError,'unsupported_profile'):b()
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'utils.py').write_bytes(SOURCE.read_bytes())
            with self.assertRaisesRegex(ValueError,'origin_mismatch'):
                projection.ProjectionFinder(p/'other.py',p).find_spec(projection.MODULE,[str(p)])
        with patch.dict(sys.modules,{projection.MODULE:types.ModuleType(projection.MODULE)}):
            with self.assertRaisesRegex(ValueError,'already_imported'):projection.install(Path('UNUSED'))

    def test_runtime_guard_and_checkpoint_loader_are_unchanged(self):
        self.assertIs(backend.Engine,old_tests.backend.Engine)
        self.assertIs(backend.validate_model_plan,old_tests.backend.validate_model_plan)
        with tempfile.TemporaryDirectory() as temp:
            r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--guarded-fixture',str(Path(temp)/'report')],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('UNCHANGED WRITE',r.stdout)

    def test_all_historical_capsules_and_new_package_hashes_reproduce(self):
        self.assertEqual(fit.digest(fit.prior_fit.capsule()[0]),fit.FAILED_RELEASE)
        self.assertEqual(fit.capsule()[0],package.release(package.source_data()))
        target=ROOT/'research/prm_arabic_english'/package.NAME
        self.assertEqual(package.render(),target.read_bytes())
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),target.with_suffix('.cmd.sha256').read_text().split()[0])
        with zipfile.ZipFile(io.BytesIO(package.payload())) as z:
            main=z.read('__main__.py').decode()
            self.assertIn('main([])',main);self.assertNotIn('--offer-new-fit',main)
            self.assertEqual(z.read('startup_projection_v4_7_2.py'),fit.prior_fit.capsule()[1]['startup_projection_v4_7_2.py'])

    def test_source_tampering_and_CI_default_execution_stop_before_any_import_or_state(self):
        original=fit.resource
        with patch.object(fit,'resource',side_effect=lambda n:original(n)+(b' ' if n=='startup_wheel_projection_v4_9_1.py' else b'')):
            with self.assertRaisesRegex(ValueError,'source_identity_changed'):fit.capsule()
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'capsule.pyz';p.write_bytes(package.payload())
            env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true','LOCALAPPDATA':temp}
            r=subprocess.run([sys.executable,'-I','-S','-B',str(p)],env=env,capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0);self.assertIn('BLOCKED IN CI',r.stderr)
            self.assertFalse((Path(temp)/'ArabicPRM').exists())


class RepairedFitScopeTests(old_tests.NewFitTests):
    # Exercise all original scope/ledger regressions against the separate repair,
    # without modifying any historical source or loading a model.
    def setUp(self):
        p=patch.object(old_tests,'fit',fit);p.start();self.addCleanup(p.stop)
        self.old=startup_tests.ScopeTests();self.old.setUp();self.addCleanup(self.old.doCleanups)
        self.parent=self.old.old.parent
        self.root=self.parent/fit.NAMESPACE;(self.root/'reports').mkdir(parents=True)
        self.report=self.root/'reports'/('d'*32);self.report.mkdir()
        self.release,self.data=fit.capsule()
        self.context=fit.old_context(self.parent,current_report=self.report)
        self.plan=fit.make_plan(self.context,self.release)
        fit.setup.write_new(self.report/'plan_private.json',self.plan)

    def test_old_v4_9_claim_cannot_be_renewed_via_a_version_change(self):
        self.assertEqual(fit.NAMESPACE,fit.prior_fit.NAMESPACE)
        fit.setup.write_new(self.root/'execution_claim.json',{'schema':'arabicprm-new-followup-fit-claim-v4.9','report_id':'a'*32})
        before=fit.setup.environment_files(self.root)
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}),patch.object(fit.frozen,'real_guard'), \
             patch.object(fit,'consent',side_effect=AssertionError('renewed consent')):
            self.assertEqual(fit.main(['--offer-new-fit']),1)
        self.assertEqual(before,fit.setup.environment_files(self.root))

    def test_old_preparation_failure_reports_are_snapshotted_and_changes_are_detected(self):
        old=self.root/'reports'/('f'*32);old.mkdir()
        fit.setup.write_new(old/'preparation_failure_private.json',{'error_private':'gaudi_projection_source_mismatch','type':'ValueError'})
        fit.setup.write_new(old/'share_status.json',{'status':'preparation_stopped_zero_new_model_operations','reservations_consumed':0})
        context=fit.old_context(self.parent,current_report=self.report);fit.verify_original(context)
        before=fit.setup.environment_files(old)
        self.assertIn(str(old),[r['path_private'] for r in context['v4_9_preparation_history_private']])
        fit.setup.write_new(self.report/'new-preparation-evidence.json',{'fixture_only':True})
        fit.verify_original(context);self.assertEqual(before,fit.setup.environment_files(old))
        (old/'share_status.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'preparation_history_changed'):fit.verify_original(context)

    def test_default_preparation_reports_manifest_equality_but_creates_no_claim_or_approval(self):
        inspection={'source_sha256':projection.SOURCE_SHA256,'matches_approved_wheel':True,'matches_installation_manifest':True}
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}),patch.object(fit.frozen,'real_guard'), \
             patch.object(fit.frozen,'verify_environment'),patch.object(fit.frozen,'verify_models'), \
             patch.object(projection,'inspect_installed',return_value=inspection),patch.object(fit.frozen,'hardware_preflight',return_value={'model_operations':0}), \
             patch.object(fit,'consent',side_effect=AssertionError('Automatic approval/model operation')):
            self.assertEqual(fit.main([]),0)
        reports=[x for x in (self.root/'reports').iterdir() if x!=self.report];self.assertEqual(len(reports),1)
        report=reports[0];share=fit.load(report/'share_status.json')
        self.assertEqual(share['status'],'preparation_complete_zero_new_model_operations')
        self.assertTrue(share['installed_source_matches_installation_manifest']);self.assertTrue(share['installed_source_matches_approved_wheel'])
        self.assertFalse(fit.load(report/'request_PENDING.json')['approved'])
        self.assertFalse((self.root/'execution_claim.json').exists());self.assertFalse((report/'approval_private.json').exists())
        self.assertEqual(share['reservations_consumed'],0);self.assertEqual(share['operations_dispatched'],0)

    def test_preparation_mismatch_reports_exact_safe_code_and_zero_operations(self):
        with patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}),patch.object(fit.frozen,'real_guard'), \
             patch.object(fit.frozen,'verify_environment'),patch.object(fit.frozen,'verify_models'), \
             patch.object(projection,'inspect_installed',side_effect=ValueError('gaudi_projection_source_mismatch')):
            self.assertEqual(fit.main([]),1)
        report=next(x for x in (self.root/'reports').iterdir() if x!=self.report)
        share=fit.load(report/'share_status.json')
        self.assertEqual(share['error_code'],'gaudi_projection_source_mismatch')
        self.assertEqual(share['reservations_consumed'],0);self.assertEqual(share['operations_dispatched'],0)
        self.assertIsNone(share['plan_sha256']);self.assertFalse((self.root/'execution_claim.json').exists())
        self.assertEqual(fit.safe_error(ValueError('C:/private-name/log')),'private_details_require_review')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--guarded-fixture':guarded_fixture(sys.argv[2])
    else:unittest.main()
