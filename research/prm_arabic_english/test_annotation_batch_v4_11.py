"""Selection tests use source-free toy metadata, never new model outputs."""
import copy
from collections import Counter
import unittest
import annotation_batch_v4_11 as batch


class SelectionTests(unittest.TestCase):
    def fixture(self):
        rows=[]
        for bucket in batch.panel.BUCKETS:
            for i in range(36):
                key=f'{bucket}:{i}'
                rows.append({'problem_id':key,'source_tag':'novel',
                    'partition_proposal_not_locked':'development_proposal',
                    'known_exact_project_overlap':False,'punctuation_normalized_sha256':key,
                    'equation_template_id':key,'template_component_id':bucket,
                    'topic_signals_not_human_labels':[bucket]})
        old={r['problem_id'] for r in rows if int(r['problem_id'].rsplit(':',1)[1])<20}
        return rows,old

    def test_fifty_unique_new_ids_deterministic_balanced_no_input_edits_or_quality_filter(self):
        rows,old=self.fixture();before=copy.deepcopy(rows)
        for r in rows:r['qc_status']='unresolved difficult synthetic metadata'
        frozen=copy.deepcopy(rows);out=batch.select(rows,old)
        self.assertEqual(len(out),50);self.assertEqual(len({r['problem_id'] for r in out}),50)
        self.assertFalse(old & {r['problem_id'] for r in out})
        self.assertEqual(Counter(batch.panel.bucket(r) for r in out),{b:10 for b in batch.panel.BUCKETS})
        self.assertEqual(out,batch.select(list(reversed(rows)),old));self.assertEqual(rows,frozen)

    def test_translated_heldout_and_duplicates_cannot_fill_insufficient_quota(self):
        for field,value in (('source_tag','translated'),('partition_proposal_not_locked','test_candidate_proposal'),
                            ('known_exact_project_overlap',True)):
            rows,old=self.fixture()
            for r in rows:
                if r['problem_id'].startswith('geometry:') and r['problem_id'] not in old:r[field]=value
            with self.assertRaises(ValueError):batch.select(rows,old)
        rows,old=self.fixture()
        for r in rows:
            if r['problem_id'].startswith('geometry:'):r['punctuation_normalized_sha256']='same-geometry'
        with self.assertRaises(ValueError):batch.select(rows,old)


if __name__=='__main__':unittest.main()
