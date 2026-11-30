"""Audit private AI annotation work and replay existing scores, entirely offline.

No model runner, request, approval writer, training/export promotion or private
annotation publication. Reuses the frozen 100-panel, arithmetic and selectors.
"""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

import armath_feasibility_v4 as panel
from armath_audit_v1 import exact_value, expression_tree
import armath_development_v4_1 as study
import armath_executor_v4_2 as executor
import armath_references_v4_2 as references
import evidence_audit_v3 as retained
from native_study_v1 import digest, require
from verify_armath_originals import verify as verify_originals

PRIMARY = 'AI_original_Arabic_solution_draft'
NEGATIVE = 'AI_synthetic_source_equation_reconstruction_not_source_worked_solution'
LABELS = {'correct', 'incorrect', 'uncertain'}
REQUIRED_NEGATIVE_IDS = {'fold2:0366','fold2:1019','fold3:0280','fold4:0141'}


def read_panel(directory):
    directory = Path(directory)
    expected = json.loads((panel.DIRECTORY / 'expected_artifacts.json').read_bytes())
    for name, identity in expected.items():
        require(hashlib.sha256((directory / name).read_bytes()).hexdigest() == identity,
                'Original 100-panel artifact changed: ' + name)
    rows = [json.loads(s) for s in (directory / 'review_records.jsonl').read_text(encoding='utf-8').splitlines()]
    originals = panel.source_originals()
    for r in rows:
        require(r['original'] == originals[r['problem_id']], 'Panel source text differs from published original')
    return rows


def annotation_audit(rows, source_rows):
    """Count explicit AI judgments; arithmetic consistency is not semantic proof."""
    require(len(source_rows) == 100 and len({r['problem_id'] for r in source_rows}) == 100,
            'Retain the exact 100-problem scope')
    sources = {r['problem_id']: r for r in source_rows}
    primary = {}; controls = {}; trace_ids = set(); labels = Counter(); finals = Counter()
    math_checks = 0
    for row in rows:
        key = row['problem_id']; require(key in sources, 'Annotation outside existing panel')
        source = sources[key]
        require(source['original']['tag'] == 'novel', 'Translated records cannot enter native candidate panel')
        require(row['original_source'] == source['original'] and
                row['source_revision'] == source['source_revision'] and
                row['source_url'] == source['source_url'] and
                row['source_path'] == source['source_path'] and row['json_pointer'] == source['json_pointer'] and
                row['canonical_source_record_sha256'] == source['canonical_source_record_sha256'] and
                digest(row['original_source']) == source['canonical_source_record_sha256'] and
                row['question_utf8_sha256'] == source['question_utf8_sha256'] ==
                    hashlib.sha256(row['original_source']['question'].encode()).hexdigest() and
                row['source_equation_sha256'] == source['equation_utf8_sha256'] ==
                    hashlib.sha256(row['original_source']['equation'].encode()).hexdigest(),
                'Original question, equation or source provenance changed')
        require(row['trace_id'].startswith(key+':ai_') and row['trace_id'] not in trace_ids,
                'Duplicate or source-unbound trace identity'); trace_ids.add(row['trace_id'])
        require(row['partition'] == 'development_only_existing_100_panel' and
                all(row[k] is False for k in ('benchmark_eligible','training_eligible',
                    'automatic_accuracy_endpoint_authorized','frozen_96_candidate_pool_member')),
                'AI drafts cannot become a training export, benchmark or frozen candidate-pool observation')
        origin = row['annotation_origin']
        require(origin['kind'] == 'AI_generated' and origin['human_authorship_claimed'] is False and
                origin['source_equation_exposure'] is True and
                row['human_annotations'] == [] and row['independent_human_status'] == 'pending',
                'AI work cannot contain fabricated human authorship or annotation')
        require(isinstance(row['steps'], list) and 1 <= len(row['steps']) <= 8, 'Missing/overlong AI trace')
        for i, step in enumerate(row['steps'],1):
            require(type(step['index']) is int and step['index'] == i and step['label'] in LABELS and
                    step['label_origin'] == 'AI' and isinstance(step['text_ar'],str) and
                    re.search('[\u0600-\u06ff]',step['text_ar']), 'Invalid step index, Arabic text or label origin')
            labels[step['label']] += 1
            for check in step['mathematical_checks']:
                require(check['kind'] == 'exact_rational_equality' and
                        exact_value(expression_tree(check['expression'],assignment=False)) == Fraction(check['expected']),
                        'AI annotation local arithmetic check failed')
                math_checks += 1
        final = row['final_answer']
        require(final['label'] in LABELS and final['label_origin'] == 'AI' and
                isinstance(final['text_ar'],str) and re.search('[\u0600-\u06ff]',final['text_ar']) and
                isinstance(final['value'],str) and bool(final['value'].strip()), 'Missing final answer or AI label')
        finals[final['label']] += 1
        if row['trace_kind'] == PRIMARY:
            require(key not in primary, 'Duplicate primary solution'); primary[key] = row
            complete = row['completion'] == 'complete_AI_draft'
            require(row['completion'] in ('complete_AI_draft','partial_uncertain_AI_draft'), 'Invalid primary completion')
            require((complete and all(s['label']=='correct' for s in row['steps']) and
                     final['label']=='correct' and not row['uncertainties']) or
                    (not complete and any(s['label']=='uncertain' for s in row['steps']) and
                     final['label']=='uncertain' and bool(row['uncertainties'])),
                    'Uncertainty cannot be counted as complete annotation')
        else:
            require(row['trace_kind'] == NEGATIVE and key not in controls and
                    key.split(':',2)[2] in REQUIRED_NEGATIVE_IDS,
                    'Only explicit known source-equation negative controls are allowed')
            require(row['completion'] == 'complete_AI_synthetic_negative_control' and
                    row['first_error_step'] == next(i for i,s in enumerate(row['steps'],1) if s['label']=='incorrect') and
                    final['label'] == 'incorrect' and bool(row['error_explanation_ar']), 'Negative control mislabelled')
            controls[key] = row
    require(set(primary) == set(sources), 'Every one of the 100 original problems must retain a primary draft')
    complete = sum(r['completion']=='complete_AI_draft' for r in primary.values())
    primary_labels=Counter(s['label'] for r in primary.values() for s in r['steps'])
    control_labels=Counter(s['label'] for r in controls.values() for s in r['steps'])
    return {'scope_problems':100,'AI_primary_traces':len(primary),'AI_complete_primary_problems':complete,
        'AI_partial_uncertain_primary_problems':100-complete,'AI_unfinished_primary_problems':100-complete,
        'AI_synthetic_negative_control_traces':len(controls),'AI_total_traces':len(rows),
        'AI_labeled_steps':sum(labels.values()),'AI_step_labels':{k:labels[k] for k in sorted(LABELS)},
        'AI_primary_labeled_steps':sum(primary_labels.values()),
        'AI_primary_step_labels':{k:primary_labels[k] for k in sorted(LABELS)},
        'AI_synthetic_control_labeled_steps':sum(control_labels.values()),
        'AI_synthetic_control_step_labels':{k:control_labels[k] for k in sorted(LABELS)},
        'AI_final_labels':{k:finals[k] for k in sorted(LABELS)},'exact_local_arithmetic_checks':math_checks,
        'independent_human_completed_problems':0,'independent_human_unfinished_problems':100,
        'independent_human_labeled_steps':0,'new_developer_submitted_traces':0,
        'semantic_correctness_proved_by_validator':False,'training_or_benchmark_eligibility_granted':False,
        'frozen_candidate_pool_modified':False}


def frozen_evaluation_status():
    """Replay absent observations as absent. This does not discover laptop files."""
    proposal = references.proposal()
    empty = study.empty_observations(proposal)
    selections = study.replay(proposal,executor.legacy_references(),empty)
    endpoints = executor.technical_endpoints(empty,selections)
    baseline_rows = []
    for k in (1,2,4,8):
        result = endpoints['k_summaries'][str(k)]['arabic_protocol_success']
        for name in ('first','answer_majority','uniform_random_expectation','base_nf4','adapter_nf4','oracle_available'):
            values = result.get('selectors',{}).get(name)
            if name=='oracle_available': values=result['oracle']
            # Do not turn a planned denominator into observed zero-percent accuracy.
            baseline_rows.append({'K':k,'selector':name,'accuracy':None,
                'reference_scope':endpoints['technical_reference_denominator'],
                'observed_reference_outcomes':0,'missing_reference_outcomes':endpoints['technical_reference_denominator'],
                'correct':None,'wrong':None,'base_minus_first':None,'base_minus_majority':None,
                'adapter_minus_base':None,'status':'not_attempted_no_frozen_candidate_outputs'})
            if values is not None:
                require(values['successes']==values['failures']==0 and
                        values['unresolved']==values['problems'], 'Empty replay unexpectedly contains outcomes')
        require(result['uniform_random_expectation'] is None,'Empty pool acquired random accuracy')
    return {'proposal_sha256':references.PROPOSAL_SHA,'actual_scope':'12 development problems; existing frozen proposal',
        'generation_slots':96,'scoring_cells':240,'observed_generated_candidates':0,'observed_scored_cells':0,
        'observed_generation_model_runs':0,'observed_PRM_scoring_model_runs':0,
        'local_execution_state_independently_inspected':False,
        'evidence_basis':'no recorded controlled outputs in repository or supplied local reports; inactive frozen proposal; empty replay is availability accounting only',
        'active_budget_found_in_available_evidence':False,'technical_reference_cases':endpoints['technical_reference_denominator'],
        'conditional_reference_exclusions':endpoints['excluded'],'baseline_rows':baseline_rows,
        'missing_generation_slots':96,'missing_scoring_cells':240,'executed_fallback_selections':0,
        'provisional_selector_positions_are_results':False,'new_model_operations':0,
        'blockers':['No active 96-generation/240-scoring authorization in available evidence',
            'Actual matched GPU NF4 model fit unverified; original failed fit claim must be preserved',
            'Frozen v4.2 model-loading backend needs a separately tested version compatible with retained .bin/.pt checkpoints'],
        'human_accuracy_established':False,'development_only':True}


def historical_scores():
    result = retained.audit(panel.ROOT/'research/prm_arabic_english')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel',type=Path,required=True)
    parser.add_argument('--annotations',type=Path,required=True)
    args=parser.parse_args()
    source=read_panel(args.panel)
    raw=args.annotations.read_bytes()
    rows=[json.loads(s) for s in raw.decode('utf-8').splitlines()]
    result={'kind':'arabicprm_annotation_evaluation_progress_v4_8',
        'dataset':verify_originals(),'annotation':annotation_audit(rows,source),
        'private_annotations_sha256':hashlib.sha256(raw).hexdigest(),
        'private_panel_sha256':hashlib.sha256((args.panel/'review_records.jsonl').read_bytes()).hexdigest(),
        'controlled_evaluation':frozen_evaluation_status(),
        'historical_scores':historical_scores()}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False))


if __name__=='__main__':main()
