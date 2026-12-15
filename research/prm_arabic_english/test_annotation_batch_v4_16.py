"""Versioned cohort exclusion without changing the original selector or sources."""
from collections import Counter
import unittest
import annotation_batch_v4_16 as batch
import annotation_batch_v4_11 as old


class SelectionTests(unittest.TestCase):
    def rows(self):
        return [{'problem_id':str(i),'source_tag':'novel','partition_proposal_not_locked':'development_proposal',
            'known_exact_project_overlap':False,'punctuation_normalized_sha256':str(i),
            'equation_template_id':str(i),'template_component_id':str(i),
            'topic_signals_not_human_labels':[batch.panel.BUCKETS[i%5]]} for i in range(450)]

    def test_fixed_fifty_preserve_prior155_and_old_globals(self):
        rows=self.rows();prior={str(i) for i in range(155)};seed=old.SEED
        selected=batch.select(rows,prior)
        self.assertEqual(len(selected),50)
        self.assertFalse(prior & {r['problem_id'] for r in selected})
        self.assertEqual(set(Counter(batch.panel.bucket(r) for r in selected).values()),{10})
        self.assertEqual(selected,batch.select(list(reversed(rows)),prior));self.assertEqual(old.SEED,seed)

    def test_no_test_components_translations_overlap_or_folded_duplicates(self):
        rows=self.rows();prior={str(i) for i in range(155)}
        rows[155]['source_tag']='translated';rows[156]['known_exact_project_overlap']=True
        rows[157]['partition_proposal_not_locked']='test_candidate_proposal'
        rows[158]['template_component_id']=rows[157]['template_component_id']
        rows[159]['punctuation_normalized_sha256']=rows[0]['punctuation_normalized_sha256']
        chosen={r['problem_id'] for r in batch.select(rows,prior)}
        self.assertFalse(chosen & {str(i) for i in range(155,160)})

    def test_missing_prior_and_insufficient_coverage_stop_without_borrowing(self):
        with self.assertRaises(ValueError):batch.select(self.rows(),{str(i) for i in range(154)})
        rows=self.rows()
        for r in rows[155:]:r['partition_proposal_not_locked']='test_candidate_proposal'
        with self.assertRaises(ValueError):batch.select(rows,{str(i) for i in range(155)})


if __name__=='__main__':unittest.main()
