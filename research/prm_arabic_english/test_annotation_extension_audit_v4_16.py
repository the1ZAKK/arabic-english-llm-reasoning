"""Reuse prior toy fixtures; test new scope without claiming research labels."""
import unittest
import annotation_extension_audit_v4_11 as original
from annotation_extension_audit_v4_16 import validate
from native_study_v1 import digest
import test_annotation_extension_audit_v4_11 as prior_fixtures


def fixture():
    rows,selection,originals,events=prior_fixtures.ExtensionAuditTests().fixture()
    previous='0'*64
    for row,event in zip(rows,events):
        row['partition']='development_only_additional50_v4_16'
        event.update(kind='AI_annotation_recorded_v4_16',previous_event_sha256=previous,annotation_record_sha256=digest(row))
        event.pop('event_sha256');event['event_sha256']=digest(event);previous=event['event_sha256']
    return rows,selection,originals,events


class NewScopeTests(unittest.TestCase):
    def test_fifty_only_new_scope_and_old_audit_unchanged(self):
        before=dict(original.__dict__);result=validate(*fixture())
        self.assertEqual(result['new_AI_complete_problems'],50);self.assertEqual(result['independent_human_annotations'],0)
        self.assertEqual(before,original.__dict__)

    def test_no_human_promotion_candidate_pool_membership_or_source_correction(self):
        for field,value in (('human_annotations',[{'fake':True}]),('frozen_96_candidate_pool_member',True),('benchmark_eligible',True)):
            rows,s,o,e=fixture();rows[0][field]=value
            with self.assertRaises(ValueError):validate(rows,s,o,e)
        rows,s,o,e=fixture();rows[0]['original_source']=dict(rows[0]['original_source'],question='تغيير')
        with self.assertRaises(ValueError):validate(rows,s,o,e)

    def test_arithmetic_uncertainty_and_ledger_remain_strict(self):
        rows,s,o,e=fixture();rows[0]['steps'][0]['mathematical_checks'][0]['expected']='1000'
        with self.assertRaisesRegex(ValueError,'arithmetic'):validate(rows,s,o,e)
        rows,s,o,e=fixture();rows[0]['uncertainties']=['تفسير غير محسوم']
        with self.assertRaisesRegex(ValueError,'uncertainty'):validate(rows,s,o,e)
        rows,s,o,e=fixture();e[2]['previous_event_sha256']='0'*64
        with self.assertRaises(ValueError):validate(rows,s,o,e)


if __name__=='__main__':unittest.main()
