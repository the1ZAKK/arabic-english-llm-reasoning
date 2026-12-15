"""Offline handoff for the unchanged96/240 roster, not a model executor.

Qualification evidence and evaluation consent are separate. The old v4.2
safetensors backend must not silently load the selected .bin/.pt configuration.
No approval writer, model import, HTTP operation or budget activation exists here.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import armath_executor_v4_2 as frozen
import matched_qualification_v4_16 as qualification

ROOT=frozen.policy.ROOT
DIRECTORY=ROOT/'research/armath_handoff_v4_16'
ATTENTION_SHA='86f8ce5c3175a46b956538d9695197dd8c469f29c332b211b7f1e212d3c1512a'


def document():
    proposal=frozen.refs.proposal();reference=frozen.refs.verified();operations=frozen.operations()
    old_release=frozen.release();new_release,_=qualification.capsule();plan=qualification.proposal(new_release)
    attention=ROOT/'research/prm_arabic_english/attention_scores_v4_15.py'
    frozen.require(hashlib.sha256(attention.read_bytes()).hexdigest()==ATTENTION_SHA,'Qualified attention component changed')
    roster=[{k:v for k,v in op.items() if k!='body'} for op in operations]
    return {'schema':'arabicprm-contingent-armath-handoff-v4.16',
        'proposal_sha256':frozen.refs.PROPOSAL_SHA,'reference_sha256':frozen.digest(reference),
        'frozen_v4_2_release_sha256':frozen.digest(old_release),
        'matched_qualification_plan_sha256':qualification.digest(plan),
        'matched_qualification_release_sha256':qualification.digest(new_release),
        'attention_component_sha256':ATTENTION_SHA,'attention_policy':plan['attention_policy'],
        'limits':dict(frozen.LIMITS),'generation_options':dict(frozen.policy.OPTIONS),
        'generation_model':{'name':'qwen3:4b','digest':frozen.policy.MODEL_DIGEST},
        'operation_roster_sha256':frozen.digest(operations),'operation_roster':roster,
        'candidate_prefixes':{case['problem_id']:{str(k):[case['problem_id']+f':c{i}' for i in range(k)]
            for k in (1,2,4,8)} for case in proposal['cases']},
        'score_cell_groups':dict(Counter(op['language']+':'+op['rendering']+':'+op['role']
            for op in operations if op['phase']=='scoring')),
        'selectors':['first','answer_majority','uniform_random_expectation','base_nf4','adapter_nf4','oracle'],
        'technical_reference_keys':reference['technical_endpoint_keys'],
        'conditional_reference_excluded':reference['conditional_excluded'],
        'reference_type':'AI technical development checks; zero independent human validations',
        'approval':False,'generation_requests_authorized':0,'scoring_cells_authorized':0,
        'qualification_observed':False,'active_budget_created':False,
        'annotation_drafts_allowed_as_generated_candidates':False,
        'legacy_backend_compatible_with_selected_checkpoints':False,
        'remaining_gates':['actual matched seven-operation qualification receipt and unchanged local identities',
            'separately versioned scoring backend binding for selected .bin/.pt checkpoints and identical v4.15 attention; legacy v4.2 backend is incompatible',
            'authentic matched English mirrors and step alignment before the32 English diagnostic cells',
            'separate explicit96-generation/240-scoring approval bound to the final execution release and actual runtime',
            'final local confirmation; no old allowance, retries, refunds or replacement candidates'],
        'generation_scoring_accounting':'original immutable336-operation roster, failed/interrupted reservations retained',
        'hardware_policy':'generation and PRM loading sequentially; no silent Ollama unload or process termination',
        'historical_A002_H002_pairing_verified':False,'population_inference':False}


def verified_qualification(report):
    """Read existing successful evidence only; never creates/reopens a claim."""
    report=Path(report);old,previous,fit=qualification.dependencies(report)
    report=fit.setup.no_links(report);root=report.parents[1]
    qualification.check(root.name==qualification.NAMESPACE and report.parent==root/'reports' and
        re.fullmatch('[0-9a-f]{32}',report.name),'matched_qualification_report_boundary')
    before=fit.setup.environment_files(root);plan=qualification.load(report/'plan_private.json')
    qualification.check(plan==qualification.proposal(qualification.capsule()[0]),'matched_qualification_plan_changed')
    approved=qualification.load(report/'approval_private.json')
    qualification.check(qualification.load(root/'execution_claim.json')==qualification.claim_record(plan,approved,report.name),
        'matched_qualification_claim_changed')
    ledger=qualification.ledger_class(fit)(report/'ledger',plan);qualification.validate_complete(report,ledger)
    share=qualification.load(report/'execution_share_status.json')
    qualification.check(share['status']=='matched_base_adapter_32_1024_validated_development_only' and
        share['plan_sha256']==qualification.digest(plan) and share['release_sha256']==plan['release_sha256'] and
        share['reservations_consumed']==7 and share['operations_dispatched']==7 and
        share['full_fit_demonstrated'] is True and share['ledger_integrity'] is True and
        share['generation_requests']==0 and share['scoring_cells']==0 and
        share['active_experiment_budget'] is False,'complete_matched_qualification_required')
    receipt=qualification.load(report/'completion_receipt_private.json')
    qualification.check(receipt['schema']=='arabicprm-matched-fit-completion-v4.16' and
        receipt['plan_sha256']==qualification.digest(plan) and receipt['claim_sha256']==fit.setup.sha(root/'execution_claim.json') and
        qualification.load(root/'completion_anchor.json')=={'report_id':report.name,'receipt_sha256':fit.setup.sha(report/'completion_receipt_private.json')},
        'matched_qualification_completion_binding_changed')
    files=fit.setup.environment_files(report)
    qualification.check({k:v for k,v in files.items() if k not in ('execution_share_status.json','completion_receipt_private.json')}==receipt['files'],
        'matched_qualification_receipt_files_changed')
    model_plan,_=qualification.verify_prepared(report,old,previous,fit)
    qualification.check(qualification.load(report/'selected_model_plan_private.json')==model_plan,'qualified_model_binding_changed')
    # Actual identities are retained privately; no guessed hardware/model hashes.
    binding={'qualified_plan_sha256':qualification.digest(plan),'qualified_receipt_sha256':fit.setup.sha(report/'completion_receipt_private.json'),
        'model_plan_sha256':qualification.digest(model_plan),'device_evidence_sha256':fit.setup.sha(report/'device_private.json'),
        'attention_component_sha256':ATTENTION_SHA,'historical_training_pairing_verified':False,
        'evaluation_authorized':False}
    qualification.check(before==fit.setup.environment_files(root),'qualification_records_modified')
    return binding


def replay(observations=None):
    """Reuse frozen selectors/seal/endpoints; missing scores stay missing."""
    p=frozen.refs.proposal();doc=observations or frozen.policy.empty_observations(p)
    choices=frozen.policy.replay(p,frozen.legacy_references(),doc)
    endpoints=frozen.technical_endpoints(doc,choices)
    generated=sum(r['status']=='generated' for r in doc['rows'])
    scored={role:sum(r['rewards'][role]['status']=='scored' for r in doc['rows']) for role in frozen.policy.ROLES}
    tables={}
    for k in (1,2,4,8):
        value=endpoints['k_summaries'][str(k)]['arabic_protocol_success']
        # Preserve reference-blind fallback selections, but never label a
        # fallback-only result as completed PRM scoring performance.
        rows={name:dict(v,measurement_status='available' if not v['unresolved'] else 'incomplete')
            for name,v in value['selectors'].items()}
        for role in frozen.policy.ROLES:
            needed=[case['problem_id']+f':c{i}' for case in p['cases'] for i in range(k)]
            selected=[r for r in doc['rows'] if r['candidate_id'] in needed]
            if any(r['rewards'][role]['status']!='scored' for r in selected):
                rows[role]={'measurement_status':'incomplete_PRM_scores_with_fallbacks_retained_separately',
                    'accuracy':None,'correct':None,'total':endpoints['technical_reference_denominator'],
                    'fallback_sensitive_outcome':value['selectors'][role]}
        delta={}
        for a,b in (('adapter_nf4','base_nf4'),('base_nf4','first'),('base_nf4','answer_majority'),
                    ('adapter_nf4','first'),('adapter_nf4','answer_majority')):
            av=rows[a].get('accuracy');bv=rows[b].get('accuracy');delta[a+'_minus_'+b]=av-bv if av is not None and bv is not None else None
        tables[str(k)]={'selectors':rows,'oracle':value['oracle'],
            'uniform_random_expectation':value['uniform_random_expectation'],'paired_development_differences':delta}
    return {'schema':'arabicprm-armath-contingent-replay-v4.16','generated_candidates':generated,
        'canonical_arabic_scores':scored,'authenticated_completed_PRM_runs':0,
        'external_observations_independently_authenticated':False,'all96_slots_retained':len(doc['rows'])==96,
        'technical_reference_denominator':endpoints['technical_reference_denominator'],'k_tables':tables,
        'fallbacks':choices['fallbacks'],'selection_seal_sha256':choices['selection_sha256'],
        'new_model_operations':0,'active_budget_created':False,'human_validated_accuracy':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true')
    p.add_argument('--qualification-report',type=Path);p.add_argument('--output-dir',type=Path)
    a=p.parse_args();value=document()
    if a.verify:
        frozen.require(value==json.loads((DIRECTORY/'handoff.json').read_bytes()),'Contingent handoff identity changed')
        frozen.require(replay()==json.loads((DIRECTORY/'zero_observations.json').read_bytes()),'Zero-observation report changed')
        print('FROZEN96/240 HANDOFF VERIFIED; no execution, approval or new budget.');return
    frozen.require(a.output_dir is not None,'A new private output folder is required')
    target=frozen.policy.private_destination(a.output_dir)
    if a.qualification_report:value['actual_qualification_binding_private']=verified_qualification(a.qualification_report)
    target.mkdir(parents=True,exist_ok=False)
    for name,row in (('handoff_private.json',value),('zero_observations.json',replay())):
        with (target/name).open('x',encoding='utf-8') as f:json.dump(row,f,sort_keys=True,indent=2)
    print('OFFLINE HANDOFF ONLY. No executable evaluation allowance created.')


if __name__=='__main__':main()
