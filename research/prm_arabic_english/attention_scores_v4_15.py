"""Exact-source, in-memory Qwen2 eager score projection; never edits packages.

Only QK score/scaling/mask arithmetic is promoted to FP32. RoPE, NF4 compute,
probability cast/dropout, value matmul and output dtype retain pinned behavior.
Minimum-finite additive-mask sentinels become -Inf to retain blocking after
promotion. This is mask semantics, never activation/reward sanitization.
No Torch import or model operation occurs merely by importing this module.
"""
import ast
import copy
import hashlib
import inspect
from pathlib import Path

QWEN_SHA256 = '08742a7c82a8713bc22f632f01c97b7eca3ef0e947180e7d6c9beec4897c4ff8'
SPEC = 'qwen2-eager-fp32-scores-mask-sentinels-v4.15'
SCORE = 'attn_weights = torch.matmul(query, key_states.transpose(2, 3)) * scaling'
MASK = 'causal_mask = attention_mask[:, :, :, :key_states.shape[-2]]'


def check(ok, code):
    if not ok: raise ValueError(code)


def same(a, b): return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)


def projected_tree(raw, *, instrument=False):
    check(hashlib.sha256(raw).hexdigest() == QWEN_SHA256, 'qwen2_attention_source_mismatch')
    tree = ast.parse(raw)
    original = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'eager_attention_forward')
    node = copy.deepcopy(original)
    score = ast.parse(SCORE).body[0]; mask = ast.parse(MASK).body[0]
    indices = [i for i, n in enumerate(node.body) if same(n, score)]
    check(len(indices) == 1, 'qwen2_score_assignment_changed')
    node.body[indices[0]] = ast.parse('''
with torch.autocast(device_type=query.device.type, enabled=False):
    attn_weights = torch.matmul(query.float(), key_states.float().transpose(2, 3))
    attn_weights = attn_weights * scaling
''').body[0]
    branches = [n for n in node.body if isinstance(n, ast.If) and any(same(s, mask) for s in n.body)]
    check(len(branches) == 1 and same(branches[0].body[0], mask), 'qwen2_mask_assignment_changed')
    branches[0].body[0:1] = ast.parse('''
causal_mask = attention_mask[:, :, :, :key_states.shape[-2]].to(torch.float32)
if attention_mask.is_floating_point():
    causal_mask = causal_mask.masked_fill(causal_mask == torch.finfo(attention_mask.dtype).min, float('-inf'))
''').body
    if instrument:
        prefix = ast.parse('''
__ap_record(module, 'query_post_rope', query)
__ap_record(module, 'key_post_rope', key)
__ap_record(module, 'value', value)
if attention_mask is not None:
    __ap_record(module, 'additive_mask', attention_mask)
''').body
        body = []
        for statement in node.body:
            body.append(statement)
            if isinstance(statement, ast.With):
                statement.body.insert(1, ast.parse("__ap_record(module, 'fp32_unscaled_scores', attn_weights)").body[0])
                body += ast.parse("__ap_record(module, 'fp32_scaled_scores_before_mask', attn_weights)").body
            elif isinstance(statement, ast.If):
                body += ast.parse("__ap_record(module, 'scores_after_mask', attn_weights)").body
            elif isinstance(statement, ast.Assign):
                value = ast.unparse(statement.value)
                if 'functional.softmax' in value:
                    body += ast.parse("__ap_record(module, 'probabilities_after_original_cast', attn_weights)").body
                elif value == 'torch.matmul(attn_weights, value_states)':
                    body += ast.parse("__ap_record(module, 'attention_context', attn_output)").body
        node.body = prefix + body
    return original, ast.fix_missing_locations(node)


def bind(module, recorder=None):
    """Build the two-statement projection from the approved installed bytes."""
    raw = module.__loader__.get_data(module.__file__)
    _, node = projected_tree(raw, instrument=recorder is not None)
    namespace = dict(module.__dict__)
    namespace['__ap_attention_spec'] = SPEC
    if recorder is not None: namespace['__ap_record'] = recorder
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<arabicprm-attention-scores-v4.15>', 'exec'), namespace)
    return namespace['eager_attention_forward']


class Projection:
    """One worker-scoped implementation for BOTH base and adapted conditions.

    All layers use the same function. There is no condition-specific branch.
    The old global is restored even when frozen reward validation raises.
    """
    def __init__(self, report=None):
        self.report = Path(report) if report else None
        self.module = None; self.original = None; self.repaired = None; self.events = []; self.masks = {}

    def observe(self, module, role, tensor):
        from forward_diagnostics_v4_13 import tensor_summary
        check(len(self.events) < 1024, 'attention_diagnostic_event_limit')
        row = {'sequence': len(self.events), 'layer_index': int(module.layer_idx),
               'tensor_role': role, **tensor_summary(tensor)}
        if role == 'additive_mask': self.masks[module.layer_idx] = tensor.detach()
        if role == 'probabilities_after_original_cast' and module.layer_idx in self.masks:
            import torch
            mask = self.masks.pop(module.layer_idx)[..., :tensor.shape[-1]]
            blocked = torch.isneginf(mask) | (mask == torch.finfo(mask.dtype).min)
            row['nonzero_probabilities_at_blocked_positions'] = int(((tensor != 0) & blocked).sum().item())
            row['fully_blocked_query_rows_in_mask'] = int(blocked.all(dim=-1).sum().item())
        self.events.append(row)

    def __enter__(self):
        import transformers
        from transformers.models.qwen2 import modeling_qwen2 as module
        check(transformers.__version__ == '4.57.3', 'pinned_transformers_required')
        check(module.eager_attention_forward.__code__.co_filename == module.__file__ and
              inspect.unwrap(module.Qwen2Attention.forward).__globals__['eager_attention_forward'] is module.eager_attention_forward,
              'original_qwen2_eager_required')
        self.module = module; self.original = module.eager_attention_forward
        self.repaired = bind(module, self.observe if self.report else None)
        module.eager_attention_forward = self.repaired
        return self

    def __exit__(self, *exc):
        check(self.module.eager_attention_forward is self.repaired, 'attention_projection_replaced_during_probe')
        self.module.eager_attention_forward = self.original
        self.masks.clear()
        if self.report:
            from forward_diagnostics_v4_13 import write_new
            write_new(self.report/'attention_arithmetic_private.json', {
                'schema': 'arabicprm-attention-arithmetic-private-v4.15', 'spec': SPEC,
                'approved_installed_source_sha256': QWEN_SHA256, 'events': self.events,
                'score_arithmetic': 'float32_autocast_disabled', 'probability_cast': 'original_query_dtype',
                'mask_minimum_finite_sentinels': 'negative_infinity',
                'rope_changed': False, 'nf4_compute_changed': False, 'head_changed': False,
                'clipping_or_nan_replacement': False, 'checkpoints_modified': False})
        return False


def engine_class(parent, report, tokenizer):
    """Reuse strict loading/head diagnostics and the exact frozen forward guard.

    Correct the NEW observation document's arithmetic disclosure at creation;
    never edit an older record or the inherited observer source.
    """
    import forward_diagnostics_v4_13 as diagnostics
    observed = diagnostics.engine_class(parent, report, tokenizer)

    class Observer(diagnostics.Observer):
        def document(self):
            value = super().document()
            value.update(weights_or_precision_changed=True, checkpoint_weights_changed=False,
                         attention_score_arithmetic_changed=True, attention_policy=SPEC,
                         head_or_nf4_precision_changed=False)
            return value

    class Engine(observed):
        def forward(self, length):
            from transformers.models.qwen2 import modeling_qwen2
            check(length == 32, 'one_32_token_forward_only')
            function = modeling_qwen2.eager_attention_forward
            check(function.__code__.co_filename == '<arabicprm-attention-scores-v4.15>' and
                  function.__globals__.get('__ap_attention_spec') == SPEC, 'exact_attention_projection_required')
            with Observer(self.model, report):
                return parent.forward(self, length)  # Frozen finite/range guard unchanged.
    return Engine
