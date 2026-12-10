"""Pinned CPU-only synthetic checkpoint probes; no real weights or forwards.

Each guarded child is fresh. A deliberate bind injection tests the ACTUAL
Transformers exception wrapper and private cause recorder, not a claimed cause
of the laptop failure. All files are newly created synthetic fixtures.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research/prm_arabic_english'))
CASES=('plain_cpu','guard_cpu','plain_meta','guard_meta','plain_auto','guard_auto','guard_injected_bind')


def child(case,checkpoint,report):
    import torch,transformers
    from transformers import AutoModelForCausalLM
    from transformers.modeling_utils import load_state_dict
    from checkpoint_backend_v4_9 import FitProcessPolicy
    from gpu_fit_worker_v4_7 import sandbox
    from fit_failure_evidence_v4_10 import exception_graph,observe_one_authorized_load
    assert torch.__version__=='2.8.0+cpu' and transformers.__version__=='4.57.3'
    report.mkdir(exist_ok=False)
    if case.startswith('guard_'):
        sys.addaudithook(FitProcessPolicy(report));sandbox(report)
    if case=='guard_injected_bind':
        import socket
        original=torch.load
        def injected(*args,**kwargs):
            assert kwargs.get('weights_only') is True
            with socket.socket() as s:s.bind(('127.0.0.1',0))
            return original(*args,**kwargs)
        torch.load=injected
    try:
        def call():
            if case.endswith('auto'):
                model,info=AutoModelForCausalLM.from_pretrained(str(checkpoint.parent),
                    local_files_only=True,trust_remote_code=False,weights_only=True,
                    use_safetensors=False,low_cpu_mem_usage=True,device_map={'':'cpu'},
                    torch_dtype=torch.float16,attn_implementation='eager',output_loading_info=True)
                assert sum(p.numel() for p in model.parameters())==944
                assert all(not info.get(k) for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs'))
                return {'parameters':944,'all_CPU':all(p.device.type=='cpu' for p in model.parameters())}
            state=load_state_dict(str(checkpoint),map_location='meta' if case.endswith('meta') else 'cpu',weights_only=True)
            assert state and all(str(v.device)==('meta' if case.endswith('meta') else 'cpu') for v in state.values())
            return {'state_keys':len(state)}
        details=observe_one_authorized_load(call,report)
        result={'case':case,'status':'ok','details':details,'synthetic_fixture_only':True}
    except BaseException as exc:
        graph=exception_graph(exc)
        result={'case':case,'status':'failed','error_types':[n['type_private'] for n in graph['nodes']],
                'generic_wrapper':str(exc).startswith('Unable to load weights from pytorch checkpoint'),
                'injected_denial_captured':any(n['message_private']=='startup_network_access_denied' for n in graph['nodes']),
                'private_graph_present':(report/'load_exception_private.json').is_file()}
    result['denied_events']=[json.loads(p.read_bytes())['event'] for p in sorted((report/'denied_actions_private').glob('*.json'))]
    with (report/'result.json').open('x') as f:json.dump(result,f,sort_keys=True)
    # Native library atexit cleanup is outside this fixture's write boundary;
    # do not grant writes elsewhere merely to clean imported-library temp files.
    sys.stdout.flush();sys.stderr.flush();os._exit(0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path)
    p.add_argument('--child',choices=CASES);p.add_argument('--checkpoint',type=Path);p.add_argument('--report',type=Path)
    a=p.parse_args()
    if a.child:return child(a.child,a.checkpoint,a.report)
    assert a.output_dir and not a.output_dir.exists(),'new synthetic output directory required'
    a.output_dir.mkdir(parents=True)
    import torch,transformers,accelerate
    from transformers import AutoModelForCausalLM,Qwen2Config
    assert torch.__version__=='2.8.0+cpu' and transformers.__version__=='4.57.3' and accelerate.__version__=='1.11.0'
    torch.manual_seed(0)
    config=Qwen2Config(vocab_size=32,hidden_size=8,intermediate_size=16,num_hidden_layers=1,
        num_attention_heads=2,num_key_value_heads=2,max_position_embeddings=32,tie_word_embeddings=True)
    model=AutoModelForCausalLM.from_config(config);assert sum(p.numel() for p in model.parameters())==944
    model.save_pretrained(a.output_dir/'checkpoint',safe_serialization=False)
    checkpoint=a.output_dir/'checkpoint/pytorch_model.bin';assert checkpoint.stat().st_size<65536
    env=os.environ|{'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','CUDA_VISIBLE_DEVICES':'',
        'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','TOKENIZERS_PARALLELISM':'false'}
    results=[]
    for case in CASES:
        report=a.output_dir/case
        with (a.output_dir/(case+'.log')).open('x') as log:
            out=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--child',case,
                '--checkpoint',str(checkpoint.resolve()),'--report',str(report.resolve())],
                env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        assert out.returncode==0,case+' child failed; retain fixture logs'
        row=json.loads((report/'result.json').read_bytes());results.append(row)
        if case=='guard_injected_bind':
            assert row['status']=='failed' and row['generic_wrapper'] and row['injected_denial_captured'] and row['private_graph_present'],row
            assert row['denied_events']==['socket.bind'],row
        else:assert row['status']=='ok' and not row['denied_events'],row
    import transformers.modeling_utils as mu
    import torch.serialization as ts
    summary={'kind':'pinned_synthetic_CPU_loader_checks_v4_11','platform':sys.platform,
        'python':sys.version.split()[0],'torch':torch.__version__,'transformers':transformers.__version__,
        'transformers_loader_source_sha256':hashlib.sha256(Path(mu.__file__).read_bytes()).hexdigest(),
        'torch_serialization_source_sha256':hashlib.sha256(Path(ts.__file__).read_bytes()).hexdigest(),
        'checkpoint_bytes':checkpoint.stat().st_size,'synthetic_parameters':944,'cases':results,
        'real_model_checkpoints_read':0,'model_forwards':0,'controlled_generation_requests':0,
        'controlled_scoring_cells':0,'laptop_root_cause_established':False}
    with (a.output_dir/'summary.json').open('x') as f:json.dump(summary,f,sort_keys=True,indent=2)
    print('PINNED SYNTHETIC CPU LOADER PASSED: 6 genuine fixture loads, 1 deliberately injected bind denial; no real weights or forwards.')


if __name__=='__main__':main()
