import copy
from pathlib import Path
import unittest
import retained_numerics_v4_14 as audit


def event(role='attention_context', nan=1, posinf=0, neginf=0, finite=1, index=0):
    return {'sequence':index,'module':'model.layers.0.self_attn.o_proj','kind':'body_module_input',
        'tensor_role':role,'on_reward_path':True,'stats':{'elements':finite+nan+posinf+neginf,
            'finite':finite,'nan':nan,'posinf':posinf,'neginf':neginf,'all_finite':not(nan+posinf+neginf)}}


def fixture():
    return {'schema':'arabicprm-sanitized-retained-numerics-v4.14','reservations_consumed':3,
        'new_model_operations':0,'paths_and_raw_tensors_excluded':True,
        'validation':{'finite_all':False},'surrounding_events':[event()],
        'heads':{name:{'summary.weight':{'all_finite':True}} for name in ('saved','restored','final_cast')} |
            {name:{'summary.weight':True} for name in ('restore_equal','final_cast_equal')},
        'quantization':{'nonfinite_buffer_modules':0,'missing_state_count':0}}


class RetainedNumericsTests(unittest.TestCase):
    def test_actual_scope_does_not_authorize_or_choose_precision(self):
        r=audit.analyze(fixture())
        self.assertTrue(r['finiteness_check_failed']);self.assertFalse(r['execution_authorized'])
        self.assertFalse(r['earliest_causal_operation_established']);self.assertFalse(r['precision_change_selected'])

    def test_mask_negative_infinity_is_conditional_not_hidden_failure(self):
        r=event('attention_mask',nan=0,neginf=1)
        self.assertIn('possible_expected',audit.classify(r))
        self.assertIn('per_row_validity_unverified',audit.classify(r))

    def test_all_masked_rows_are_not_blanket_accepted(self):
        self.assertIn('validity_failed',audit.classify(event('attention_mask',nan=0,finite=0,neginf=2)))

    def test_positive_infinity_and_nan_are_invalid_masks(self):
        for r in (event('attention_mask'),event('attention_mask',nan=0,posinf=1)):
            self.assertEqual(audit.classify(r),'invalid_mask_values')

    def test_unknown_negative_infinity_is_never_assumed_mask(self):
        self.assertIn('unresolved',audit.classify(event('activation_or_unknown',nan=0,neginf=1)))

    def test_hidden_negative_infinity_is_invalid_even_if_mask_shape_would_match(self):
        self.assertEqual(audit.classify(event('residual_or_hidden_state',nan=0,neginf=1)), 'invalid_activation_or_reward')

    def test_nonreward_logits_do_not_replace_reward_path_evidence(self):
        self.assertEqual(audit.classify(event('lm_logits')),'nonfinite_nonreward_observation')

    def test_first_flagged_mask_does_not_hide_later_activation_nan(self):
        f=fixture();f['surrounding_events']=[event('attention_mask',nan=0,neginf=1),event(index=1)]
        self.assertEqual(audit.analyze(f)['first_meaningful_observation_in_selected_context']['sequence'],1)

    def test_head_and_quantization_issues_remain_separate_from_first_forward_boundary(self):
        f=fixture();f['heads']['final_cast']['summary.weight']['all_finite']=False
        f['heads']['restore_equal']['summary.weight']=False;f['quantization']['nonfinite_buffer_modules']=2
        r=audit.analyze(f);self.assertFalse(r['head_values_finite']);self.assertFalse(r['head_restoration_equal'])
        self.assertEqual(r['quantization_buffers_nonfinite_modules'],2)

    def test_gated_product_and_residual_have_distinct_unobserved_operations(self):
        for role,word in [('gated_mlp_product','elementwise'),('residual_or_hidden_state','residual')]:
            f=fixture();f['surrounding_events']=[event(role)]
            self.assertIn(word,' '.join(audit.analyze(f)['unobserved_operations_to_distinguish']))

    def test_invalid_counts_scope_and_duplicate_context_rejected(self):
        f=fixture();f['surrounding_events'][0]['stats']['finite']=42
        with self.assertRaises(ValueError):audit.analyze(f)
        f=fixture();f['new_model_operations']=1
        with self.assertRaises(ValueError):audit.analyze(f)
        f=fixture();f['surrounding_events']*=2
        with self.assertRaises(ValueError):audit.analyze(f)

    def test_readonly_extractor_has_no_model_process_or_write_commands(self):
        source=(Path(__file__).parents[1]/'forward_evidence_v4_14/extract_retained_forward_v4_13.ps1').read_text()
        for text in ('Set-Content','Out-File','New-Item','Remove-Item','Invoke-WebRequest','Start-Process','python.exe','torch.load','--execute'):
            self.assertNotIn(text,source)
        for name in ('forward_stages_private.json','head_restoration_private.json',
                     'head_after_final_cast_private.json','quantization_initialization_private.json'):
            self.assertIn(name,source)


if __name__=='__main__':unittest.main()
