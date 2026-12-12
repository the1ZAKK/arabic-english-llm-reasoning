"""Observations only: never repair numbers, replace parameters or change dtype.

All ML imports are lazy. The byte audit uses standard-library decoding of
small, already hash/metadata-verified reward-head windows, not tensor loading.
"""
from contextlib import AbstractContextManager
import hashlib
import json
import math
from pathlib import Path
import struct

WRAPPER_SHA256 = '308901e62bc6ef7fb23148b82933ce9c723da0cba2c9a88300a02f543839821f'
MAX_CHUNK = 65536


def check(ok, code):
    if not ok: raise ValueError(code)


def write_new(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False)


def scalar_summary(values):
    values = list(values); finite = [v for v in values if math.isfinite(v)]
    return {'elements': len(values), 'finite': len(finite),
        'nan': sum(math.isnan(v) for v in values),
        'posinf': sum(v == math.inf for v in values), 'neginf': sum(v == -math.inf for v in values),
        'finite_min': min(finite) if finite else None, 'finite_max': max(finite) if finite else None,
        'all_finite': len(finite) == len(values)}


def head_byte_audit(buffers):
    rows = {}
    for name, row in buffers.items():
        raw = row['bytes']; dtype = row['dtype']
        check(len(raw) <= 1024*1024 and dtype in ('F16', 'BF16', 'F32'), 'bounded_known_head_dtype_required')
        if dtype == 'BF16':
            values = [struct.unpack('<f', b'\x00\x00'+raw[i:i+2])[0] for i in range(0, len(raw), 2)]
        else:
            values = [r[0] for r in struct.iter_unpack('<e' if dtype == 'F16' else '<f', raw)]
        check(len(values) == math.prod(row['shape']), 'head_bytes_shape_mismatch')
        projected = []
        for value in values:
            try: projected.append(struct.unpack('<e', struct.pack('<e', value))[0])
            except OverflowError: projected.append(math.copysign(math.inf, value))
        rows[name] = {'source_dtype': dtype, 'shape': row['shape'], 'source_sha256': hashlib.sha256(raw).hexdigest(),
            'source': scalar_summary(values), 'current_fp16_conversion': scalar_summary(projected)}
    return {'head_parameters': rows, 'source_all_finite': all(r['source']['all_finite'] for r in rows.values()),
        'fp16_conversion_all_finite': all(r['current_fp16_conversion']['all_finite'] for r in rows.values()),
        'model_operations': 0, 'tensor_libraries_imported': False}


def chunks(tensor):
    """Bound temporary reductions even for noncontiguous views."""
    if tensor.numel() <= MAX_CHUNK:
        yield tensor.detach().reshape(-1)
    else:
        axis = max(range(tensor.ndim), key=lambda i: tensor.shape[i])
        width = max(1, MAX_CHUNK // max(1, tensor.numel()//tensor.shape[axis]))
        for block in tensor.split(width, dim=axis): yield from chunks(block)


def tensor_summary(tensor):
    import torch
    check(isinstance(tensor, torch.Tensor) and tensor.layout == torch.strided and not tensor.is_complex(),
          'diagnostic_requires_dense_real_tensor')
    row = {'shape': list(tensor.shape), 'dtype': str(tensor.dtype), 'device': str(tensor.device),
        'elements': tensor.numel(), 'finite': 0, 'nan': 0, 'posinf': 0, 'neginf': 0,
        'finite_min': None, 'finite_max': None}
    for block in chunks(tensor):
        finite = torch.isfinite(block); count = int(finite.sum().item()); row['finite'] += count
        if block.is_floating_point():
            row['nan'] += int(torch.isnan(block).sum().item())
            row['posinf'] += int(torch.isposinf(block).sum().item()); row['neginf'] += int(torch.isneginf(block).sum().item())
        if count:
            if block.is_floating_point():
                lo = float(torch.where(finite, block, math.inf).amin().item())
                hi = float(torch.where(finite, block, -math.inf).amax().item())
            else: lo, hi = float(block.amin().item()), float(block.amax().item())
            row['finite_min'] = lo if row['finite_min'] is None else min(lo, row['finite_min'])
            row['finite_max'] = hi if row['finite_max'] is None else max(hi, row['finite_max'])
    row['all_finite'] = row['finite'] == row['elements']
    return row


def reward_validation(values):
    import torch
    # Evaluate BOTH predicates for evidence; the original frozen guard is still
    # called unchanged by Engine.forward and retains its short-circuit behavior.
    finite = bool(torch.isfinite(values).all().item())
    unit = bool(((values >= 0) & (values <= 1)).all().item())
    return {'finite_all': finite, 'unit_interval_all': unit, 'frozen_validation_passes': finite and unit,
        'frozen_range_check_would_be_evaluated': finite,
        'finite_outside_unit_interval': int((torch.isfinite(values) & ((values < 0) | (values > 1))).sum().item())}


def first_tensor(value):
    import torch
    if isinstance(value, torch.Tensor): return value
    if isinstance(value, (list, tuple)):
        return next((v for v in value if isinstance(v, torch.Tensor)), None)
    return None


def direct_tensors(value):
    import torch
    if isinstance(value, torch.Tensor): return [('', value)]
    if isinstance(value, (list, tuple)):
        return [(str(i), v) for i, v in enumerate(value) if isinstance(v, torch.Tensor)]
    return []


class Observer(AbstractContextManager):
    """Hooks return None and never retain or change model outputs/parameters."""
    def __init__(self, model, report=None):
        self.model = model; self.report = Path(report) if report else None
        self.events = []; self.handles = []; self.validation = None; self.flags = {}
        self.first_bad = None; self.first_bad_reward_path = None; self.written = False

    def observe(self, name, kind, value, reward_path=True):
        if value is None: return
        check(len(self.events) < 4096, 'diagnostic_event_limit')
        row = {'sequence': len(self.events), 'stage': name, 'kind': kind,
               'on_reward_path': reward_path, **tensor_summary(value)}
        self.events.append(row)
        if not row['all_finite']:
            if self.first_bad is None: self.first_bad = {'stage': name, 'kind': kind, 'sequence': row['sequence']}
            if reward_path and self.first_bad_reward_path is None: self.first_bad_reward_path = self.first_bad if self.first_bad['stage'] == name else {'stage': name, 'kind': kind, 'sequence': row['sequence']}

    def __enter__(self):
        import model_utils.prm_model as wrapper
        check(hashlib.sha256(wrapper.__loader__.get_data(wrapper.__file__)).hexdigest() == WRAPPER_SHA256,
              'frozen_wrapper_source_changed')
        check(isinstance(self.model, wrapper.PRM_MODEL), 'actual_frozen_wrapper_required')
        def pre(module, args, kwargs):
            self.flags = {'return_probs': kwargs.get('return_probs', False), 'use_cache': kwargs.get('use_cache'),
                          'training': module.training}
        self.handles.append(self.model.register_forward_pre_hook(pre, with_kwargs=True))
        body = self.model.pretrained_model
        for name, module in body.named_modules():
            if not name or any(module.children()): continue
            reward_path = not (name == 'lm_head' or name.endswith('.lm_head'))
            def module_in(module, args, name=name, reward_path=reward_path):
                self.observe('body.'+name+'.input', 'body_module_input', first_tensor(args), reward_path)
            self.handles.append(module.register_forward_pre_hook(module_in))
            def hook(module, args, result, name=name, reward_path=reward_path):
                for suffix, value in direct_tensors(result):
                    self.observe('body.'+name+('.'+suffix if suffix else ''), 'body_module_output', value, reward_path)
            self.handles.append(module.register_forward_hook(hook))
        def body_done(module, args, result):
            hidden = getattr(result, 'hidden_states', None)
            if hidden: self.observe('body.final_hidden_state', 'final_hidden_state', hidden[-1])
            self.observe('body.lm_logits', 'lm_logits', getattr(result, 'logits', None), False)
        self.handles.append(body.register_forward_hook(body_done))
        def head_in(module, args): self.observe('head.input', 'head_input', first_tensor(args))
        self.handles.append(self.model.v_head.register_forward_pre_hook(head_in))
        def summary_in(module, args): self.observe('head.linear_input', 'head_input_after_cast', first_tensor(args))
        self.handles.append(self.model.v_head.summary.register_forward_pre_hook(summary_in))
        def summary_out(module, args, result): self.observe('head.linear_output', 'head_linear_output', result)
        self.handles.append(self.model.v_head.summary.register_forward_hook(summary_out))
        def head_out(module, args, result): self.observe('head.output', 'value_head_output', result)
        self.handles.append(self.model.v_head.register_forward_hook(head_out))
        def wrapper_out(module, args, result):
            if isinstance(result, tuple) and len(result) in (3, 4):
                self.observe('wrapper.values', 'reward_probabilities' if self.flags.get('return_probs') else 'raw_values_returned', result[2])
                self.validation = reward_validation(result[2])
            self.write()  # Before the caller's frozen validation can raise.
        self.handles.append(self.model.register_forward_hook(wrapper_out))
        return self

    def document(self):
        return {'schema': 'arabicprm-private-forward-stages-v4.13', 'flags': self.flags,
            'first_nonfinite_stage': self.first_bad, 'first_nonfinite_reward_path_stage': self.first_bad_reward_path,
            'validation': self.validation, 'events': self.events, 'outputs_modified': False,
            'weights_or_precision_changed': False, 'tensor_values_exported': False}

    def write(self):
        if self.report is not None and not self.written:
            write_new(self.report/'forward_stages_private.json', self.document()); self.written = True

    def __exit__(self, *exc):
        for handle in self.handles: handle.remove()
        self.write(); return False


def head_summary(model):
    return {name: tensor_summary(value) for name, value in model.v_head.state_dict().items()}


def quantization_summary(model):
    rows = []
    for name, module in model.pretrained_model.named_modules():
        weight = getattr(module, 'weight', None); state = getattr(weight, 'quant_state', None)
        if 'bitsandbytes' not in type(module).__module__ and state is None: continue
        row = {'module_private': name, 'class': type(module).__name__,
            'compute_dtype': str(getattr(module, 'compute_dtype', None)),
            'weight_dtype': str(getattr(weight, 'dtype', None)), 'quant_state_present': state is not None}
        if state is not None:
            row.update(quant_type=getattr(state, 'quant_type', None), nested=getattr(state, 'nested', None))
            row['floating_buffers'] = {}
            for key, value in (('absmax', getattr(state, 'absmax', None)), ('code', getattr(state, 'code', None)),
                    ('offset', getattr(state, 'offset', None)), ('nested_absmax', getattr(getattr(state, 'state2', None), 'absmax', None))):
                if hasattr(value, 'numel'): row['floating_buffers'][key] = tensor_summary(value)
        rows.append(row)
    return {'is_loaded_in_4bit': getattr(model.pretrained_model, 'is_loaded_in_4bit', False), 'modules_private': rows}


def engine_class(parent, report, expected_tokenizer=None):
    """Add observations around the EXACT inherited restoration/load/forward."""
    import torch
    report = Path(report)
    class Engine(parent):
        def head(self, item, prefix):
            result = super().head(item, prefix)
            self._observed_saved_head = result
            return result

        def load_tokenizer(self):
            result = super().load_tokenizer()
            if expected_tokenizer is not None:
                check(result == expected_tokenizer, 'synthetic_tokenizer_identity_changed')
            return result

        def restore_condition_head(self, model, adapted):
            super().restore_condition_head(model, adapted)
            item, prefix = (self.artifact('H002'), 'summary.') if adapted else (self.artifact('B001'), 'v_head.summary.')
            saved = self._observed_saved_head  # Original read; no duplicate checkpoint scan.
            current = model.v_head.state_dict()
            equality = {name: torch.equal(value.detach().cpu().view(torch.uint8),
                saved[name].to(dtype=value.dtype).cpu().view(torch.uint8)) for name, value in current.items()}
            write_new(report/'head_restoration_private.json', {'saved_head': {k: tensor_summary(v) for k, v in saved.items()},
                'after_strict_restoration': head_summary(model), 'exact_expected_conversion': equality,
                'source_checkpoint_file_sha256': item['checkpoint_file_sha256']})
            check(all(equality.values()), 'head_restoration_value_mismatch')

        def load_condition(self, adapted):
            check(adapted is False, 'base_only_probe_no_adapter')
            result = super().load_condition(False)
            equality = {name: torch.equal(value.detach().view(torch.uint8),
                self._observed_saved_head[name].to(device=value.device, dtype=value.dtype).view(torch.uint8))
                for name, value in self.model.v_head.state_dict().items()}
            write_new(report/'head_after_final_cast_private.json', {'parameters': head_summary(self.model),
                'exact_expected_fp16_conversion': equality})
            check(all(equality.values()), 'head_final_cast_value_mismatch')
            write_new(report/'quantization_initialization_private.json', quantization_summary(self.model))
            return result

        def forward(self, length):
            check(length == 32, 'one_32_token_forward_only')
            with Observer(self.model, report):
                return super().forward(length)  # Original finite/range checks unchanged.
    return Engine
