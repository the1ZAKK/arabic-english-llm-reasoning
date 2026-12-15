"""Synthetic observations only; never count fixture accuracies as research results."""
import json
import unittest
from copy import deepcopy
import armath_handoff_v4_16 as h
import test_armath_development_v4_1 as fixtures


class HandoffTests(unittest.TestCase):
    def test_exact_roster_prefixes_limits_and_inactive_contingency(self):
        d=h.document();ops=h.frozen.operations()
        self.assertEqual(d['operation_roster_sha256'],h.frozen.digest(ops))
        self.assertEqual(sum(o['phase']=='generation' for o in ops),96);self.assertEqual(sum(o['phase']=='scoring' for o in ops),240)
        self.assertEqual(d['limits'],h.frozen.LIMITS);self.assertEqual(d['technical_reference_keys'],11)
        self.assertEqual(sum(d['score_cell_groups'].values()),240)
        for pid,prefixes in d['candidate_prefixes'].items():
            for k in (1,2,4,8):self.assertEqual(prefixes[str(k)],prefixes['8'][:k])
        self.assertFalse(d['approval']);self.assertFalse(d['active_budget_created'])
        self.assertFalse(d['legacy_backend_compatible_with_selected_checkpoints'])
        self.assertFalse(d['annotation_drafts_allowed_as_generated_candidates'])

    def test_zero_observations_never_become_accuracy_or_scoring_runs(self):
        r=h.replay();self.assertEqual(r['generated_candidates'],0);self.assertEqual(r['authenticated_completed_PRM_runs'],0)
        self.assertEqual(r['canonical_arabic_scores'],{'base_nf4':0,'adapter_nf4':0})
        for table in r['k_tables'].values():
            self.assertIsNone(table['oracle']['accuracy']);self.assertIsNone(table['uniform_random_expectation'])
            self.assertTrue(all(v['accuracy'] is None for v in table['selectors'].values()))
            self.assertTrue(all(v is None for v in table['paired_development_differences'].values()))

    def observations(self,scored=False):
        p=h.frozen.refs.proposal();doc=h.frozen.policy.empty_observations(p)
        keys={r['problem_id']:r['automatic_endpoint_key'] for r in h.frozen.refs.verified()['rows']}
        if scored:doc['conditions']=fixtures.synthetic_conditions()
        for row in doc['rows']:
            pid,position=row['candidate_id'].rsplit(':c',1);case=next(c for c in p['cases'] if c['problem_id']==pid)
            raw=fixtures.synthetic_raw((keys[pid] or '0') if int(position)==0 else '987654321')
            row.update(status='generated',raw_response=raw,response_sha256=h.frozen.legacy.sha(raw.encode()))
            if scored:
                row['input_item']=fixtures.token_fixture(case,row['candidate_id'],raw)
                count=len(row['input_item']['reward_positions'])
                row['rewards']={role:{'status':'scored','scores':[.9 if int(position)==0 else .1]*count} for role in h.frozen.policy.ROLES}
        return doc

    def test_synthetic_non_prm_baselines_available_before_scores_without_pretending_prm_results(self):
        r=h.replay(self.observations());self.assertEqual(r['generated_candidates'],96)
        t=r['k_tables']['8'];self.assertEqual(t['selectors']['first']['successes'],11)
        self.assertEqual(t['selectors']['first']['problems'],11);self.assertEqual(t['selectors']['answer_majority']['successes'],0)
        self.assertEqual(t['uniform_random_expectation'],1/8);self.assertEqual(t['oracle']['successes'],11)
        for role in h.frozen.policy.ROLES:
            self.assertIsNone(t['selectors'][role]['accuracy']);self.assertIn('fallback',t['selectors'][role]['measurement_status'])
        self.assertTrue(all(x is None for x in t['paired_development_differences'].values()))

    def test_synthetic_paired_scoring_seals_and_deltas_use_identical_pools(self):
        doc=self.observations(scored=True);r=h.replay(doc);self.assertEqual(r['canonical_arabic_scores'],{'base_nf4':96,'adapter_nf4':96})
        for t in r['k_tables'].values():
            self.assertEqual(t['selectors']['base_nf4']['accuracy'],1)
            self.assertEqual(t['paired_development_differences']['adapter_nf4_minus_base_nf4'],0)
        self.assertEqual(r['k_tables']['8']['paired_development_differences']['base_nf4_minus_answer_majority'],1)
        changed=deepcopy(doc);changed['conditions']['adapter_nf4']['compute_dtype']='bfloat16'
        with self.assertRaises(ValueError):h.replay(changed)

    def test_missing_candidate_and_changed_identity_cannot_be_replaced(self):
        doc=self.observations();doc['rows'].pop()
        with self.assertRaises(ValueError):h.replay(doc)
        doc=self.observations();doc['rows'][0]['response_sha256']='0'*64
        with self.assertRaises(ValueError):h.replay(doc)


if __name__=='__main__':unittest.main()
