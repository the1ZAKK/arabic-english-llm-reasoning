"""Read-only annotation deltas and fixed-pool development measurements.

Reuses frozen selectors, parsing, references and exact arithmetic. No request,
model import, budget, model loading or annotation-to-candidate conversion exists.
An input observation JSON is a recorded declaration, not authenticated run proof.
"""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

import annotation_progress_v4_8 as annotations
import armath_development_v4_1 as policy
import armath_executor_v4_2 as executor
import armath_references_v4_2 as refs
from native_study_v1 import digest, outcome_summary, require


def annotation_delta(previous, current, source_rows):
    before=annotations.annotation_audit(previous,source_rows)
    after=annotations.annotation_audit(current,source_rows)
    def identity(row): return row['problem_id'],row['trace_kind']
    left={identity(r):r for r in previous};right={identity(r):r for r in current}
    require(set(left)==set(right),'Do not replace the 100 primary traces or synthetic controls')
    changed=[]
    for key,a in left.items():
        b=right[key]
        require(a['original_source']==b['original_source'],'Original source changed during revision')
        if key[1]==annotations.NEGATIVE:
            require(a==b,'Preserve all original synthetic negative controls')
        if a!=b:
            require(b.get('revision_origin',{}).get('previous_trace_sha256')==digest(a),
                    'Revised AI trace must retain its original identity hash')
            changed.append({'problem_id':key[0],'previous_trace_sha256':digest(a),
                            'revised_trace_sha256':digest(b)})
    return {'before':before,'after':after,'changed_primary_traces':changed,
        'complete_problem_delta':after['AI_complete_primary_problems']-before['AI_complete_primary_problems'],
        'step_label_delta':{k:after['AI_step_labels'][k]-before['AI_step_labels'][k] for k in annotations.LABELS},
        'human_annotations_created':0,'source_records_changed':0,'synthetic_controls_changed':0}


def fixed_pool_results(observations=None):
    scope=refs.proposal()
    supplied=observations is not None
    doc=policy.empty_observations(scope) if observations is None else observations
    require(doc.get('kind')=='recorded_armath_development_v4_1',
            'Only recorded fixed-pool observations are accepted; AI annotations are not model candidates')
    # This validates all 96 IDs, source bindings, protocol, score/step alignment,
    # matched conditions and token limits, and seals selections BEFORE key joins.
    sealed=policy.replay(scope,executor.legacy_references(),doc)
    technical=executor.technical_endpoints(doc,sealed)
    keys={r['problem_id']:r['automatic_endpoint_key'] for r in refs.verified()['rows']
          if r['automatic_endpoint_key'] is not None}
    rows={r['candidate_id']:r for r in doc['rows']}
    parsed={key:policy.candidate(r['raw_response']) if r['status']=='generated' else None
            for key,r in rows.items()}
    reports={}
    for k in (1,2,4,8):
        modes={}
        for mode in ('arabic_protocol_success','numeric_only_success'):
            outcomes={name:[] for name in ('first','answer_majority',*policy.ROLES,'oracle_available')}
            fallback_policy={name:[] for name in policy.ROLES}
            fallback_cases=Counter();available_scores=Counter();random=[]
            for pid,reference in keys.items():
                pool=[rows[pid+f':c{i}'] for i in range(k)]
                values=[]
                for r in pool:
                    p=parsed[r['candidate_id']]
                    values.append(None if r['status']=='not_attempted' else bool(p and
                        p['numeric_key']==reference and (mode=='numeric_only_success' or p['protocol_ok'])))
                pending=any(r['status']=='not_attempted' for r in pool)
                decisions=sealed['decisions'][pid+f':K{k}']
                outcomes['first'].append(values[0])
                outcomes['answer_majority'].append(None if pending else values[decisions['answer_majority']])
                outcomes['oracle_available'].append(True if True in values else None if None in values else False)
                random.append(None if None in values else math.fsum(values)/k)
                for role in policy.ROLES:
                    scored=[r for r in pool if r['rewards'][role]['status']=='scored']
                    fallback=(role in sealed['fallbacks'][pid+f':K{k}'] or not scored)
                    raw=None if pending else values[decisions[role]]
                    fallback_policy[role].append(raw)
                    outcomes[role].append(None if fallback or pending else raw)
                    available_scores[role]+=bool(scored) and not fallback and not pending
                    fallback_cases[role]+=bool(fallback and not pending)
            summaries={name:outcome_summary(v) for name,v in outcomes.items()}
            random_known=[v for v in random if v is not None]
            summaries['uniform_random_expectation']={
                'problems':len(keys),'known_problem_expectations':len(random_known),
                'expected_successes':math.fsum(random_known) if len(random_known)==len(keys) else None,
                'accuracy':math.fsum(random_known)/len(keys) if len(random_known)==len(keys) else None,
                'unresolved':len(keys)-len(random_known)}
            pairs={}
            for a,b in (('adapter_nf4','base_nf4'),('base_nf4','first'),('base_nf4','answer_majority'),
                        ('adapter_nf4','first'),('adapter_nf4','answer_majority')):
                pairs[a+'_minus_'+b]=(sum(int(x)-int(y) for x,y in zip(outcomes[a],outcomes[b]))/len(keys)
                    if all(x is not None and y is not None for x,y in zip(outcomes[a],outcomes[b])) else None)
            modes[mode]={'selectors':summaries,'differences':pairs,
                'PRM_guided_reference_problems':dict(available_scores),
                'fallback_cases_in_terminal_pool_replay':dict(fallback_cases),
                'fallback_policy_outcomes_not_PRM_guided':{r:outcome_summary(v) for r,v in fallback_policy.items()}}
        reports[str(k)]=modes
    statuses=Counter(r['status'] for r in doc['rows'])
    scores=Counter(c['status'] for r in doc['rows'] for c in r['rewards'].values())
    any_operations=any(r['status']!='not_attempted' for r in doc['rows']) or any(
        c['status'] not in ('not_attempted','unavailable') for r in doc['rows'] for c in r['rewards'].values())
    return {'kind':'fixed_armath_development_measurements_v4_9','proposal_sha256':refs.PROPOSAL_SHA,
        'selection_sha256':sealed['selection_sha256'],'generation_pool_sha256':sealed['generation_pool_sha256'],
        'score_records_sha256':sealed['score_records_sha256'],'planned_generation_slots':96,'planned_scoring_cells':240,
        'generation_statuses':dict(statuses),'completed_recorded_generations':statuses['generated'],
        'protocol_compliant_candidates':sum(bool(p and p['protocol_ok']) for p in parsed.values()),
        'recorded_canonical_scoring_cells':scores['scored'],'canonical_score_statuses':dict(scores),
        'total_240_scoring_cells_authenticated':0 if not any_operations else None,
        'authenticated_generation_runs':0 if not any_operations else None,
        'authenticated_PRM_scoring_runs':0 if not any_operations else None,
        'additional_48_diagnostic_cells_supplied':False,
        'missing_generation_slots':statuses['not_attempted'],
        'missing_scoring_cells':240 if not any_operations else None,
        'technical_reference_denominator':len(keys),'conditional_exclusions':technical['excluded'],
        'K':reports,'observations_supplied':supplied,
        'input_records_independently_authenticated':False,
        'interpretation':'Recorded technical-reference development measurements only. Missing scores do not become PRM-guided selections; fallback-policy outcomes are separate. JSON alone does not authenticate a model process.',
        'human_validated_benchmark_accuracy':False,'new_model_operations':0,'budget_created':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observations',type=Path)
    p.add_argument('--annotations-before',type=Path)
    p.add_argument('--annotations-after',type=Path)
    p.add_argument('--panel',type=Path)
    a=p.parse_args()
    output={'evaluation':fixed_pool_results(json.loads(a.observations.read_bytes()) if a.observations else None)}
    if any((a.annotations_before,a.annotations_after,a.panel)):
        require(all((a.annotations_before,a.annotations_after,a.panel)),'All private annotation inputs are required')
        before=a.annotations_before.read_bytes();after=a.annotations_after.read_bytes()
        output['annotation']=annotation_delta([json.loads(s) for s in before.decode('utf-8').splitlines()],
            [json.loads(s) for s in after.decode('utf-8').splitlines()],annotations.read_panel(a.panel))
        output['private_input_sha256']={'before':hashlib.sha256(before).hexdigest(),
                                      'after':hashlib.sha256(after).hexdigest()}
    print(json.dumps(output,sort_keys=True,indent=2,allow_nan=False))


if __name__=='__main__':main()
