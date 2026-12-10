"""Verify the fixed private fifty-record AI ledger; never infer human correctness."""
from collections import Counter
from datetime import datetime
from fractions import Fraction
import hashlib
import re

from annotation_progress_v4_8 import PRIMARY, LABELS
from armath_audit_v1 import exact_value, expression_tree
from native_study_v1 import digest, require


def validate(rows, selection, originals, ledger):
    identity = selection['selection_sha256']
    require(digest({k:v for k,v in selection.items() if k!='selection_sha256'}) == identity,
            'selection identity changed')
    selected = {r['problem_id']:r for r in selection['selected']}
    require(len(selected)==len(rows)==50 and len(ledger)>=50 and
            {r['problem_id'] for r in rows}==set(selected) and
            len({r['trace_id'] for r in rows})==50, 'retain every fixed problem exactly once')
    previous='0'*64;versions={};states={}
    for index,event in enumerate(ledger,1):
        key=event['problem_id']
        require(key in selected and event['sequence']==index and event['previous_event_sha256']==previous and
                event['selection_sha256']==identity and event['human_annotation_created'] is False and
                event['model_request_dispatched'] is False and
                datetime.fromisoformat(event['recorded_at']).tzinfo is not None and
                event['event_sha256']==digest({k:v for k,v in event.items() if k!='event_sha256'}),
                'private annotation ledger changed')
        if event['kind']=='AI_annotation_recorded_v4_11':
            require(key not in versions and index<=50 and
                    key==selection['selected'][index-1]['problem_id'], 'duplicate or reordered initial annotation')
        else:
            require(event['kind']=='AI_annotation_revised_v4_11' and index>50 and
                    event['previous_annotation_record_sha256']==versions.get(key), 'revision history changed')
        versions[key]=event['annotation_record_sha256'];states[key]=(event['trace_id'],event['completion'])
        previous=event['event_sha256']
    labels=Counter();complete=0;checks=0
    for row in rows:
        key=row['problem_id'];source=selected[key];original=originals[key]
        require(row['trace_kind']==PRIMARY and row['partition']=='development_only_additional50_v4_11' and
                row['selection_sha256']==identity and
                row['source_revision']==selection['source_revision'] and row['original_source']==original and
                original['tag']=='novel', 'source, AI origin or development scope changed')
        require(row['canonical_source_record_sha256']==source['canonical_source_record_sha256']==digest(original) and
                row['question_utf8_sha256']==source['question_utf8_sha256']==hashlib.sha256(original['question'].encode()).hexdigest() and
                row['source_equation_sha256']==source['equation_utf8_sha256']==hashlib.sha256(original['equation'].encode()).hexdigest() and
                all(row[k]==source[k] for k in ('source_path','source_url','json_pointer')), 'original source identity changed')
        require(all(row[k] is False for k in ('benchmark_eligible','training_eligible',
                    'automatic_accuracy_endpoint_authorized','frozen_96_candidate_pool_member')) and
                row['human_annotations']==[] and row['independent_human_status']=='pending' and
                row['annotation_origin']['kind']=='AI_generated' and
                row['annotation_origin']['human_authorship_claimed'] is False and
                row['annotation_origin']['source_equation_exposure'] is True,
                'AI drafts cannot become human labels, eligibility or generated candidates')
        require(1<=len(row['steps'])<=8, 'missing or excessive step count')
        for n,step in enumerate(row['steps'],1):
            require(type(step['index']) is int and step['index']==n and step['label'] in LABELS and
                    step['label_origin']=='AI' and re.search('[\u0600-\u06ff]',step['text_ar']), 'invalid Arabic step or label')
            labels[step['label']]+=1
            for check in step['mathematical_checks']:
                require(check['kind']=='exact_rational_equality' and
                        exact_value(expression_tree(check['expression'],assignment=False))==Fraction(check['expected']),
                        'arithmetic check failed')
                checks+=1
        final=row['final_answer']
        require(final['label_origin']=='AI' and final['label'] in LABELS and
                isinstance(final['value'],str) and final['value'].strip() and
                re.search('[\u0600-\u06ff]',final['text_ar']), 'invalid final answer provenance')
        done=row['completion']=='complete_AI_draft'
        require((done and not row['uncertainties'] and final['label']=='correct' and
                all(s['label']=='correct' for s in row['steps'])) or
                (row['completion']=='partial_uncertain_AI_draft' and row['uncertainties'] and
                 final['label']=='uncertain' and any(s['label']!='correct' for s in row['steps'])),
                'uncertainty cannot be counted complete')
        complete+=done
        require(versions[key]==digest(row) and states[key]==(row['trace_id'],row['completion']),
                'private annotation ledger changed')
    return {'new_AI_primary_traces':50,'new_AI_complete_problems':complete,
            'new_AI_partial_problems':50-complete,'new_AI_not_started':0,
            'new_AI_labeled_steps':sum(labels.values()),
            'new_AI_step_labels':{k:labels[k] for k in ('correct','incorrect','uncertain')},
            'new_exact_rational_checks':checks,'ledger_tail_sha256':previous,
            'independent_human_annotations':0,'semantic_correctness_proved_by_validator':False}
