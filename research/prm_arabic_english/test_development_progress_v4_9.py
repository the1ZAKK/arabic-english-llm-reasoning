"""Synthetic-only annotation revisions and fixed candidate measurements."""
import copy
import unittest

import development_progress_v4_9 as p
import test_annotation_progress_v4_8 as old_annotations
import test_armath_development_v4_1 as fixtures


class ProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.DevelopmentTests.setUpClass()
        cls.fixture=fixtures.DevelopmentTests()
        cls.keys={r['problem_id']:r['automatic_endpoint_key'] for r in p.refs.verified()['rows']}

    def generated(self,scored=False):
        doc=self.fixture.observations()
        for j,case in enumerate(self.fixture.scope['cases']):
            answer=self.keys[case['problem_id']] or '60'
            for i in range(8):
                r=self.fixture.generated(doc,j,i,'99999999' if i==0 else answer,score=.2 if scored else None)
                if scored:
                    size=len(r['input_item']['reward_positions'])
                    r['rewards']['base_nf4']['scores']=[.9 if i==0 else .1]*size
                    r['rewards']['adapter_nf4']['scores']=[.9 if i==1 else .1]*size
        return doc

    def test_absent_observations_remain_missing_for_all_six_selectors_and_Ks(self):
        r=p.fixed_pool_results()
        self.assertEqual(r['completed_recorded_generations'],0)
        self.assertEqual(r['authenticated_PRM_scoring_runs'],0)
        self.assertEqual(r['missing_generation_slots'],96)
        self.assertEqual(r['missing_scoring_cells'],240)
        for k in r['K'].values():
            s=k['arabic_protocol_success']['selectors']
            self.assertEqual(len(s),6)
            self.assertTrue(all(x['accuracy'] is None for x in s.values()))

    def test_actual_shaped_synthetic_pool_enables_non_PRM_baselines_without_scores(self):
        r=p.fixed_pool_results(self.generated())
        self.assertEqual(r['completed_recorded_generations'],96)
        self.assertEqual(r['recorded_canonical_scoring_cells'],0)
        self.assertIsNone(r['authenticated_generation_runs'])  # JSON is not a ledger/process witness.
        for k,majority,random in [(1,0,0),(2,0,.5),(4,1,.75),(8,1,.875)]:
            s=r['K'][str(k)]['arabic_protocol_success']['selectors']
            self.assertEqual(s['first']['accuracy'],0)
            self.assertEqual(s['answer_majority']['accuracy'],majority)
            self.assertEqual(s['uniform_random_expectation']['accuracy'],random)
            self.assertEqual(s['oracle_available']['accuracy'],int(k>1))
            self.assertIsNone(s['base_nf4']['accuracy'])
            self.assertIsNone(s['adapter_nf4']['accuracy'])

    def test_missing_scores_never_masquerade_as_PRM_guidance(self):
        r=p.fixed_pool_results(self.generated())['K']['8']['arabic_protocol_success']
        self.assertIsNone(r['selectors']['base_nf4']['accuracy'])
        self.assertEqual(r['fallback_cases_in_terminal_pool_replay']['base_nf4'],11)
        self.assertEqual(r['fallback_policy_outcomes_not_PRM_guided']['base_nf4']['accuracy'],0)
        self.assertIsNone(r['differences']['adapter_nf4_minus_base_nf4'])

    def test_matched_synthetic_scores_produce_paired_development_differences(self):
        r=p.fixed_pool_results(self.generated(scored=True))
        self.assertEqual(r['recorded_canonical_scoring_cells'],192)
        self.assertIsNone(r['total_240_scoring_cells_authenticated'])
        self.assertFalse(r['additional_48_diagnostic_cells_supplied'])
        s=r['K']['8']['arabic_protocol_success']
        self.assertEqual(s['selectors']['adapter_nf4']['successes'],11)
        self.assertEqual(s['selectors']['base_nf4']['successes'],0)
        self.assertEqual(s['differences']['adapter_nf4_minus_base_nf4'],1)
        self.assertEqual(s['differences']['adapter_nf4_minus_answer_majority'],0)
        self.assertIsNone(r['authenticated_PRM_scoring_runs'])

    def test_partial_prefix_keeps_first_observed_but_does_not_finalize_other_selectors(self):
        doc=self.fixture.observations();self.fixture.generated(doc,case_index=2,position=0,answer='76')
        r=p.fixed_pool_results(doc)
        one=r['K']['1']['arabic_protocol_success']['selectors']
        two=r['K']['2']['arabic_protocol_success']['selectors']
        self.assertEqual(one['first']['successes'],1)
        self.assertIsNone(one['first']['accuracy'])
        self.assertEqual(two['answer_majority']['unresolved'],11)
        self.assertEqual(two['oracle_available']['successes'],1)

    def test_annotation_and_scope_substitutions_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'AI annotations'):
            p.fixed_pool_results({'kind':'AI_original_Arabic_solution_draft'})
        doc=self.fixture.observations();doc['rows'].append(copy.deepcopy(doc['rows'][0]))
        with self.assertRaises(ValueError):p.fixed_pool_results(doc)
        doc=self.generated(scored=True);doc['conditions']['adapter_nf4']['compute_dtype']='float32'
        with self.assertRaises(ValueError):p.fixed_pool_results(doc)

    def test_AI_revision_requires_parent_hash_and_retains_human_zero(self):
        before,sources=old_annotations.fixture()
        before[0]['steps'][0]['label']='uncertain';before[0]['final_answer']['label']='uncertain'
        before[0]['uncertainties']=['SYNTHETIC ambiguous reading'];before[0]['completion']='partial_uncertain_AI_draft'
        after=copy.deepcopy(before)
        after[0]['steps'][0]['label']='correct';after[0]['final_answer']['label']='correct'
        after[0]['completion']='complete_AI_draft';after[0]['uncertainties']=[]
        with self.assertRaisesRegex(ValueError,'original identity hash'):p.annotation_delta(before,after,sources)
        after[0]['revision_origin']={'previous_trace_sha256':p.digest(before[0])}
        result=p.annotation_delta(before,after,sources)
        self.assertEqual(result['complete_problem_delta'],1)
        self.assertEqual(result['step_label_delta']['uncertain'],-1)
        self.assertEqual(result['human_annotations_created'],0)
        self.assertEqual(len(result['changed_primary_traces']),1)

    def test_revision_cannot_change_frozen_question_text(self):
        before,sources=old_annotations.fixture();after=copy.deepcopy(before)
        after[0]['original_source']['question']+=' CHANGED'
        with self.assertRaises(ValueError):p.annotation_delta(before,after,sources)


if __name__=='__main__':unittest.main()
