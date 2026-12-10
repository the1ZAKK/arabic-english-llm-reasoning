"""Fifty toy records exercise accounting; never count these as research annotations."""
import copy
import hashlib
import unittest
from annotation_extension_audit_v4_11 import validate
from annotation_progress_v4_8 import PRIMARY
from native_study_v1 import digest


class ExtensionAuditTests(unittest.TestCase):
    def fixture(self):
        rows=[];selected=[];originals={};events=[];previous='0'*64
        for i in range(50):
            key='SYNTHETIC-ONLY:'+str(i);o={'tag':'novel','question':f'احسب {i}+1','equation':f'x={i}+1'}
            originals[key]=o
            source={'problem_id':key,'canonical_source_record_sha256':digest(o),
                'question_utf8_sha256':hashlib.sha256(o['question'].encode()).hexdigest(),
                'equation_utf8_sha256':hashlib.sha256(o['equation'].encode()).hexdigest(),
                'source_path':'SYNTHETIC','source_url':'https://example.invalid/fixture','json_pointer':'/'+str(i)}
            selected.append(source)
            rows.append({'problem_id':key,'trace_id':key+':ai_fixture','trace_kind':PRIMARY,
                'partition':'development_only_additional50_v4_11','source_revision':'SYNTHETIC',
                'original_source':o,**{k:v for k,v in source.items() if k!='equation_utf8_sha256'},
                'source_equation_sha256':source['equation_utf8_sha256'],
                'benchmark_eligible':False,'training_eligible':False,'automatic_accuracy_endpoint_authorized':False,
                'frozen_96_candidate_pool_member':False,'human_annotations':[],'independent_human_status':'pending',
                'annotation_origin':{'kind':'AI_generated','human_authorship_claimed':False,'source_equation_exposure':True},
                'steps':[{'index':1,'label':'correct','label_origin':'AI','text_ar':'حساب تجريبي اصطناعي فقط',
                    'mathematical_checks':[{'kind':'exact_rational_equality','expression':f'{i}+1','expected':str(i+1)}]}],
                'completion':'complete_AI_draft','uncertainties':[],
                'final_answer':{'label_origin':'AI','label':'correct','value':str(i+1),'text_ar':'جواب اصطناعي فقط'}})
        selection={'source_revision':'SYNTHETIC','selected':selected}
        selection['selection_sha256']=digest(selection)
        for i,row in enumerate(rows,1):
            row['selection_sha256']=selection['selection_sha256']
            e={'kind':'AI_annotation_recorded_v4_11','sequence':i,'previous_event_sha256':previous,
                'selection_sha256':selection['selection_sha256'],'human_annotation_created':False,
                'model_request_dispatched':False,'recorded_at':'2000-01-01T00:00:00+00:00',
                'problem_id':row['problem_id'],'trace_id':row['trace_id'],'completion':row['completion'],
                'annotation_record_sha256':digest(row)}
            e['event_sha256']=digest(e);previous=e['event_sha256'];events.append(e)
        return rows,selection,originals,events

    def test_fifty_complete_toy_records_count_ai_only(self):
        result=validate(*self.fixture())
        self.assertEqual(result['new_AI_complete_problems'],50)
        self.assertEqual(result['new_AI_step_labels'],{'correct':50,'incorrect':0,'uncertain':0})
        self.assertEqual(result['independent_human_annotations'],0)
        self.assertFalse(result['semantic_correctness_proved_by_validator'])

    def test_source_change_or_missing_case_rejected(self):
        rows,s,o,e=self.fixture();rows[0]['original_source']=dict(o[rows[0]['problem_id']],question='تغيير')
        with self.assertRaises(ValueError):validate(rows,s,o,e)
        rows,s,o,e=self.fixture()
        with self.assertRaises(ValueError):validate(rows[:-1],s,o,e)

    def test_human_promotion_and_frozen_pool_contamination_rejected(self):
        for field,value in (('human_annotations',[{'fake':True}]),('benchmark_eligible',True),
                            ('frozen_96_candidate_pool_member',True)):
            rows,s,o,e=self.fixture();rows[0][field]=value
            with self.assertRaises(ValueError):validate(rows,s,o,e)

    def test_incorrect_arithmetic_or_hidden_uncertainty_cannot_pass(self):
        rows,s,o,e=self.fixture();rows[0]['steps'][0]['mathematical_checks'][0]['expected']='999'
        with self.assertRaisesRegex(ValueError,'arithmetic'):validate(rows,s,o,e)
        rows,s,o,e=self.fixture();rows[0]['uncertainties']=['تفسير مشروط']
        with self.assertRaisesRegex(ValueError,'uncertainty'):validate(rows,s,o,e)

    def test_corrupted_or_reset_ledger_rejected(self):
        rows,s,o,e=self.fixture();e[10]['previous_event_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'ledger'):validate(rows,s,o,e)
        rows,s,o,e=self.fixture();e[3]['model_request_dispatched']=True
        with self.assertRaisesRegex(ValueError,'ledger'):validate(rows,s,o,e)

    def test_append_only_revision_preserves_original_record_identity(self):
        rows,s,o,e=self.fixture();previous=copy.deepcopy(e);old=digest(rows[0])
        rows[0]['steps'][0]['text_ar']='توضيح عربي إضافي للاختبار الاصطناعي'
        revision={**e[0],'kind':'AI_annotation_revised_v4_11','sequence':51,
            'previous_event_sha256':e[-1]['event_sha256'],'previous_annotation_record_sha256':old,
            'annotation_record_sha256':digest(rows[0])}
        revision.pop('event_sha256');revision['event_sha256']=digest(revision);e.append(revision)
        self.assertEqual(validate(rows,s,o,e)['new_AI_primary_traces'],50)
        self.assertEqual(e[:50],previous)
        e[-1]['previous_annotation_record_sha256']='0'*64
        with self.assertRaises(ValueError):validate(rows,s,o,e)


if __name__=='__main__':unittest.main()
