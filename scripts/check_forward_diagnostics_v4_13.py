"""Actual frozen PRM wrapper/head restore on synthetic CPU data only.

These are numerical fault-injection regressions, not checkpoint diagnosis or
PRM evaluation results. No real model weights, NF4 GPU load or inference call.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/'research/prm_arabic_english'))


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(); assert not a.output_dir.exists(); a.output_dir.mkdir(parents=True)
    import torch
    from model_utils.prm_model import PRM_MODEL
    import gpu_fit_worker_v4_7 as frozen
    import checkpoint_slices_v4_6_1 as slices
    import forward_diagnostics_v4_13 as diagnostic
    assert torch.__version__ == '2.8.0+cpu'
    torch.manual_seed(0); cases = []
    class Body(torch.nn.Module):
        def __init__(self, hidden):
            super().__init__(); self.config = SimpleNamespace(hidden_size=1536,
                summary_dropout_prob=0.0, is_encoder_decoder=False)
            self.lm_head = torch.nn.Linear(1, 1); self.prepare_inputs_for_generation = lambda *a, **k: None
            self.hidden = hidden; self.block = torch.nn.Identity()
        def forward(self, input_ids=None, attention_mask=None, **kwargs):
            hidden = self.block(self.hidden)
            return SimpleNamespace(hidden_states=(hidden,), logits=torch.zeros(1, 32, 7, dtype=torch.float16), loss=None)

    def run(name, hidden, weight, bias=0.0, dtype=torch.float16, return_probs=True, expected=None):
        report = a.output_dir/name; report.mkdir()
        path = report/'synthetic.bin'
        source = {'model.embed_tokens.weight': torch.ones(2, 3),
            'v_head.summary.weight': weight.clone().reshape(1, 1536),
            'v_head.summary.bias': torch.tensor([bias], dtype=weight.dtype)}
        torch.save(source, path)
        before = hashlib.sha256(path.read_bytes()).hexdigest(); metadata = slices.archive_metadata(path)
        item = {'checkpoint_file_private': str(path), 'checkpoint_file_sha256': before, 'checkpoint': metadata}
        # Real bounded archive -> torch.frombuffer -> clone/reshape -> strict
        # load_state_dict path from the frozen loader, no replacement head.
        model = PRM_MODEL(Body(hidden)); model.is_peft_model = False
        engine = diagnostic.engine_class(frozen.Engine, report)(
            {'models_private': {'artifacts_private': [dict(item, id='B001')]}})
        engine.restore_condition_head(model, False)
        restored = engine._observed_saved_head
        model.v_head.to(dtype=dtype); model.eval()
        for k, v in model.v_head.state_dict().items():
            assert torch.equal(v.view(torch.uint8), restored[k].to(dtype=dtype).view(torch.uint8)), name
        params_before = {k: v.detach().clone().view(torch.uint8) for k, v in model.v_head.state_dict().items()}
        head_stats = diagnostic.head_summary(model)
        # Exact old decision; diagnostics neither bypass nor repair it. Check
        # that private diagnostics already exist when that decision raises.
        try:
            with torch.inference_mode(), diagnostic.Observer(model, report) as observation:
                logits, loss, rewards = model(input_ids=torch.ones(1, 32, dtype=torch.long),
                    return_probs=return_probs, use_cache=False)
                assert (report/'forward_stages_private.json').is_file()
                diagnostic.check(bool(torch.isfinite(rewards).all().item()) and
                    bool(((rewards >= 0) & (rewards <= 1)).all().item()), 'invalid_reward_values')
            passed = True
        except ValueError as exc:
            assert str(exc) == 'invalid_reward_values'; passed = False
        flags = diagnostic.reward_validation(rewards)
        assert passed == flags['frozen_validation_passes']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == before
        assert all(torch.equal(v.detach().view(torch.uint8), params_before[k]) for k, v in model.v_head.state_dict().items())
        assert not model._forward_hooks and not model.v_head.summary._forward_hooks
        doc = json.loads((report/'forward_stages_private.json').read_bytes())
        assert doc['validation'] == flags and doc['outputs_modified'] is False
        result = {'case': name, 'validation': flags,
            'first_bad_stage_kind': observation.first_bad_reward_path['kind'] if observation.first_bad_reward_path else None,
            'head_finite': all(x['all_finite'] for x in head_stats.values()),
            'nan_rewards': int(torch.isnan(rewards).sum().item()), 'original_bytes_unchanged': True}
        if expected:
            for key, value in expected.items(): assert result[key] == value, (name, key, result)
        cases.append(result)

    one = torch.zeros(1536); one[0] = 1
    healthy = torch.ones(1, 32, 1536, dtype=torch.float16)
    run('healthy', healthy, one, expected={'nan_rewards': 0, 'head_finite': True, 'first_bad_stage_kind': None})
    h = healthy.clone(); h[0, 0, 0] = math.nan
    run('nan_hidden', h, one, expected={'nan_rewards': 1, 'head_finite': True, 'first_bad_stage_kind': 'body_module_input'})
    h = healthy.clone(); h[0, 0, 0] = math.inf
    run('inf_hidden_zero_weight', h, torch.zeros(1536), expected={'nan_rewards': 1, 'first_bad_stage_kind': 'body_module_input'})
    w = one.clone(); w[0] = math.nan
    run('nan_saved_head', healthy, w, expected={'head_finite': False, 'nan_rewards': 32, 'first_bad_stage_kind': 'head_linear_output'})
    h = healthy.clone(); h[:, :, 1] = -1; w = torch.zeros(1536); w[:2] = 1e10
    run('fp16_head_conversion_overflow', h, w, expected={'head_finite': False, 'nan_rewards': 32, 'first_bad_stage_kind': 'head_linear_output'})
    # Counterfactual only: same synthetic saved values in FP32, not a proposed
    # laptop precision change or evidence of the real failure's cause.
    run('counterfactual_fp32_head', h, w, dtype=torch.float32,
        expected={'head_finite': True, 'nan_rewards': 0, 'first_bad_stage_kind': None})
    h = torch.ones(1, 32, 1536, dtype=torch.bfloat16); h[:, :, 0] = 1e10
    run('head_input_cast_overflow', h, torch.zeros(1536),
        expected={'head_finite': True, 'nan_rewards': 32, 'first_bad_stage_kind': 'head_input_after_cast'})
    h = healthy.clone(); h[:, :, 0] = 2; w = one*65504
    run('raw_head_overflow_sigmoid_finite', h, w,
        expected={'head_finite': True, 'nan_rewards': 0, 'first_bad_stage_kind': 'head_linear_output'})
    assert cases[-1]['validation']['frozen_validation_passes'] is True
    run('wrong_return_probs_flag', healthy, one*2, return_probs=False,
        expected={'head_finite': True, 'nan_rewards': 0})
    assert cases[-1]['validation']['finite_all'] and not cases[-1]['validation']['unit_interval_all']
    # A noncontiguous diagnostic reduction stays bounded and counts precisely.
    view = torch.arange(300000, dtype=torch.float32).reshape(500, 600).t()
    view[0, 0] = math.nan; view[1, 0] = math.inf; view[2, 0] = -math.inf
    stats = diagnostic.tensor_summary(view)
    assert (stats['finite'], stats['nan'], stats['posinf'], stats['neginf']) == (299997, 1, 1, 1)
    assert stats['finite_min'] == 3.0 and stats['finite_max'] == 299999.0
    assert max(block.numel() for block in diagnostic.chunks(view)) <= diagnostic.MAX_CHUNK
    # Quantization initialization is observed without dequantizing or forwarding.
    fake = Body(healthy)
    fake.lm_head.weight.quant_state = SimpleNamespace(quant_type='nf4', nested=True,
        absmax=torch.tensor([1.0]), code=torch.tensor([math.nan]), offset=torch.tensor([0.0]),
        state2=SimpleNamespace(absmax=torch.tensor([math.inf])))
    quant = diagnostic.quantization_summary(SimpleNamespace(pretrained_model=fake))
    buffers = quant['modules_private'][0]['floating_buffers']
    assert buffers['code']['nan'] == 1 and buffers['nested_absmax']['posinf'] == 1
    # A body exception still saves partial evidence and removes every hook.
    broken = PRM_MODEL(Body(healthy)); broken.is_peft_model = False
    def fail(*args, **kwargs): raise RuntimeError('SYNTHETIC_BODY_FAILURE')
    broken.pretrained_model.block.forward = fail
    interrupted = a.output_dir/'interrupted'; interrupted.mkdir()
    try:
        with diagnostic.Observer(broken, interrupted):
            broken(input_ids=torch.ones(1, 32, dtype=torch.long), return_probs=True, use_cache=False)
        raise AssertionError('expected synthetic exception')
    except RuntimeError as exc: assert str(exc) == 'SYNTHETIC_BODY_FAILURE'
    assert json.loads((interrupted/'forward_stages_private.json').read_bytes())['validation'] is None
    assert all(not m._forward_hooks and not m._forward_pre_hooks for m in broken.modules())
    summary = {'kind': 'synthetic_frozen_wrapper_head_regressions_v4.13', 'platform': sys.platform,
        'torch': torch.__version__, 'cases': cases, 'real_checkpoints_read': 0,
        'real_model_operations': 0, 'controlled_generation_requests': 0, 'controlled_scoring_cells': 0,
        'laptop_first_invalid_stage_established': False, 'precision_policy_changed_for_laptop': False,
        'noncontiguous_bounded_reductions': True, 'quantization_buffer_faults_detected': True,
        'exception_evidence_and_hook_cleanup': True}
    with (a.output_dir/'summary.json').open('x') as f: json.dump(summary, f, sort_keys=True, indent=2, allow_nan=False)
    print('FORWARD DIAGNOSTICS PASSED: actual frozen wrapper and bounded head restoration; NaN/Inf/cast/overflow/output cases distinguished; no real model operations.')


if __name__ == '__main__': main()
