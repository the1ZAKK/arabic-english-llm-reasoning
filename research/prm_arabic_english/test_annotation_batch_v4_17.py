"""Selection only: no real annotation, model operation or human decision."""
import copy
import unittest
import annotation_batch_v4_17 as s


def row(i,bucket='explicit_arithmetic'):
    return dict(problem_id=f'SYNTHETIC:{i}',source_tag='novel',partition_proposal_not_locked='development_proposal',
        template_component_id=f'C:{i}',equation_template_id=f'T:{i}',known_exact_project_overlap=False,
        topic_signals_not_human_labels=[bucket],**{f:f+str(i) for f in s.EXACT})


class SelectionTests(unittest.TestCase):
    def test_prior_duplicate_origin_overlap_and_future_components_are_excluded(self):
        rows=[row(i) for i in range(10)]
        rows[2]['punctuation_normalized_sha256']=rows[0]['punctuation_normalized_sha256']
        rows[3]['source_tag']='translated';rows[4]['normalized_problem_sha256']=rows[3]['normalized_problem_sha256']
        rows[5]['partition_proposal_not_locked']='test_candidate_proposal';rows[6]['template_component_id']=rows[5]['template_component_id']
        rows[7]['known_exact_project_overlap']=True
        selected,a=s.select(rows,{'SYNTHETIC:0'},1000)
        self.assertEqual({r['problem_id'] for r in selected},{'SYNTHETIC:1','SYNTHETIC:8','SYNTHETIC:9'})
        self.assertEqual(a['shortfall'],997);self.assertEqual(sum(a['exclusions'].values())+a['available_after_exclusions'],10)

    def test_deterministic_coverage_without_answer_success_filter(self):
        rows=[row(i,s.panel.BUCKETS[i%5]) for i in range(100)]
        for i,r in enumerate(rows):r['qc_status']='rejected' if i%2 else 'needs_review'
        before=copy.deepcopy(rows);a,summary=s.select(rows,set(),50);b,_=s.select(list(reversed(rows)),set(),50)
        self.assertEqual(a,b);self.assertEqual(rows,before);self.assertEqual(set(summary['selected_buckets'].values()),{10})
        self.assertTrue(any(r['qc_status']=='rejected' for r in a))

    def test_shortfall_does_not_borrow_or_replace(self):
        selected,a=s.select([row(1),row(2)],set());self.assertEqual(len(selected),2);self.assertEqual(a['shortfall'],998)
        with self.assertRaises(ValueError):s.select([row(1),row(1)],set())
        with self.assertRaises(ValueError):s.select([row(1)],set(),1001)


if __name__=='__main__':unittest.main()
