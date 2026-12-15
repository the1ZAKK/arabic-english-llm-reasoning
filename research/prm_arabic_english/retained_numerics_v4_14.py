"""Offline interpretation of SANITIZED observations, never a model runner.

A first observed module input does not identify the unobserved operation that
created it. Role evidence is mandatory before treating -Inf as a mask sentinel.
"""
import math

ACTIVATIONS = {'attention_context', 'gated_mlp_product', 'residual_or_hidden_state',
    'gate_projection', 'hidden_activation', 'query_projection', 'key_projection',
    'value_projection', 'rotary_encoding', 'module_activation_output',
    'final_hidden_state', 'head_input', 'head_input_after_cast', 'head_linear_output',
    'value_head_output', 'reward_probabilities', 'raw_values_returned'}


def require(ok, code):
    if not ok: raise ValueError(code)


def classify(row):
    role = row['tensor_role']; s = row['stats']
    keys = ('elements', 'finite', 'nan', 'posinf', 'neginf')
    require(all(type(s[k]) is int and s[k] >= 0 for k in keys), 'invalid_counts')
    require(sum(s[k] for k in keys[1:]) == s['elements'] and
        type(s['all_finite']) is bool and s['all_finite'] == (s['finite'] == s['elements']), 'inconsistent_counts')
    if s['all_finite']: return 'finite'
    if role == 'attention_mask':
        if s['nan'] or s['posinf']: return 'invalid_mask_values'
        if not s['finite']: return 'all_mask_entries_negative_infinity_row_validity_failed'
        return 'possible_expected_mask_sentinel_per_row_validity_unverified'
    if role == 'lm_logits' or row.get('on_reward_path') is False: return 'nonfinite_nonreward_observation'
    if role in ACTIVATIONS: return 'invalid_activation_or_reward'
    return 'nonfinite_role_unresolved_never_assume_mask'


def analyze(summary):
    require(summary['schema'] == 'arabicprm-sanitized-retained-numerics-v4.14' and
        summary['reservations_consumed'] == 3 and summary['new_model_operations'] == 0 and
        summary['paths_and_raw_tensors_excluded'] is True, 'wrong_retained_scope')
    rows = summary['surrounding_events']; require(len(rows) <= 64, 'too_many_context_rows')
    require([r['sequence'] for r in rows] == sorted({r['sequence'] for r in rows}), 'context_order_changed')
    classified = [{k:r[k] for k in ('sequence', 'module', 'kind', 'tensor_role')} |
        {'classification': classify(r)} for r in rows]
    first = next((r for r in classified if r['classification'] in
        ('invalid_activation_or_reward', 'invalid_mask_values',
         'all_mask_entries_negative_infinity_row_validity_failed', 'nonfinite_role_unresolved_never_assume_mask')), None)
    heads = summary['heads']
    head_finite = all(s['all_finite'] is True for name in ('saved','restored','final_cast') for s in heads[name].values())
    head_equal = all(v is True for name in ('restore_equal','final_cast_equal') for v in heads[name].values())
    quant = summary['quantization']
    require(type(quant['nonfinite_buffer_modules']) is int and type(quant['missing_state_count']) is int,
        'invalid_quantization_counts')
    boundary = first['tensor_role'] if first else None
    alternatives = {
        'attention_context': ['rotary query/key values', 'QK matmul and scaling',
            'mask row validity', 'softmax', 'weighted-value matmul'],
        'gated_mlp_product': ['SiLU gate and up projection', 'elementwise gated product before down projection'],
        'residual_or_hidden_state': ['preceding attention/MLP result', 'unobserved residual addition'],
        'head_input_after_cast': ['exact hidden-to-head dtype conversion'],
        'head_linear_output': ['saved/cast head', 'linear dot product and cancellation'],
    }.get(boundary, ['role and immediately preceding observed boundary'])
    return {'schema':'arabicprm-offline-retained-interpretation-v4.14',
        'finiteness_check_failed': summary['validation']['finite_all'] is False,
        'first_meaningful_observation_in_selected_context': first,
        'earliest_causal_operation_established': False,
        'head_values_finite':head_finite,'head_restoration_equal':head_equal,
        'quantization_buffers_nonfinite_modules':quant['nonfinite_buffer_modules'],
        'quantization_state_missing_modules':quant['missing_state_count'],
        'unobserved_operations_to_distinguish':alternatives, 'classified_context':classified,
        'precision_change_selected':False,'execution_authorized':False,
        'limitations':['Selected module boundaries are observations, not kernel traces.',
            'A finite range maximum does not prove that large elements coincide in a product.',
            'Finite quantization metadata does not prove valid packed weights or CUDA arithmetic.',
            'v4.13 leaf hooks did not record an explicit attention-mask role.']}
