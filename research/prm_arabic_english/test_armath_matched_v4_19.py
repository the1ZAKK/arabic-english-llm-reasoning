"""Offline synthetic fixtures only: no local models, live HTTP, people or budgets."""
import ast
from copy import deepcopy
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import armath_evaluation_v4_19 as e
import armath_matched_binding_v4_19 as binding
import armath_matched_worker_v4_19 as worker
import armath_matched_backend_v4_19 as backend
import armath_backend_v4_2 as old_backend
from test_armath_executor_v4_2 import (SyntheticBackend, CharacterTokenizer,
    actual_pure_preparer, synthetic_approval as old_approval)
import test_armath_executor_v4_2 as fixtures
from test_armath_development_v4_1 import synthetic_conditions

f = e.frozen


def fixture_approval(run):
    value = old_approval(run)
    value.update(kind=e.KIND, approval_statement=e.APPROVE)
    value.pop('sha256')
    return f.immutable.stamped(value)


def qualified_fixture():
    artifacts = [dict(id=k, path_private='/SYNTHETIC/'+k, sha256=e.digest(k),
                      checkpoint_file_private='/SYNTHETIC/'+k+'/'+name,
                      checkpoint_file_sha256=e.digest(name))
                 for k, name in [('B001','pytorch_model.bin'),('A002','adapter_model.safetensors'),('H002','head.pt')]]
    model = {'runtime_private':{'python_private':sys.executable,'installed_manifest_sha256':e.digest('SYNTHETIC runtime')},
        'models_private':{'selected':{'base':'B001','adapter':'A002','head':'H002'},
            'artifacts_private':artifacts,'historical_training_pairing_verified':False,'development_only':True,
            'tokenizer_sha256':e.digest('SYNTHETIC tokenizer')}}
    q = {'model_plan':model,'binding':{'qualified_plan_sha256':binding.PLAN_SHA,
        'attention_component_sha256':binding.ATTENTION_SHA},
        'heads':{k:{'head_parameters':{'summary.weight':e.digest(k+' actual source bytes')}} for k in ('B001','H002')},
        'device':{'name':'SYNTHETIC sm75','compute_capability':[7,5],'total_gpu_bytes':6*1024**3,
                  'torch':'SYNTHETIC','cuda_build':'SYNTHETIC'}}
    inventory = {'kind':'armath_readonly_inventory_v4_2','python_executable':sys.executable,'python':sys.version,
        'packages':{'SYNTHETIC':'fixture'},'ollama':{'exact_digest_match':True,'observed_digest':f.policy.MODEL_DIGEST,
            'version':'SYNTHETIC','show':{'model_info':{'qwen3.context_length':40960},'thinking':{'values':[False]}}},
        'ollama_storage':{'integrity_verified':True,'manifest_sha256':e.digest('SYNTHETIC manifest'),'blobs':[]},
        'prerequisites':{'required_files_present':False},
        'artifacts':{role:{'path':item['path_private'],'sha256':item['sha256']}
            for role,item in zip(('base','adapter','reward_head'),artifacts)}}
    inventory['artifacts']['tokenizer']={'sha256':model['models_private']['tokenizer_sha256']}
    return q, inventory


class BindingTests(unittest.TestCase):
    def test_exact_qualified_bin_pt_selection_bypasses_only_obsolete_format_prerequisite(self):
        q, inventory = qualified_fixture()
        value = binding.runtime_binding(q, inventory, e.digest('SYNTHETIC extraction'))
        self.assertEqual(value['checkpoint_formats'],{'base':'pytorch_model.bin','head':'.pt'})
        self.assertFalse(value['historical_training_pairing_verified'])
        self.assertFalse(binding.comparison_reasons(value['conditions']['base_nf4'],value['conditions']['adapter_nf4'],'adaptation'))
        self.assertEqual(value['conditions']['base_nf4']['reward_head_sha256'],e.digest(q['heads']['B001']['head_parameters']))

    def test_identity_mismatches_and_unqualified_formats_rejected(self):
        for change in ('base','adapter','reward_head','tokenizer','interpreter','generator','attention','format','lineage'):
            with self.subTest(change=change):
                q, inventory = qualified_fixture()
                if change in ('base','adapter','reward_head','tokenizer'): inventory['artifacts'][change]['sha256']=e.digest('WRONG')
                elif change=='interpreter':inventory['python_executable']='/SYNTHETIC/other/python.exe'
                elif change=='generator':inventory['ollama']['observed_digest']=e.digest('WRONG')
                elif change=='attention':q['binding']['attention_component_sha256']=e.digest('WRONG')
                elif change=='format':q['model_plan']['models_private']['artifacts_private'][0]['checkpoint_file_private']='/SYNTHETIC/model.safetensors'
                elif change=='lineage':q['model_plan']['models_private']['historical_training_pairing_verified']=True
                with self.assertRaises(ValueError):binding.runtime_binding(q,inventory,e.digest('SYNTHETIC extraction'))

    def test_share_status_alone_is_not_qualification_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory,'execution_share_status.json').write_text('{"full_fit_demonstrated":true}')
            with self.assertRaises((ValueError,FileNotFoundError,KeyError)):binding.context(directory)

    def test_frozen_scope_and_capsules_are_unchanged(self):
        self.assertEqual(e.digest(binding.qualification.capsule()[0]),binding.RELEASE_SHA)
        self.assertEqual(e.digest(binding.qualification.proposal(binding.qualification.capsule()[0])),binding.PLAN_SHA)
        d=e.document()
        self.assertTrue(d['checkpoint_binding_software_completed']);self.assertFalse(d['qualification_observed'])
        self.assertFalse(d['evaluation_authorized']);self.assertEqual(d['operation_roster_sha256'],e.digest(f.operations()))
        self.assertEqual(sum(o['phase']=='generation' for o in f.operations()),96)
        self.assertEqual(sum(o['phase']=='scoring' for o in f.operations()),240)
        self.assertEqual(e.RUNTIME_POLICY['attention_component_sha256'],binding.ATTENTION_SHA)
        self.assertEqual(d['protected_annotation_inputs'],[])

    def test_zero_csv_never_implies_measured_zero_accuracy(self):
        rows=list(csv.DictReader(io.StringIO(e.results_csv(e.handoff.replay()))))
        self.assertEqual(len(rows),24)
        self.assertEqual({int(r['K']) for r in rows},{1,2,4,8})
        self.assertTrue(all(r['technical_accuracy']==r['successes_or_expectation']=='' for r in rows))

    def test_cli_and_worker_refuse_model_actions_in_ci_before_state_or_model_import(self):
        root=Path(e.__file__).parent
        code="""import os,sys
sys.path.insert(0,sys.argv[1]);os.environ['CI']='true'
import armath_matched_worker_v4_19 as w
try:w.main([])
except ValueError:pass
else:raise AssertionError('worker guard absent')
assert not any(x in sys.modules for x in ('torch','transformers','peft','bitsandbytes'))
"""
        result=subprocess.run([sys.executable,'-I','-S','-B','-c',code,str(root)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_qualification_powershell_uses_existing_report_and_exact_hash_bound_python(self):
        path=e.DIRECTORY/'execute_prepared_matched_qualification_v4_16.ps1';source=path.read_text()
        for literal in (binding.PLAN_SHA,binding.RELEASE_SHA,binding.ATTENTION_SHA,
                        'Scripts/python.exe','bootstrap_files_sha256','--execute-prepared',
                        'AUTHORIZE MATCHED FIT 449007ae54fa','Maximum7 reservations /1800 seconds',
                        'CURRENT memory','execution_claim.json'):
            self.assertIn(literal,source)
        for prohibited in ('Get-Command','--prepare','--approve','AUTHORIZE QUALIFIED','pip install','Invoke-WebRequest'):
            self.assertNotIn(prohibited,source)
        embedded=source.split("$AP_Verify = @'\n",1)[1].split("\n'@",1)[0]
        compile(embedded,'qualification readonly preflight','exec')
        shell=shutil.which('pwsh') or shutil.which('powershell')
        if shell:
            # Parse only: never execute the qualification script in CI.
            parse="$tokens=$null;$errors=$null;[System.Management.Automation.Language.Parser]::ParseFile($env:ARABICPRM_PARSE_PATH,[ref]$tokens,[ref]$errors)>$null;if($errors.Count){$errors|Out-String|Write-Error;exit 1}"
            result=subprocess.run([shell,'-NoProfile','-NonInteractive','-Command',parse],
                env=dict(os.environ,ARABICPRM_PARSE_PATH=str(path)),capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_runtime_scores_once_per_cell_with_same_attention_and_eight_fresh_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            runtime=worker.Runtime(SimpleNamespace(),root)
            case=f.refs.proposal()['cases'][0]
            raw=json.dumps({'steps':['نحسب القيمة.'],'final_answer':'76'},ensure_ascii=False)
            from test_armath_development_v4_1 import token_fixture
            item=token_fixture(case,case['problem_id']+':c0',raw)
            calls=[];loads=[]
            class FakeEngine:
                model='SYNTHETIC'
                def load_condition(self,adapted):loads.append(adapted)
                def score_values(self,value):calls.append(deepcopy(value));return [.5]*len(value['reward_positions'])
            class SyntheticProjection:
                def __init__(self,path,*_):self.path=path
                def __enter__(self):
                    (self.path/'attention_arithmetic_private.json').write_text('{"SYNTHETIC":true}')
                def __exit__(self,*_):pass
            class SyntheticObserver:
                def __init__(self,*_):pass
                def __enter__(self):pass
                def __exit__(self,*_):pass
            def fresh(_):runtime.engine=FakeEngine()
            import attention_scores_v4_15 as attention
            import forward_diagnostics_v4_13 as diagnostics
            transitions=[(1,'base_nf4'),(1,'adapter_nf4'),(2,'adapter_nf4'),(2,'base_nf4'),
                         (3,'adapter_nf4'),(3,'base_nf4'),(4,'base_nf4'),(4,'adapter_nf4')]
            with patch.object(runtime,'new_engine',side_effect=fresh),patch.object(attention,'Projection',SyntheticProjection),\
                 patch.object(diagnostics,'Observer',SyntheticObserver),patch.object(binding.qualification,'verify_attention_trace'):
                for index,(block,role) in enumerate(transitions):
                    runtime.score(role,item,block,'SYNTHETIC-'+str(index))
                self.assertEqual(calls,[item]*8);self.assertEqual(runtime.loads,8);self.assertEqual(runtime.forwards,8)
                self.assertEqual(loads,[role=='adapter_nf4' for _,role in transitions])
                with self.assertRaisesRegex(ValueError,'eight condition loads'):runtime.score('base_nf4',item,5,'NINTH')
                runtime.forwards=240
                with self.assertRaisesRegex(ValueError,'cap exceeded'):runtime.score('adapter_nf4',item,4,'OVERFLOW')


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name)
        self.marker=self.directory/'protected';self.marker.write_bytes(b'SYNTHETIC retained history')
        self.original=self.marker.read_bytes()
        body={'kind':'armath_qualified_execution_spec_v4_19','proposal_sha256':f.refs.PROPOSAL_SHA,
            'reference_sha256':e.digest(f.refs.verified()),'release_sha256':e.digest(e.release()),
            'repo':str(self.directory),'repo_head':'SYNTHETIC','original_repo':None,'protected_snapshot':'SYNTHETIC',
            'inventory':{'kind':'SYNTHETIC inventory'},'runtime':{'conditions':synthetic_conditions()},'qualified_private':None,
            'limits':dict(e.LIMITS),'runtime_policy':e.RUNTIME_POLICY,'operations':f.operations(),'approved':False,
            'generation_requests_authorized':0,'scoring_cells_authorized':0,
            'annotation_packet_inputs':[],'protected_test_annotation_inputs':[]}
        self.spec=body|{'spec_sha256':e.digest(body)}
        def preserved(spec):
            if self.marker.read_bytes()!=self.original:raise ValueError('SYNTHETIC protected history changed')
        self.addCleanup(patch.stopall)
        patch.object(e,'assert_preserved',side_effect=preserved).start()
        patch.object(e,'committed_release',return_value=None).start()
        SyntheticBackend.instances=[];SyntheticBackend.fail_at=None;SyntheticBackend.fail_type=TimeoutError
        SyntheticBackend.wrong_metadata=False;SyntheticBackend.score_failure=False
        self.run=e.Run(self.directory/'state',self.spec,self.directory/'guard');self.run.prepare()

    def authorize_fixture(self):
        value=fixture_approval(self.run);e.check_approval(value,self.spec,self.run.root)
        f.immutable.put(self.run.guard/'budget.json',value);f.immutable.put(self.run.root/'budget.json',value)
        f.immutable.put(self.run.guard/'anchor.json',{'approval_sha256':e.digest(value),
            'spec_sha256':self.spec['spec_sha256'],'state_path':str(self.run.root)})
        return value

    seed_spent=fixtures.ExecutorTests.seed_spent
    mirror_fixture=fixtures.ExecutorTests.mirror_fixture

    def phase(self,which,mirrors=None,qc=None,factory=SyntheticBackend):
        return e.phase(self.run,which,input_fn=lambda _:f.CONFIRM[which],backend_factory=factory,
                       mirrors=mirrors,qc=qc,guard=lambda:None,verifier=lambda _:None)

    def qc_fixture(self,mirrors):
        return {'kind':'armath_english_mirror_qc_v4_19','generation_pool_sha256':mirrors['generation_pool_sha256'],
            'mirror_bundle_sha256':e.digest(mirrors),'items':[{'candidate_id':row['candidate_id'],
                'arabic_response_sha256':row['arabic_response_sha256'],'faithful':True,'step_boundaries_one_to_one':True,
                'qualification_ar_en':'SYNTHETIC assertion, no person','independent_of_annotation_author':True,
                'reviewer_identity':'SYNTHETIC fixture actor','evidence_sha256':e.digest('SYNTHETIC no human judgment'),
                'reviewed_at_utc':'2000-01-01T00:00:00Z'} for row in mirrors['items']]}

    def one_generation(self):
        self.authorize_fixture();self.seed_spent(95);return self.phase('generation')

    def diagnostic_generation(self):
        self.authorize_fixture()
        ids={op['candidate_id'] for op in self.spec['operations'] if op['phase']=='scoring' and op['language']=='en'}
        op=next(op for op in self.spec['operations'] if op['phase']=='generation' and op['candidate_id'] in ids)
        self.seed_spent(op['ordinal']-1)
        charge=self.run.reserve(op);self.run.witness(charge,op['wire_sha256'])
        raw=SyntheticBackend().generate(op['body'])
        self.run.outcome(charge,'generated',{'http':raw,'protocol_check':f.gen_result(raw,op)})
        self.seed_spent(96)

    def test_preparation_and_fit_consent_never_authorize_evaluation(self):
        self.assertIsNone(self.run.approval());self.assertFalse((self.run.guard/'charges').exists())
        value=fixture_approval(self.run);value['kind']='arabicprm-matched-qualification-approval-v4.16'
        value.pop('sha256');value=f.immutable.stamped(value)
        with self.assertRaisesRegex(ValueError,'Separate evaluation'):e.check_approval(value,self.spec,self.run.root)
        with self.assertRaises(ValueError):self.phase('generation')
        self.assertEqual(SyntheticBackend.instances,[])

    def test_generation_request_is_unchanged_and_old_charges_are_spent(self):
        result=self.one_generation();self.assertEqual(result['spent'],{'generation':96,'scoring':0})
        self.assertEqual(SyntheticBackend.instances[-1].calls,[self.spec['operations'][95]['body']])
        self.assertEqual(result['generated_candidates'],1)
        self.phase('generation');self.assertEqual(SyntheticBackend.instances[-1].calls,[])
        with self.assertRaises(ValueError):self.run.reserve(self.spec['operations'][95])

    def test_separate_approval_cannot_reset_historical_budget_or_move_state(self):
        value=self.authorize_fixture();self.seed_spent(1)
        moved=e.Run(self.directory/'other',self.spec,self.run.guard)
        with self.assertRaises(ValueError):moved.prepare()
        for key,bad in [('limits',{'generation':97,'scoring':240}),('release_sha256',e.digest('WRONG'))]:
            changed=deepcopy(value);changed[key]=bad;changed.pop('sha256');changed=f.immutable.stamped(changed)
            with self.assertRaises(ValueError):e.check_approval(changed,self.spec,self.run.root)
        self.assertEqual(self.run.read()['spent'],{'generation':1})

    def test_missing_or_changed_english_qc_prevents_even_scoring_reservation(self):
        self.diagnostic_generation();mirrors=self.mirror_fixture();qc=self.qc_fixture(mirrors)
        for change in ('absent','pool','hash','boundaries','time','missing'):
            bad=deepcopy(qc)
            if change=='absent':bad=None
            elif change=='pool':bad['generation_pool_sha256']=e.digest('WRONG')
            elif change=='hash':bad['mirror_bundle_sha256']=e.digest('WRONG')
            elif change=='boundaries':bad['items'][0]['step_boundaries_one_to_one']=False
            elif change=='time':bad['items'][0]['reviewed_at_utc']='2999-01-01T00:00:00Z'
            else:bad['items']=[]
            with self.subTest(change=change),self.assertRaises(ValueError):self.phase('scoring',mirrors,bad)
            self.assertEqual(self.run.read()['spent'],{'generation':96})

    def test_worker_requires_source_bound_current_charge_witness_and_exact_condition(self):
        self.one_generation();mirrors=self.mirror_fixture();qc=self.qc_fixture(mirrors)
        f.immutable.put(self.run.guard/'english_mirrors.json',mirrors);f.immutable.put(self.run.guard/'english_qc.json',qc)
        state=self.run.read();doc,_=f.generation_rows(self.run,state);valid=f.mirror_bundle(self.run,state,mirrors)
        op=next(o for o in self.spec['operations'] if o['phase']=='scoring' and f.score_source(o,doc,valid) is not None)
        problem,text=f.score_source(op,doc,valid);charge=self.run.reserve(op)
        family=next(c['legacy_component_not_verified_family'] for c in f.refs.proposal()['cases'] if c['problem_id']==op['problem_id'])
        payload={'charge':charge,'problem':problem,'text':text,'item_id':op['candidate_id'],
                 'problem_id':op['problem_id'],'family_id':family,'language':'ar'}
        class FakeRuntime:
            def __init__(self,*_):self.loads=0;self.forwards=0
            def prepare(self,p):
                with patch.object(old_backend,'legacy_preparer',return_value=actual_pure_preparer()):
                    item=old_backend.token_record(CharacterTokenizer(),p['problem'],p['text'],p['item_id'],p['problem_id'],p['family_id'])
                item['language']=p['language'];return item
            def score(self,*args):self.loads=1;self.forwards+=1;return [.5]*len(args[1]['reward_positions'])
            def close(self):pass
        directory=self.run.root/'matched_worker';directory.mkdir()
        session=worker.Session(self.run,directory,FakeRuntime)
        with self.assertRaises(ValueError):session.prepare(payload|{'text':text+' CHANGED'})
        item=session.prepare(payload)
        score={'charge':charge,'role':op['role'],'block':op['block'],'input_item':item}
        with self.assertRaises(ValueError):session.score(score)
        self.run.witness(charge,e.digest(item),item)
        with self.assertRaises(ValueError):session.score(score|{'role':'INVALID'})
        scores=session.score(score);self.assertEqual(session.runtime.forwards,1)
        with self.assertRaises(ValueError):session.score(score)
        self.run.outcome(charge,'scored',{'scores':scores,'input_item':item,'model_loads_this_process':1})
        session.close();receipt=f.immutable.load(directory/'completion_receipt.json')
        self.assertEqual(receipt['runtime_origin'],'SYNTHETIC_TEST_RUNTIME')
        self.assertEqual(receipt['forward_calls'],1)

    def test_reserved_startup_and_existing_worker_claim_cannot_retry(self):
        self.one_generation();mirrors=self.mirror_fixture();qc=self.qc_fixture(mirrors)
        op=next(o for o in self.spec['operations'] if o['phase']=='scoring')
        instance=backend.LocalBackend.__new__(backend.LocalBackend)
        instance.run=self.run;instance.process=None;instance.failed=False
        with self.assertRaises((ValueError,AttributeError)):instance.start()
        self.run.reserve(op);f.immutable.put(self.run.guard/'matched_worker_claim.json',{'SYNTHETIC':'spent'})
        with self.assertRaisesRegex(ValueError,'no restart'):instance.start()

    def test_full_synthetic_336_roster_is_bounded_and_never_counted_as_actual_prm(self):
        self.authorize_fixture();generated=self.phase('generation')
        self.assertEqual(generated['generated_candidates'],96)
        mirrors=self.mirror_fixture();self.assertEqual(len(mirrors['items']),8)
        result=self.phase('scoring',mirrors,self.qc_fixture(mirrors))
        self.assertEqual(result['spent'],{'generation':96,'scoring':240})
        self.assertEqual(len(SyntheticBackend.instances[-1].score_calls),240)
        self.assertEqual(SyntheticBackend.instances[-1].loads,8)
        self.assertEqual(result['canonical_arabic_scores'],{'base_nf4':96,'adapter_nf4':96})
        self.assertEqual(result['authenticated_completed_PRM_runs'],0)
        for k in ('1','2','4','8'):
            self.assertEqual(set(result['k_tables'][k]['selectors']),{'first','answer_majority','base_nf4','adapter_nf4'})
        self.assertEqual(self.marker.read_bytes(),self.original)
        for op in (self.spec['operations'][0],self.spec['operations'][-1]):
            with self.assertRaises(ValueError):self.run.reserve(op)


if __name__=='__main__':unittest.main()
