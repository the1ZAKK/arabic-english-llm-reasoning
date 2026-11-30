"""Synthetic annotation fixtures and read-only frozen selector replay. No models."""
import copy
import hashlib
import unittest

import annotation_progress_v4_8 as progress


def fixture():
    sources=[]; rows=[]
    for i in range(100):
        key='ARMATH:SYNTHETIC:fold0:'+str(i).zfill(4)
        original={'question':'أوجد ناتج 2+3','equation':'x=2+3','segmented':'2 + 3','tag':'novel'}
        source={'problem_id':key,'source_revision':'SYNTHETIC','source_url':'https://example.invalid/fixture/'+str(i),
            'source_path':'SYNTHETIC.json','json_pointer':'/'+str(i),'original':original,
            'canonical_source_record_sha256':progress.digest(original),
            'question_utf8_sha256':hashlib.sha256(original['question'].encode()).hexdigest(),
            'equation_utf8_sha256':hashlib.sha256(original['equation'].encode()).hexdigest()}
        row={'problem_id':key,'trace_id':key+':ai_fixture','trace_kind':progress.PRIMARY,
            'original_source':copy.deepcopy(original),'partition':'development_only_existing_100_panel',
            'benchmark_eligible':False,'training_eligible':False,'automatic_accuracy_endpoint_authorized':False,
            'frozen_96_candidate_pool_member':False,'annotation_origin':{'kind':'AI_generated',
                'source_equation_exposure':True,'human_authorship_claimed':False},'human_annotations':[],
            'independent_human_status':'pending','steps':[{'index':1,'text_ar':'نحسب 2+3=5',
                'label':'correct','label_origin':'AI','mathematical_checks':[{'kind':'exact_rational_equality',
                    'expression':'2+3','expected':'5'}]}],
            'final_answer':{'text_ar':'الجواب خمسة','label':'correct','label_origin':'AI','value':'5'},
            'completion':'complete_AI_draft','uncertainties':[]}
        for k in ('source_revision','source_url','source_path','json_pointer','canonical_source_record_sha256',
                  'question_utf8_sha256'):row[k]=source[k]
        row['source_equation_sha256']=source['equation_utf8_sha256']
        sources.append(source);rows.append(row)
    return rows,sources


class AnnotationProgressTests(unittest.TestCase):
    def test_counts_AI_work_separately_without_human_or_training_promotion(self):
        rows,sources=fixture(); result=progress.annotation_audit(rows,sources)
        self.assertEqual(result['AI_complete_primary_problems'],100)
        self.assertEqual(result['AI_labeled_steps'],100)
        self.assertEqual(result['AI_step_labels'],{'correct':100,'incorrect':0,'uncertain':0})
        self.assertEqual(result['independent_human_completed_problems'],0)
        self.assertEqual(result['independent_human_unfinished_problems'],100)
        self.assertFalse(result['training_or_benchmark_eligibility_granted'])

    def test_uncertain_AI_solution_remains_unfinished(self):
        rows,sources=fixture();rows[0]['steps'][0]['label']='uncertain'
        rows[0]['final_answer']['label']='uncertain';rows[0]['uncertainties']=['SYNTHETIC ambiguity']
        rows[0]['completion']='partial_uncertain_AI_draft'
        r=progress.annotation_audit(rows,sources)
        self.assertEqual(r['AI_complete_primary_problems'],99)
        self.assertEqual(r['AI_unfinished_primary_problems'],1)
        rows[0]['completion']='complete_AI_draft'
        with self.assertRaisesRegex(ValueError,'Uncertainty'):progress.annotation_audit(rows,sources)

    def test_translated_origin_and_changed_frozen_source_are_rejected(self):
        for field in ('question','equation'):
            rows,sources=fixture();rows[0]['original_source'][field]+=' CHANGED'
            with self.assertRaisesRegex(ValueError,'source provenance'):progress.annotation_audit(rows,sources)
        rows,sources=fixture();sources[0]['original']['tag']='translated'
        with self.assertRaisesRegex(ValueError,'Translated'):progress.annotation_audit(rows,sources)

    def test_missing_duplicate_or_unbound_trace_is_rejected(self):
        rows,sources=fixture()
        with self.assertRaisesRegex(ValueError,'100 original'):progress.annotation_audit(rows[:-1],sources)
        with self.assertRaisesRegex(ValueError,'Duplicate'):progress.annotation_audit(rows+[rows[0]],sources)
        rows[0]['trace_id']='WRONG:ai_fixture'
        with self.assertRaisesRegex(ValueError,'source-unbound'):progress.annotation_audit(rows,sources)

    def test_invented_human_evidence_or_export_eligibility_is_rejected(self):
        for field in ('benchmark_eligible','training_eligible','automatic_accuracy_endpoint_authorized',
                      'frozen_96_candidate_pool_member'):
            rows,sources=fixture();rows[0][field]=True
            with self.assertRaises(ValueError):progress.annotation_audit(rows,sources)
        rows,sources=fixture();rows[0]['human_annotations']=[{'judgment':'invented'}]
        with self.assertRaisesRegex(ValueError,'fabricated human'):progress.annotation_audit(rows,sources)
        rows,sources=fixture();rows[0]['steps'][0]['label_origin']='human'
        with self.assertRaisesRegex(ValueError,'label origin'):progress.annotation_audit(rows,sources)

    def test_wrong_local_arithmetic_is_rejected_without_silently_fixing_it(self):
        rows,sources=fixture();rows[0]['steps'][0]['mathematical_checks'][0]['expected']='6'
        before=copy.deepcopy(rows)
        with self.assertRaisesRegex(ValueError,'arithmetic check failed'):progress.annotation_audit(rows,sources)
        self.assertEqual(rows,before)

    def test_unknown_or_pseudo_human_negative_controls_are_rejected(self):
        rows,sources=fixture();bad=copy.deepcopy(rows[0]);bad['trace_id']+='-negative'
        bad['trace_kind']=progress.NEGATIVE
        with self.assertRaisesRegex(ValueError,'known source-equation'):progress.annotation_audit(rows+[bad],sources)

    def test_all_selectors_and_Ks_report_unobserved_accuracy_as_missing(self):
        result=progress.frozen_evaluation_status()
        self.assertEqual(result['observed_generated_candidates'],0)
        self.assertEqual(result['observed_scored_cells'],0)
        self.assertEqual((result['generation_slots'],result['scoring_cells']),(96,240))
        self.assertEqual(result['technical_reference_cases'],11)
        self.assertEqual(len(result['baseline_rows']),24)
        self.assertEqual({r['K'] for r in result['baseline_rows']},{1,2,4,8})
        self.assertTrue(all(r['accuracy'] is None and r['correct'] is None and
            r['observed_reference_outcomes']==0 and r['missing_reference_outcomes']==11
            for r in result['baseline_rows']))
        self.assertFalse(result['provisional_selector_positions_are_results'])
        self.assertEqual(result['executed_fallback_selections'],0)


if __name__=='__main__':unittest.main()
