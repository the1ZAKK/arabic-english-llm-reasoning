"""Freeze up to1000 additional development IDs before AI annotation.

Reuse the original source audit, exact-text duplicate identities and protected
component partition. No answer/solver/quality-success filter or model operation.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import armath_feasibility_v4 as panel
from armath_audit_v1 import Components
from native_study_v1 import digest,require

SEED='armath-additional1000-development-v4.17-20261216'
TARGET=1000
PARENT_PACKET_SHA='25735183ceb147fe9182d2c48fc31a00fc1b9ed8c6e77592017c54ce9c66212a'
EXACT=('question_utf8_sha256','normalized_problem_sha256',
       'punctuation_normalized_sha256','segmented_utf8_sha256')


def previous_ids(summary,records):
    prior={r['problem_id'] for r in panel.select(summary,records)[0]}
    for version in ('v4_11','v4_15','v4_16'):
        prior.update(r['problem_id'] for r in json.loads((panel.ROOT/f'research/annotation_{version}/selection.json').read_bytes())['selected'])
    require(len(prior)==205,'exact existing205 required')
    return prior


def select(records,prior,target=TARGET):
    require(type(target) is int and 0<target<=TARGET,'bounded annotation target required')
    by_id={r['problem_id']:r for r in records}
    require(len(by_id)==len(records) and set(prior)<=set(by_id),'unique known prior source IDs required')
    held={r['template_component_id'] for r in records if r['partition_proposal_not_locked']=='test_candidate_proposal'}
    exact=Components(by_id)
    for field in EXACT:
        first={}
        for r in records:
            if r[field] in first:exact.link(first[r[field]],r['problem_id'])
            else:first[r[field]]=r['problem_id']
    prior_groups={exact.find(k) for k in prior}
    translated={exact.find(r['problem_id']) for r in records if r['source_tag']!='novel'}
    overlap={exact.find(r['problem_id']) for r in records if r['known_exact_project_overlap']}
    seen=set()
    candidates=[];exclusions=Counter()
    # A deterministic representative of each exact-text equivalence component.
    # Numeric variants/templates are audited, not falsely declared identical text.
    for r in sorted(records,key=lambda x:digest([SEED,'representative',x['problem_id']])):
        group=exact.find(r['problem_id'])
        if r['source_tag']!='novel':reason='translated'
        elif r['partition_proposal_not_locked']!='development_proposal':reason='protected_future_partition'
        elif r['template_component_id'] in held:reason='protected_future_component'
        elif r['problem_id'] in prior:reason='already_annotated'
        elif group in prior_groups:reason='exact_text_duplicate_of_prior'
        elif group in overlap:reason='known_project_overlap'
        elif group in translated:reason='exact_text_shared_with_translated_origin'
        elif group in seen:reason='exact_text_duplicate'
        else:
            candidates.append(r)
            seen.add(group)
            continue
        exclusions[reason]+=1
    available=len(candidates);counts=Counter();templates=Counter(by_id[k]['equation_template_id'] for k in prior)
    components=Counter(by_id[k]['template_component_id'] for k in prior);chosen=[]
    tie={r['problem_id']:digest([SEED,'coverage',r['problem_id']]) for r in candidates}
    while candidates and len(chosen)<target:
        def priority(r):
            t,c=templates[r['equation_template_id']],components[r['template_component_id']]
            return counts[panel.bucket(r)],bool(t),bool(c),t,c,tie[r['problem_id']]
        row=min(candidates,key=priority);candidates.remove(row);chosen.append(row)
        counts[panel.bucket(row)]+=1;templates[row['equation_template_id']]+=1;components[row['template_component_id']]+=1
    return chosen,{'available_after_exclusions':available,'selected':len(chosen),'shortfall':max(0,target-len(chosen)),
        'exclusions':dict(sorted(exclusions.items())),'selected_buckets':dict(sorted(counts.items())),
        'remaining_eligible_unselected':available-len(chosen)}


def freeze(audit_directory):
    summary,records=panel.read_verified_audit(audit_directory);prior=previous_ids(summary,records)
    chosen,accounting=select(records,prior)
    value={'kind':'additional1000_AI_annotation_selection_v4.17','source_revision':panel.SOURCE_REVISION,
        'seed':SEED,'target':TARGET,'batch_size':25,'prior205_ids_sha256':digest(sorted(prior)),
        'prior_private_packet_sha256':PARENT_PACKET_SHA,'selector_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'exact_duplicate_fields':list(EXACT),'accounting':accounting,
        'rule':'existing novel-tagged development partition only; exclude prior205 and four exact text identities, known overlap, exact cross-origin duplicates and all future-test components; least-filled heuristic bucket then unseen templates/components then seeded SHA256; no solver/answer/quality filter; no replacement',
        'origin_authentication':'source-declared novel only; independent Arabic-native authorship unverified',
        'numeric_variant_and_equation_template_overlap':'retain audit identities; not silently treated as exact duplicates or independent families',
        'buckets_are_heuristic_not_human_domains':True,'annotation_started':False,'human_annotations':0,
        'new_laptop_model_operations':0,'replacement_after_annotation_allowed':False,
        'future_test_candidates_selected':0,'future_test_reservations_changed':0,
        'selected':[{k:r[k] for k in ('problem_id','source_path','source_url','json_pointer',
            'canonical_source_record_sha256','question_utf8_sha256','equation_utf8_sha256',
            'normalized_problem_sha256','punctuation_normalized_sha256','segmented_utf8_sha256',
            'numeric_variant_sha256','template_component_id','equation_template_id')}|
            {'bucket':panel.bucket(r),'batch':i//25+1,'dispatch_index':i+1} for i,r in enumerate(chosen)]}
    value['selection_sha256']=digest(value)
    return value
