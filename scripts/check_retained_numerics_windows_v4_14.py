"""Native PS5.1 read-only extraction on disposable numerical summaries only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]


def stats(shape=(1,32,1536), nan=0, neginf=0, posinf=0, dtype='torch.float16',device='cuda:0'):
    import math
    n=math.prod(shape);finite=n-nan-neginf-posinf
    return {'shape':list(shape),'dtype':dtype,'device':device,'elements':n,'finite':finite,
        'nan':nan,'posinf':posinf,'neginf':neginf,'all_finite':finite==n,
        'finite_min':0.0 if finite else None,'finite_max':1.0 if finite else None}


def documents():
    events=[]
    for stage,kind,bad in [('body.model.embed_tokens.input','body_module_input',False),
        ('body.model.embed_tokens','body_module_output',False),
        ('body.model.layers.0.self_attn.q_proj','body_module_output',False),
        ('body.model.layers.0.self_attn.k_proj','body_module_output',False),
        ('body.model.layers.0.self_attn.v_proj','body_module_output',False),
        ('body.model.layers.0.self_attn.o_proj.input','body_module_input',True),
        ('body.model.layers.0.self_attn.o_proj','body_module_output',True),
        ('body.final_hidden_state','final_hidden_state',True),
        ('head.input','head_input',True),('head.linear_input','head_input_after_cast',True),
        ('head.linear_output','head_linear_output',True),('head.output','value_head_output',True),
        ('wrapper.values','reward_probabilities',True)]:
        events.append({'sequence':len(events),'stage':stage,'kind':kind,'on_reward_path':True,
            **stats(nan=1 if bad else 0)})
    validation={'finite_all':False,'unit_interval_all':False,'frozen_validation_passes':False,
        'frozen_range_check_would_be_evaluated':False}
    share={'schema':'arabicprm-forward-probe-share-v4.13','status':'forward_probe_failed_preserve_claim',
        'plan_sha256':'19766cc8db1b1bc2b3dbeec787c1adc42220ea77f77ba7bd1597bc4b7b4cda93',
        'release_sha256':'7d53e180418321472b9f32c2b1bbe94369c2163d14251122229dd290a01f39e0',
        'reservations_consumed':3,'operations_dispatched':3,'ledger_integrity':True,'validation':validation}
    head={name:stats(shape,device='cpu',dtype='torch.float32') for name,shape in
        [('summary.weight',(1,1536)),('summary.bias',(1,))]}
    equal={name:True for name in head}
    q=[{'module_private':'model.layers.0.self_attn.'+name,'class':'Linear4bit','quant_state_present':True,
         'compute_dtype':'torch.float16','weight_dtype':'torch.uint8','quant_type':'nf4','nested':True,
         'floating_buffers':{'absmax':stats((24,),dtype='torch.uint8'),'code':stats((16,),dtype='torch.float32')}}
        for name in ('q_proj','k_proj','v_proj','o_proj')]
    return {'execution_share_status.json':share,
        'forward_stages_private.json':{'schema':'arabicprm-private-forward-stages-v4.13','flags':{'return_probs':True},
            'validation':validation,'events':events},
        'quantization_initialization_private.json':{'is_loaded_in_4bit':True,'modules_private':q},
        'head_restoration_private.json':{'saved_head':head,'after_strict_restoration':head,
            'exact_expected_conversion':equal,'source_checkpoint_file_sha256':'f'*64},
        'head_after_final_cast_private.json':{'parameters':head,'exact_expected_fp16_conversion':equal}}


def main():
    if sys.platform!='win32':raise SystemExit('Native Windows/PowerShell 5.1 fixtures only')
    parser=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
        '$PSVersionTable.PSVersion.ToString()'],capture_output=True,text=True,check=True)
    assert parser.stdout.strip().startswith('5.1.')
    script=ROOT/'research/forward_evidence_v4_14/extract_retained_forward_v4_13.ps1'
    for case in ('healthy_extract','no_hash_cmdlet','redaction','missing_quant_state','invalid_quant_buffer','false_head_check',
                 'wrong_claim','corrupt_counts','missing_file'):
        with tempfile.TemporaryDirectory(prefix='retained numerical evidence ') as temp:
            root=Path(temp)/'ArabicPRM/forward-probe-v4-13';report=root/'reports'/('a'*32)
            report.mkdir(parents=True);docs=documents()
            claim={'schema':'arabicprm-forward-probe-claim-v4.13','report_id':report.name,
                   'plan_sha256':docs['execution_share_status.json']['plan_sha256']}
            if case=='redaction':
                docs['forward_stages_private.json']['events'][5]['stage']='C:\\Users\\SECRET_PERSON\\weights.pt'
                docs['quantization_initialization_private.json']['modules_private'][0]['module_private']='SECRET_PERSON'
                docs['head_restoration_private.json']['raw_tensor_values_private']=['SECRET_PERSON']
            if case=='missing_quant_state':
                q=docs['quantization_initialization_private.json']['modules_private'][0]
                q['quant_state_present']=False;q.pop('floating_buffers')
            if case=='invalid_quant_buffer':
                docs['quantization_initialization_private.json']['modules_private'][0]['floating_buffers']['code']=stats((16,),nan=1)
            if case=='false_head_check':docs['head_restoration_private.json']['exact_expected_conversion']['summary.weight']=False
            if case=='wrong_claim':claim['report_id']='../SECRET_PERSON'
            if case=='corrupt_counts':docs['forward_stages_private.json']['events'][0]['finite']=999999
            (root/'execution_claim.json').write_text(json.dumps(claim))
            for name,value in docs.items():(report/name).write_text(json.dumps(value))
            if case=='missing_file':(report/'head_restoration_private.json').unlink()
            before={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
            command=['powershell.exe','-NoProfile','-NonInteractive','-File',str(script)]
            if case=='no_hash_cmdlet':
                command=['powershell.exe','-NoProfile','-NonInteractive','-Command',
                    "function Get-FileHash { throw 'unavailable_hash_cmdlet' }; & $env:AP_FIXTURE_SCRIPT"]
            run=subprocess.run(command,capture_output=True,encoding='utf-8',
                env=os.environ|{'LOCALAPPDATA':temp,'AP_FIXTURE_SCRIPT':str(script)})
            after={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
            assert before==after,(case,'modified retained files')
            assert 'SECRET_PERSON' not in run.stdout+run.stderr,(case,'private data exposed')
            if case in ('wrong_claim','corrupt_counts','missing_file'):
                assert run.returncode!=0 and 'No files were changed' in run.stderr,(case,run.stdout,run.stderr)
                continue
            if run.returncode!=0 and case=='healthy_extract':
                # Disposable synthetic data only. The delivered extractor keeps
                # its private-safe fixed error; this diagnostic copy is never
                # used on laptop files or published as an executable handoff.
                debug=Path(temp)/'synthetic_debug.ps1'
                raw=script.read_text()
                marker="        throw 'Retained evidence is missing, inconsistent, or unsafe to display. No files were changed and no model operation ran.'"
                assert raw.count(marker)==1
                debug.write_text(raw.replace(marker,"        Write-Output ('SYNTHETIC ERROR: '+$_.Exception.Message+'; line '+$_.InvocationInfo.ScriptLineNumber); throw 'synthetic_debug_only'"))
                detail=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(debug)],
                    capture_output=True,encoding='utf-8',env=os.environ|{'LOCALAPPDATA':temp})
                print(detail.stdout)
            assert run.returncode==0,(case,run.stderr)
            result=json.loads(run.stdout);assert result['new_model_operations']==0
            assert result['heads']['restore_equal']['summary.bias'] is True
            if case=='redaction':assert result['earliest_reward_path_observation'][0]['module']=='unrecognized_module_redacted'
            else:assert result['earliest_reward_path_observation'][0]['tensor_role']=='attention_context'
            if case=='missing_quant_state':assert result['quantization']['missing_state_count']==1
            if case=='invalid_quant_buffer':assert result['quantization']['nonfinite_buffer_modules']==1
            if case=='false_head_check':assert result['heads']['restore_equal']['summary.weight'] is False
            print('NATIVE RETAINED EXTRACTION PASSED:',case)
    print('9 native PowerShell 5.1 fixtures passed; retained bytes unchanged, paths/raw tensors excluded, zero model operations.')


if __name__=='__main__':main()
