"""Actual controller/worker contract with fake engines; no real model operations."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch,Mock

import base_load_diagnostic_v4_11 as diagnostic
import checkpoint_fit_v4_9_2 as fit

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_base_load_diagnostic_windows_v4_11 as package


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.parent=Path(self.tmp.name)/'ArabicPRM';self.root=self.parent/diagnostic.NAMESPACE
        self.report=self.root/'reports'/('a'*32);self.report.mkdir(parents=True)
        release,data=diagnostic.capsule();self.plan=diagnostic.proposal(release)
        diagnostic.stage(self.report,data,release);diagnostic.record(self.report/'plan_private.json',self.plan)
        self.old={'runtime_private':{'python_private':sys.executable},'legacy_model_plan_private':{'SYNTHETIC':True},'models_private':{'SYNTHETIC':True}}
        self.ctx=patch.object(diagnostic,'context',return_value=(self.old,{'reservations_consumed':2},[]))
        self.ctx.start();self.addCleanup(self.ctx.stop)
        self.hw=patch.object(fit.frozen,'hardware_preflight',return_value={'SYNTHETIC':True})
        self.hw.start();self.addCleanup(self.hw.stop)
        self.env=patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)})
        self.env.start();self.addCleanup(self.env.stop)
        self.answer='AUTHORIZE BASE LOAD '+diagnostic.digest(self.plan)[:12]

    def execute(self,child,answer=None,plan=None):
        return diagnostic.execute(self.root,self.report,fit,plan or self.plan,
            confirm=lambda _:self.answer if answer is None else answer,identity='SYNTHETIC TEST IDENTITY',
            when='2000-01-01T00:00:00+00:00',guard=lambda:None,child=child)

    def start(self,report,old,plan):
        token='SYNTHETIC SESSION TOKEN'
        diagnostic.record(report/'worker_authorization_private.json',{'plan_sha256':diagnostic.digest(plan),
            'token_sha256':hashlib.sha256(token.encode()).hexdigest()})
        diagnostic.worker_startup(report,token,fit,plan)
        return token

    def ok(self,report,old,plan):
        self.start(report,old,plan)
        return {'plan_sha256':diagnostic.digest(plan),'operation':diagnostic.OPERATION,'status':'ok','details_private':{'SYNTHETIC':True}}

    def test_actual_controller_claim_passes_actual_worker_startup_once(self):
        self.assertEqual(self.execute(self.ok),0)
        rows=diagnostic.OneLoadLedger(self.report/'ledger',self.plan).read()
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['operation'],diagnostic.OPERATION)
        with self.assertRaisesRegex(ValueError,'allowance_spent'):
            diagnostic.OneLoadLedger(self.report/'ledger',self.plan).reserve()
        share=fit.load(self.report/'execution_share_status.json')
        self.assertTrue(share['condition_load_completed']);self.assertFalse(share['model_fit_demonstrated'])
        self.assertEqual(share['forwards'],0);self.assertEqual(share['scoring_cells'],0)
        before=fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError,'preserved_no_retry'):self.execute(lambda *_:self.fail('retry'))
        self.assertEqual(before,fit.setup.environment_files(self.root))

    def test_cancellation_writes_no_claim_or_reservation(self):
        self.assertEqual(self.execute(lambda *_:self.fail('cancelled operation'),answer='CANCEL'),0)
        self.assertFalse((self.root/'execution_claim.json').exists());self.assertFalse((self.report/'ledger').exists())
        self.assertEqual(fit.load(self.report/'cancellation.json')['status'],'cancelled_zero_new_operations')

    def failure(self,error):
        def fail(*_):raise error
        self.assertEqual(self.execute(fail),1)
        self.assertEqual(len(diagnostic.OneLoadLedger(self.report/'ledger',self.plan).read()),1)
        self.assertTrue((self.root/'execution_claim.json').exists())
        self.assertEqual(fit.load(self.report/'ledger/outcome.json')['result']['status'],'failed')

    def test_failed_transport_consumes_one_and_preserves_claim(self):
        self.failure(OSError('SYNTHETIC process failure'))

    def test_interruption_consumes_one_and_preserves_claim(self):
        self.failure(KeyboardInterrupt())

    def test_actual_parent_timeout_terminates_once_without_retry_or_refund(self):
        process=Mock();process.poll.return_value=None
        process.wait.side_effect=[subprocess.TimeoutExpired('SYNTHETIC',600),0]
        with patch.object(subprocess,'Popen',return_value=process) as launch:
            self.assertEqual(self.execute(diagnostic.run_child),1)
        self.assertEqual(launch.call_count,1);process.terminate.assert_called_once()
        process.wait.assert_any_call(timeout=600)
        self.assertEqual(len(diagnostic.OneLoadLedger(self.report/'ledger',self.plan).read()),1)

    def test_changed_plan_schema_or_boolean_budget_stops_before_consent(self):
        for edit in ({'schema':'arbitrary'},{'limits':dict(self.plan['limits'],new_reservations=2)},
                     {'limits':dict(self.plan['limits'],new_reservations=True)}):
            bad=copy.deepcopy(self.plan);bad.update(edit)
            with self.assertRaisesRegex(ValueError,'scope_changed'):self.execute(self.ok,plan=bad)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_wrong_approval_identity_scope_and_future_time_rejected(self):
        good=diagnostic.approval(self.plan,'SYNTHETIC','2000-01-01T00:00:00+00:00')
        for edit in ({'schema':'arbitrary'},{'approved_by_private':''},{'limits':dict(diagnostic.LIMITS,new_reservations=True)},
                     {'approved_at_utc':'2999-01-01T00:00:00+00:00'}):
            with self.assertRaises(ValueError):diagnostic.validate_approval(good|edit,self.plan)

    def test_worker_changed_claim_schema_field_or_nonce_rejected(self):
        def child(report,old,plan):
            token=self.start(report,old,plan);p=self.root/'execution_claim.json';raw=p.read_bytes();value=fit.load(p)
            for edit in ({'schema':'arabicprm-new-followup-fit-claim-v4.9.2'},{'operation':'adapter_load'},
                         {'plan_sha256':'0'*64},{'unexpected':True}):
                p.write_text(json.dumps(value|edit))
                with self.assertRaisesRegex(ValueError,'claim_mismatch'):diagnostic.worker_startup(report,token,fit,plan)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'session_changed'):diagnostic.worker_startup(report,'wrong',fit,plan)
            return {'plan_sha256':diagnostic.digest(plan),'operation':diagnostic.OPERATION,'status':'ok','details_private':{}}
        self.assertEqual(self.execute(child),0)

    def test_corrupt_mirror_or_unmirrored_charge_fails_closed(self):
        ledger=diagnostic.OneLoadLedger(self.report/'ledger',self.plan,create=True);ledger.reserve()
        a=ledger.path/'00-charge.json';b=ledger.path/'mirror/00-charge.json';good=a.read_bytes()
        b.write_text('{}')
        with self.assertRaisesRegex(ValueError,'charge_changed'):ledger.read()
        b.write_bytes(good);a.write_text(json.dumps(fit.load(a)|{'maximum_reservations':True}));b.write_bytes(a.read_bytes())
        with self.assertRaisesRegex(ValueError,'charge_changed'):ledger.read()

    def test_unsupported_worker_result_is_not_completed(self):
        self.assertEqual(self.execute(lambda *_:{'status':'ok','plan_sha256':diagnostic.digest(self.plan),'operation':'forward_1024'}),1)
        self.assertFalse(fit.load(self.report/'execution_share_status.json')['condition_load_completed'])

    def test_actual_worker_calls_only_one_base_load_and_captures_context(self):
        calls=[]
        class FakeEngine:
            device={'SYNTHETIC':True}
            def imports_and_device(self):calls.append('startup')
            def load_condition(self,adapted):
                calls.append(('base',adapted))
                try:raise PermissionError('SYNTHETIC root failure')
                except PermissionError:raise OSError('SYNTHETIC outer failure')
            def close(self):calls.append('close')
        def child(report,old,plan):
            token=self.start(report,old,plan)
            with patch.dict(os.environ,{'ARABICPRM_ONE_BASE_TOKEN':token}), \
                 patch.object(fit.frozen,'real_guard'),patch.object(fit.backend,'install_runtime_guard'), \
                 patch.object(fit.backend,'Engine',return_value=FakeEngine()):
                self.assertEqual(diagnostic.worker(report,fit,plan),1)
            return fit.load(report/'worker_result_private.json')
        self.assertEqual(self.execute(child),1)
        self.assertEqual(calls,['startup',('base',False),'close'])
        graph=fit.load(self.report/'load_exception_private.json')
        self.assertEqual([n['type_private'] for n in graph['nodes']],['OSError','PermissionError'])
        self.assertTrue(fit.load(self.report/'execution_share_status.json')['private_exception_chain_retained'])


class PackageTests(unittest.TestCase):
    def test_source_capsule_plan_and_cmd_reproduce_with_unchanged_ancestor(self):
        release,data=diagnostic.capsule()
        self.assertEqual(package.contents(),(release,data))
        self.assertEqual(diagnostic.proposal(release),json.loads((package.DIRECTORY/'proposal.json').read_bytes()))
        self.assertEqual(package.render(),(package.DIRECTORY/package.NAME).read_bytes())
        self.assertEqual(hashlib.sha256(data['approved_runtime_v4_9_2.pyz']).hexdigest(),diagnostic.evidence.CAPSULE)

    def test_isolated_zip_and_staged_script_selfcheck_and_CI_guard_need_no_torch(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/'new.pyz';p.write_bytes(package.payload())
            release,data=diagnostic.capsule();report=root/'report';report.mkdir();diagnostic.stage(report,data,release)
            env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true','LOCALAPPDATA':str(root)}
            for entry in (p,report/'code/base_load_diagnostic_v4_11.py'):
                out=subprocess.run([sys.executable,'-I','-S','-B',str(entry),'--self-check'],env=env,capture_output=True,text=True)
                self.assertEqual(out.returncode,0,out.stderr);self.assertIn('SOURCE VERIFIED',out.stdout)
                blocked=subprocess.run([sys.executable,'-I','-S','-B',str(entry)],env=env,capture_output=True,text=True)
                self.assertNotEqual(blocked.returncode,0);self.assertIn('BLOCKED IN CI',blocked.stderr)
            self.assertFalse((root/'ArabicPRM').exists())

    def test_private_bind_caller_names_expose_no_paths_or_unknown_modules(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'denied_actions_private').mkdir()
            diagnostic.record(root/'denied_actions_private/0000.json',{'event':'socket.bind','arguments_private':'SECRET',
                'frames_private':[{'module_private':'asyncio.base_events','function_private':'_make_self_pipe','line':42,'file_private':'SECRET'},
                    {'module_private':'SECRET_CUSTOM','function_private':'SECRET','line':1}]})
            result=diagnostic.callers(root)
            self.assertEqual(result[0]['recorded_frames'][0],{'module':'asyncio.base_events','function':'_make_self_pipe','line':42})
            self.assertNotIn('SECRET',json.dumps(result))


if __name__=='__main__':unittest.main()
