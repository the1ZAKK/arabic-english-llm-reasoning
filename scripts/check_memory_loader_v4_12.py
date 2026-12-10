"""Actual pinned-loader regressions with shared-storage synthetic CPU fixtures.

No real weights, GPU, forward, inference or scoring. Eager-read failure is
injected, not a deliberate real out-of-memory allocation.
"""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'research/prm_arabic_english'))
CASES = ('old_meta_allocation_failure', 'fixed_meta', 'fixed_cpu', 'fixed_auto')


def child(case, checkpoint, report):
    import torch
    import transformers.modeling_utils as mu
    from transformers import AutoModelForCausalLM
    from checkpoint_backend_v4_9 import FitProcessPolicy
    from gpu_fit_worker_v4_7 import sandbox
    from fit_failure_evidence_v4_10 import observe_one_authorized_load, exception_graph
    import memory_mmap_v4_12 as fix
    report.mkdir(); before = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    layout = fix.storage_layout(checkpoint)
    assert layout['unique_storages'] == 1 and layout['shared_storage_present']
    original_reader = torch.serialization._open_zipfile_reader
    reads = []; calls = []
    class Proxy:
        def __init__(self, inner): self.inner = inner
        def __getattr__(self, key): return getattr(self.inner, key)
        def get_storage_from_record(self, *args):
            reads.append(args[1])
            if case == 'old_meta_allocation_failure':
                raise RuntimeError('DefaultCPUAllocator: not enough memory: synthetic eager backing storage denied')
            return self.inner.get_storage_from_record(*args)
    class Reader:
        def __init__(self, *a, **k): self.context = original_reader(*a, **k)
        def __enter__(self): return Proxy(self.context.__enter__())
        def __exit__(self, *a): return self.context.__exit__(*a)
    original = mu.load_state_dict
    sys.addaudithook(FitProcessPolicy(report)); sandbox(report)
    def call():
        if case == 'old_meta_allocation_failure':
            return mu.load_state_dict(str(checkpoint), map_location='meta', weights_only=True)
        with fix.installed(checkpoint, witness=calls.append):
            if case == 'fixed_auto':
                model, info = AutoModelForCausalLM.from_pretrained(str(checkpoint.parent),
                    local_files_only=True, trust_remote_code=False, weights_only=True,
                    use_safetensors=False, low_cpu_mem_usage=True, device_map={'': 'cpu'},
                    torch_dtype=torch.float16, attn_implementation='eager', output_loading_info=True)
                assert all(not info.get(k) for k in ('missing_keys', 'mismatched_keys', 'error_msgs'))
                assert set(info['unexpected_keys']) == {'v_head.summary.weight', 'v_head.summary.bias'}
                assert sum(p.numel() for p in model.parameters()) == 944
                assert all(p.device.type == 'cpu' and p.dtype == torch.float16 for p in model.parameters())
                reference = torch.load(str(checkpoint), map_location='cpu', weights_only=True, mmap=True)
                assert all(torch.equal(value, reference[name]) for name, value in model.state_dict().items())
                del reference
                del model
            else:
                state = mu.load_state_dict(str(checkpoint),
                    map_location='meta' if case == 'fixed_meta' else 'cpu', weights_only=True)
                assert state['v_head.summary.weight'].shape == (1, 1536)
                if case == 'fixed_cpu':
                    a = state['model.embed_tokens.weight']; b = state['lm_head.weight']
                    assert torch.equal(a, b) and a.storage_offset() == b.storage_offset()
                    assert len({t.untyped_storage().data_ptr() for t in state.values()}) == 1
                    a[0, 0] = 9  # Private mapping: the archived bytes must stay unchanged.
                    assert b[0, 0].item() == 9
                else:
                    assert all(t.device.type == 'meta' for t in state.values())
                del state
    with patch.object(torch.serialization, '_open_zipfile_reader', Reader):
        try:
            observe_one_authorized_load(call, report)
            assert case != 'old_meta_allocation_failure'
            assert reads == [] and calls and all(r['mmap'] and r['weights_only'] for r in calls)
            result = {'status': 'ok', 'eager_storage_reads': 0, 'loader_calls': calls}
        except BaseException as exc:
            if case != 'old_meta_allocation_failure': raise
            graph = exception_graph(exc)
            assert [n['type_private'] for n in graph['nodes']] == ['OSError', 'UnicodeDecodeError', 'RuntimeError']
            assert reads == [layout['largest_storage_bytes']]
            assert (report/'load_exception_private.json').exists()
            result = {'status': 'expected_injected_failure', 'eager_storage_reads': len(reads),
                      'error_types': [n['type_private'] for n in graph['nodes']]}
    gc.collect()
    assert mu.load_state_dict is original
    assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == before
    result.update(case=case, fixture_storage_bytes=layout['largest_storage_bytes'],
                  original_bytes_unchanged=True, real_checkpoint_loads=0, forwards=0)
    with (report/'result.json').open('x') as f: json.dump(result, f, sort_keys=True)
    sys.stdout.flush(); sys.stderr.flush(); os._exit(0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', type=Path); p.add_argument('--child', choices=CASES)
    p.add_argument('--checkpoint', type=Path); p.add_argument('--report', type=Path)
    a = p.parse_args()
    if a.child: return child(a.child, a.checkpoint, a.report)
    import torch, transformers
    from transformers import Qwen2Config, AutoModelForCausalLM
    assert torch.__version__ == '2.8.0+cpu' and transformers.__version__ == '4.57.3'
    assert a.output_dir and not a.output_dir.exists()
    a.output_dir.mkdir(parents=True)
    torch.manual_seed(0)
    cfg = Qwen2Config(vocab_size=32, hidden_size=8, intermediate_size=16,
        num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=2,
        max_position_embeddings=1024, tie_word_embeddings=True)
    model = AutoModelForCausalLM.from_config(cfg)
    directory = a.output_dir/'checkpoint'; directory.mkdir(); cfg.save_pretrained(directory)
    flat = torch.zeros(2*1024**2, dtype=torch.float16)  # 4 MiB shared backing storage.
    state = {}; offset = 0
    for name, value in model.state_dict().items():
        if name == 'lm_head.weight': continue
        count = value.numel(); view = flat[offset:offset+count].view(value.shape)
        view.copy_(value); state[name] = view; offset += count
    state['lm_head.weight'] = state['model.embed_tokens.weight']
    state['v_head.summary.weight'] = flat[offset:offset+1536].view(1, 1536); offset += 1536
    state['v_head.summary.bias'] = flat[offset:offset+1]
    checkpoint = directory/'pytorch_model.bin'; torch.save(state, checkpoint)
    del state, model, flat; gc.collect()
    results = []
    env = os.environ | {'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1',
        'CUDA_VISIBLE_DEVICES': '', 'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1'}
    for case in CASES:
        report = a.output_dir/case
        with (a.output_dir/(case+'.log')).open('x') as log:
            run = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()),
                '--child', case, '--checkpoint', str(checkpoint.resolve()), '--report', str(report.resolve())],
                env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
        assert run.returncode == 0, case+' failed; inspect synthetic log'
        results.append(json.loads((report/'result.json').read_bytes()))
    summary = {'kind': 'actual_pinned_meta_mmap_synthetic_regressions_v4_12',
        'platform': sys.platform, 'torch': torch.__version__, 'transformers': transformers.__version__,
        'cases': results, 'model_forwards': 0, 'real_model_operations': 0,
        'laptop_memory_headroom_verified': False}
    with (a.output_dir/'summary.json').open('x') as f: json.dump(summary, f, sort_keys=True, indent=2)
    print('META MMAP PASSED: original eager failure captured; repaired meta/CPU/from_pretrained share storage without eager reads.')


if __name__ == '__main__': main()
