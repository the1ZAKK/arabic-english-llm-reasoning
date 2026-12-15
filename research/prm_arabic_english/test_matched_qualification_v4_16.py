"""Real seven-slot claim/ledger controller with entirely synthetic outcomes."""
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import checkpoint_fit_v4_9_2 as fit
import memory_mmap_v4_12 as memory
import fit_failure_evidence_v4_10 as evidence
import matched_qualification_v4_16 as q
import matched_qualification_worker_v4_16 as worker
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import build_matched_qualification_windows_v4_16 as package


def trace():
    roles=('query_post_rope','key_post_rope','value','fp32_unscaled_scores',
           'fp32_scaled_scores_before_mask','probabilities_after_original_cast','attention_context')
    return {'schema':'arabicprm-attention-arithmetic-private-v4.15',
        'spec':'qwen2-eager-fp32-scores-mask-sentinels-v4.15',
        'approved_installed_source_sha256':'08742a7c82a8713bc22f632f01c97b7eca3ef0e947180e7d6c9beec4897c4ff8',
        'checkpoints_modified':False,'clipping_or_nan_replacement':False,
        'events':[{'layer_index':i,'tensor_role':r,'all_finite':True,
                   'dtype':'torch.float32' if r.startswith('fp32_') else 'torch.float16'} for i in range(28) for r in roles]}


class ContractTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.parent=Path(t.name)/'ArabicPRM';self.root=self.parent/q.NAMESPACE
        self.report=self.root/'reports'/('a'*32);self.report.mkdir(parents=True)
        self.plan=q.proposal(q.capsule()[0]);self.Ledger=q.ledger_class(fit)
        q.record(self.report/'plan_private.json',self.plan)
        q.record(self.report/'request_PENDING.json',{'approved':False,'plan_sha256':q.digest(self.plan),'authorized_operations':0})
        q.record(self.report/'closed_history_snapshot_private.json',{'SYNTHETIC':True})
        q.record(self.report/'head_bytes_private.json',{k:{'source_all_finite':True,'fp16_conversion_all_finite':True} for k in ('B001','H002')})
        for p in (patch.dict(os.environ,{'LOCALAPPDATA':str(self.parent.parent)}),
                  patch.object(fit.frozen,'actual_identity',return_value='SYNTHETIC'),patch.object(fit.frozen,'hardware_preflight')):
            p.start();self.addCleanup(p.stop)
        self.context=lambda *a,**k:({'SYNTHETIC_MODEL':True},{'SYNTHETIC_TOKENIZER':True})
        self.previous=(None,SimpleNamespace(memory=memory),SimpleNamespace(evidence=evidence))

    def execute(self,child,answer=None,plan=None):
        return q.execute(self.root,self.report,None,self.previous,fit,plan or self.plan,
            guard=lambda:None,context=self.context,host=lambda:{'available_physical_bytes':6*1024**3,'commit_headroom_bytes':8*1024**3},
            confirm=lambda _:answer if answer is not None else 'AUTHORIZE MATCHED FIT '+q.digest(self.plan)[:12],child=child)

    def worker_start(self,report,plan):
        token='SYNTHETIC'
        q.record(report/'worker_authorization_private.json',{'plan_sha256':q.digest(plan),'token_sha256':hashlib.sha256(token.encode()).hexdigest()})
        with patch.object(q,'verify_prepared',side_effect=self.context):
            q.worker_startup(report,token,None,self.previous,fit,plan)

    def child(self,report,_,plan,runtime):
        self.worker_start(report,plan);ledger=self.Ledger(report/'ledger',plan)
        hashes={'32':'a'*64,'1024':'b'*64}
        for op in q.OPS:
            grant=ledger.reserve(op,{});ledger.dispatch(op,grant)
            if op=='tokenizer_load':details={'input_ids_sha256':hashes}
            elif op in ('base_load','adapter_load'):
                condition=op.split('_')[0];directory=report/'conditions'/condition;directory.mkdir(parents=True)
                for name,key in (('head_restoration_private.json','exact_expected_conversion'),('head_after_final_cast_private.json','exact_expected_fp16_conversion')):
                    q.record(directory/name,{key:{'summary.weight':True,'summary.bias':True}})
                details={'condition':condition+'_nf4','head_restored_strictly':True}
            else:
                condition=op.split('_')[0];length=int(op.rsplit('_',1)[1]);directory=report/'conditions'/condition/('forward_'+str(length));directory.mkdir()
                q.record(directory/'forward_stages_private.json',{'validation':{'frozen_validation_passes':True}})
                q.record(directory/'attention_arithmetic_private.json',trace())
                details={'length':length,'batch_size':1,'condition':condition,'input_ids_sha256':hashes[str(length)],
                    'rewards_finite_and_in_unit_interval':True,'attention_policy':'qwen2-eager-fp32-scores-mask-sentinels-v4.15'}
            ledger.finish(op,{'status':'ok','details_private':details})

    def test_actual_controller_claim_worker_startup_seven_operations_and_success_receipt(self):
        self.assertEqual(self.execute(self.child),0)
        share=q.load(self.report/'execution_share_status.json')
        self.assertEqual(share['reservations_consumed'],7);self.assertEqual(share['operations_dispatched'],7)
        self.assertTrue(share['full_fit_demonstrated']);self.assertFalse(share['historical_A002_H002_pairing_verified'])
        self.assertTrue(all(r['validation_passed'] for r in share['forward_checks']))
        self.assertEqual(q.load(self.root/'completion_anchor.json')['report_id'],self.report.name)
        with self.assertRaisesRegex(ValueError,'budget_exhausted'):self.Ledger(self.report/'ledger',self.plan).reserve('adapter_forward_1024',{})
        before=fit.setup.environment_files(self.root)
        with self.assertRaisesRegex(ValueError,'no_retry'):self.execute(self.child)
        self.assertEqual(before,fit.setup.environment_files(self.root))

    def test_cancel_and_both_heads_checked_before_any_claim(self):
        self.assertEqual(self.execute(lambda *_:self.fail('cancelled'),answer='NO'),0)
        self.assertFalse((self.root/'execution_claim.json').exists())
        p=self.report/'head_bytes_private.json';v=q.load(p);v['H002']['fp16_conversion_all_finite']=False;p.write_text(json.dumps(v))
        with self.assertRaisesRegex(ValueError,'head_numerical'):self.execute(self.child)

    def test_eighth_reservation_deadline_and_changed_policy_refused(self):
        for change in ({'limits':self.plan['limits']|{'maximum_reservations':8}}, {'limits':self.plan['limits']|{'max_seconds':1801}},
                       {'attention_policy':self.plan['attention_policy']|{'spec':'other'}}):
            with self.assertRaisesRegex(ValueError,'scope_changed'):self.execute(self.child,plan=self.plan|change)
        self.assertFalse((self.root/'execution_claim.json').exists())

    def test_interrupt_reserved_before_dispatch_is_spent_and_closed(self):
        def child(report,_,plan,runtime):
            self.worker_start(report,plan);self.Ledger(report/'ledger',plan).reserve('tokenizer_load',{});raise KeyboardInterrupt()
        self.assertEqual(self.execute(child),1)
        share=q.load(self.report/'execution_share_status.json');self.assertEqual(share['reservations_consumed'],1);self.assertEqual(share['operations_dispatched'],0)
        with self.assertRaisesRegex(ValueError,'no_retry'):self.execute(self.child)

    def test_changed_paired_tokens_or_head_conversion_cannot_be_success(self):
        def child(report,model,plan,runtime):
            self.child(report,model,plan,runtime)
            p=report/'conditions/adapter/head_after_final_cast_private.json';v=q.load(p);v['exact_expected_fp16_conversion']['summary.weight']=False;p.write_text(json.dumps(v))
        self.assertEqual(self.execute(child),1)
        self.assertEqual(q.load(self.report/'execution_share_status.json')['reservations_consumed'],7)
        self.assertFalse((self.root/'completion_anchor.json').exists())

    def test_worker_wrong_schema_or_token_and_ledger_corruption_stop(self):
        def child(report,_,plan,runtime):
            self.worker_start(report,plan);p=self.root/'execution_claim.json';raw=p.read_bytes();v=q.load(p)
            p.write_text(json.dumps(v|{'schema':'arabicprm-attention-repair-claim-v4.15'}))
            with self.assertRaisesRegex(ValueError,'claim_mismatch'):q.worker_startup(report,'SYNTHETIC',None,self.previous,fit,plan)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'worker_token'):q.worker_startup(report,'WRONG',None,self.previous,fit,plan)
            raise KeyboardInterrupt()
        self.assertEqual(self.execute(child),1)

    def test_actual_worker_main_validates_actual_controller_claim_before_import_guard(self):
        def child(report,_,plan,runtime):
            self.worker_start(report,plan)
            with patch.object(sys,'platform','win32'),patch.object(sys,'argv',['worker',str(report)]), \
                 patch.dict(os.environ,{'CI':'','GITHUB_ACTIONS':'','ARABICPRM_MATCHED_QUALIFICATION_TOKEN':'SYNTHETIC'}), \
                 patch.object(q,'dependencies',return_value=(None,self.previous,fit)), \
                 patch.object(q,'verify_prepared',side_effect=self.context),patch.object(fit.frozen,'real_guard'), \
                 patch.object(fit.backend,'install_runtime_guard',side_effect=RuntimeError('SYNTHETIC_BEFORE_LIBRARIES')):
                with self.assertRaisesRegex(RuntimeError,'SYNTHETIC_BEFORE_LIBRARIES'):worker.main()
            self.assertEqual(q.load(report/'worker_started.json')['plan_sha256'],q.digest(plan))
            raise KeyboardInterrupt()
        self.assertEqual(self.execute(child),1)
        self.assertEqual(q.load(self.report/'execution_share_status.json')['reservations_consumed'],0)

    def test_tampered_dispatch_ledger_cannot_pass(self):
        def child(report,_,plan,runtime):
            self.worker_start(report,plan);ledger=self.Ledger(report/'ledger',plan)
            grant=ledger.reserve('tokenizer_load',{});ledger.dispatch('tokenizer_load',grant)
            p=report/'ledger/00-dispatch.json';p.write_text('{}')
            with self.assertRaises((ValueError,KeyError)):ledger.read()
            raise KeyboardInterrupt()
        with self.assertRaises((ValueError,KeyError)):self.execute(child)
        self.assertFalse((self.root/'completion_anchor.json').exists())

    def test_contingent_evaluation_reads_complete_receipt_without_authorizing_or_mutating(self):
        import armath_handoff_v4_16 as handoff
        model={'SYNTHETIC_MODEL':True}
        def child(report,_,plan,runtime):
            self.child(report,model,plan,runtime)
            q.record(report/'selected_model_plan_private.json',model);q.record(report/'device_private.json',{'SYNTHETIC_ONLY':True})
        self.assertEqual(self.execute(child),0);before=fit.setup.environment_files(self.root)
        with patch.object(q,'dependencies',return_value=(None,self.previous,fit)),patch.object(q,'verify_prepared',side_effect=self.context):
            binding=handoff.verified_qualification(self.report)
            self.assertFalse(binding['evaluation_authorized']);self.assertEqual(before,fit.setup.environment_files(self.root))
            (self.report/'device_private.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'receipt_files_changed'):handoff.verified_qualification(self.report)


class RetainedSuccessTests(unittest.TestCase):
    def test_actual_success_share_closed_three_slot_claim_receipt_and_anchor_are_immutable(self):
        import attention_repair_v4_15 as old
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp)/'ArabicPRM';root=parent/old.NAMESPACE;report=root/'reports'/('b'*32)
            report.mkdir(parents=True);plan=old.proposal(old.capsule()[0]);snapshot={'SYNTHETIC_ONLY':True}
            approved=old.approval(plan,'SYNTHETIC','2000-01-01T00:00:00+00:00',q.digest(snapshot))
            for name,value in (('plan_private.json',plan),('approval_private.json',approved),('closed_history_snapshot_private.json',snapshot)):
                q.record(report/name,value)
            q.record(root/'execution_claim.json',old.claim_record(plan,approved,report.name))
            ledger=old.ledger_class(fit)(report/'ledger',plan,create=True)
            for op in old.OPS:
                grant=ledger.reserve(op,{});ledger.dispatch(op,grant);ledger.finish(op,{'status':'ok','details_private':{'SYNTHETIC_ONLY':True}})
            q.record(report/'attention_arithmetic_private.json',trace())
            q.record(report/'completion_receipt_private.json',{'schema':'arabicprm-base32-probe-completion-v4.15',
                'files':fit.setup.environment_files(report),'plan_sha256':q.SUCCESS_PLAN,'claim_sha256':fit.setup.sha(root/'execution_claim.json')})
            q.record(root/'completion_anchor.json',{'report_id':report.name,'receipt_sha256':fit.setup.sha(report/'completion_receipt_private.json')})
            actual=q.load(ROOT/'research/matched_qualification_v4_16/retained_success_evidence.json')
            self.assertEqual(q.digest(actual),q.SUCCESS_SHARE);q.record(report/'execution_share_status.json',actual)
            ancestor=SimpleNamespace(NAMESPACE=old.NAMESPACE,OPS=old.OPS,claim_record=old.claim_record,ledger_class=old.ledger_class,
                retained=lambda *a,**k:({'SYNTHETIC_MODEL':True},snapshot,{'SYNTHETIC_TOKENIZER':True}))
            before=fit.setup.environment_files(root)
            _,seen,_=q.retained(parent,ancestor,(None,None,None),fit)
            self.assertEqual(seen['successful_v4_15_files'],before);self.assertEqual(fit.setup.environment_files(root),before)
            (report/'attention_arithmetic_private.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'receipt_files_changed'):q.retained(parent,ancestor,(None,None,None),fit)


class TraceTests(unittest.TestCase):
    def test_missing_layer_bad_dtype_nan_and_causal_leak_refused(self):
        import copy
        q.verify_attention_trace(trace())
        for field,value in (('dtype','torch.bfloat16'),('all_finite',False)):
            v=trace();v['events'][0][field]=value
            with self.assertRaises(ValueError):q.verify_attention_trace(v)
        v=trace();v['events'].pop()
        with self.assertRaises(ValueError):q.verify_attention_trace(v)
        v=trace();v['events'][5]['nonzero_probabilities_at_blocked_positions']=1
        with self.assertRaisesRegex(ValueError,'causal_mask'):q.verify_attention_trace(v)


class PackageTests(unittest.TestCase):
    def test_source_plan_launcher_and_exact_v4_15_attention_reproduce(self):
        release,data=q.capsule();self.assertEqual((release,data),package.contents())
        self.assertEqual(package.render(),(package.DIRECTORY/package.NAME).read_bytes())
        self.assertEqual(q.proposal(release),q.load(package.DIRECTORY/'proposal.json'))
        self.assertEqual(hashlib.sha256(data['attention_scores_v4_15.py']).hexdigest(),'86f8ce5c3175a46b956538d9695197dd8c469f29c332b211b7f1e212d3c1512a')
        self.assertEqual(q.OPS,fit.OPS)

    def test_real_nested_staging_dependencies_and_cli_import_no_models(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp);zipped=path/'qualification.pyz';zipped.write_bytes(package.payload())
            env=os.environ|{'CI':'true','GITHUB_ACTIONS':'true','LOCALAPPDATA':str(path/'empty')}
            for args,code in ((['--self-check'],0),([],1)):
                r=subprocess.run([sys.executable,'-I','-S','-B',str(zipped),*args],capture_output=True,text=True,env=env)
                self.assertEqual(r.returncode,code,r.stderr)
            source=path/'bundle';source.mkdir();release,data=package.contents()
            for name,raw in data.items():(source/name).write_bytes(raw)
            (source/'release.json').write_text(json.dumps(release))
            script="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import matched_qualification_v4_16 as q;r=Path(sys.argv[2]);r.mkdir();q.stage(r,*q.capsule());o,p,f=q.dependencies(r);assert len(p)==3 and len(q.OPS)==7;assert 'torch' not in sys.modules;print('MATCHED NESTED SOURCES VERIFIED')"
            r=subprocess.run([sys.executable,'-I','-S','-B','-c',script,str(source),str(path/'staged')],capture_output=True,text=True,env=env)
            self.assertEqual(r.returncode,0,r.stderr);self.assertIn('NESTED SOURCES VERIFIED',r.stdout)


if __name__=='__main__':unittest.main()
