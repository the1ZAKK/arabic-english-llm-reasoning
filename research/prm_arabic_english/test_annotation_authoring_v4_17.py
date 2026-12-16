"""Synthetic annotation I/O only; these fixtures are not research observations."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
import annotation_authoring_v4_17 as a


def fixture():
    original={'question':'أوجد ناتج2+3؟','equation':'x=2','tag':'novel'}
    source={'problem_id':'SYNTHETIC:1','dispatch_index':1,'batch':1,'source_path':'fixture','source_url':'https://example.invalid',
        'json_pointer':'/0','canonical_source_record_sha256':a.digest(original),
        'question_utf8_sha256':hashlib.sha256(original['question'].encode()).hexdigest(),
        'equation_utf8_sha256':hashlib.sha256(original['equation'].encode()).hexdigest()}
    selection={'source_revision':'SYNTHETIC','selected':[source]};selection['selection_sha256']=a.digest(selection)
    spec={'expression':'2+3','unit':'','interpretation_ar':'نجمع العددين2 و3 كما يطلب السؤال، دون استخدام معادلة المصدر.'}
    return source,original,selection,spec


class AuthoringTests(unittest.TestCase):
    def test_actual_question_derivation_reasons_source_disagreement_and_no_human_promotion(self):
        s,o,m,p=fixture();r=a.make_record(s,o,m,p);self.assertTrue(a.validate_record(r,s,o,m))
        self.assertEqual(r['final_answer']['value'],'5');self.assertEqual(r['source_comparison']['comparison'],'disagrees')
        self.assertEqual(r['original_source'],o);self.assertTrue(all(x['reason_ar'] for x in r['steps']))
        self.assertEqual(r['human_annotations'],[]);self.assertFalse(r['frozen_96_candidate_pool_member'])
        r['human_annotations']=[{'fake':True}]
        with self.assertRaises(ValueError):a.validate_record(r,s,o,m)

    def test_exact_arithmetic_and_uncertainty_cannot_be_forged(self):
        s,o,m,p=fixture();p['uncertainties']=['هذا تفسير مشروط في الاختبار الاصطناعي']
        r=a.make_record(s,o,m,p);a.validate_record(r,s,o,m);self.assertEqual(r['completion'],'partial_uncertain_AI_draft')
        r['completion']='complete_AI_draft'
        with self.assertRaises(ValueError):a.validate_record(r,s,o,m)
        r=a.make_record(s,o,m,p);r['steps'][1]['mathematical_checks'][0]['expected']='999'
        with self.assertRaisesRegex(ValueError,'arithmetic'):a.validate_record(r,s,o,m)

    def test_resume_is_idempotent_and_preserves_source_and_saved_record(self):
        s,o,m,p=fixture()
        with tempfile.TemporaryDirectory() as temp:
            store=a.Store(temp,m,{s['problem_id']:o});store.put(1,p)
            before={x.relative_to(temp).as_posix():x.read_bytes() for x in Path(temp).rglob('*') if x.is_file()}
            again=a.Store(temp,m,{s['problem_id']:o});again.put(1,p)
            self.assertEqual(again.summary()['new_authored'],1)
            self.assertEqual(before,{x.relative_to(temp).as_posix():x.read_bytes() for x in Path(temp).rglob('*') if x.is_file()})

    def test_interruption_between_record_and_event_recovers_without_rewriting_record(self):
        s,o,m,p=fixture()
        with tempfile.TemporaryDirectory() as temp:
            store=a.Store(temp,m,{s['problem_id']:o});path=Path(temp)/'records/0001.json';a.new_json(path,a.make_record(s,o,m,p));before=path.read_bytes()
            store=a.Store(temp,m,{s['problem_id']:o});store.put(1,p);self.assertEqual(before,path.read_bytes());self.assertEqual(store.summary()['new_authored'],1)
            ledger=Path(temp)/'annotation_ledger.jsonl';v=json.loads(ledger.read_text());v['record_sha256']='0'*64;ledger.write_text(json.dumps(v)+'\n')
            with self.assertRaises(ValueError):a.Store(temp,m,{s['problem_id']:o})

    def test_explicit_rounding_keeps_exact_money_calculation_and_requested_answer_separate(self):
        p={'expression':'40-11.95-5.25-14.75','round_to':'10','unit':'ريال','interpretation_ar':'نطرح أثمان المشتريات الثلاثة من40 ثم نقرب الباقي إلى أقرب عشرة كما طلب السؤال.'}
        rows,answer,_=a.derivation(p);self.assertEqual(answer['value'],'10');self.assertEqual(answer['value_kind'],'explicitly_rounded')
        self.assertTrue(any('161/20' in r['text_ar'] for r in rows));self.assertTrue(all(r['reason_ar'] for r in rows))


if __name__=='__main__':unittest.main()
