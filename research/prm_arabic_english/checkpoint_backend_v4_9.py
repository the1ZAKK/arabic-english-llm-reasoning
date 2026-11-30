"""Versioned .bin/.pt Skywork loader and scoring adapter; lazy ML imports only.

The exact v4.7 loader restores original/trained reward heads from bounded verified
ZIP views and loads the A002 safetensors adapter strictly. The new bounded fit
worker uses this loader. The per-cell scoring method is reusable only behind a
separately approved executor's reservation/witness protocol; no scoring command
or authorization is provided by this module.
"""
import hashlib
import math
from pathlib import Path
import sys

import gpu_fit_v4_7 as frozen
import gpu_fit_worker_v4_7 as original
import startup_policy_v4_7_1 as policy
import startup_projection_v4_7_2 as projection

OLD_RELEASE = 'f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac'


class FitProcessPolicy(policy.DenialRecorder):
    """Process/network denial is retained; approved model reads are permitted.

    The old write/link sandbox is still installed. This is not the zero-model
    diagnostic policy and never silently replaces its model-file-read boundary.
    """
    def __call__(self,name,args):
        if name=='open':
            return  # The fit/scoring caller authorizes selected model reads.
        return super().__call__(name,args)


def install_runtime_guard(report):
    recorder=FitProcessPolicy(report)
    sys.addaudithook(recorder)
    original.sandbox(report)
    projection.install(report)
    return recorder


def validate_model_plan(plan):
    release,_,_=frozen.capsule()
    frozen.check(frozen.digest(release)==OLD_RELEASE,'frozen_loader_release_changed')
    frozen.validate_plan(plan,release)
    frozen.check(plan['models_private']['selected']=={'base':'B001','adapter':'A002','head':'H002'} and
        plan['models_private']['historical_training_pairing_verified'] is False,
        'selected_checkpoint_identity_or_lineage_changed')


class Engine(original.Engine):
    """No constructor-side imports/loads; immutable original loading methods."""
    def __init__(self,model_plan):
        validate_model_plan(model_plan)
        super().__init__(model_plan)

    def score_values(self,item):
        # Validate identities/offsets BEFORE allocating a device tensor/forward.
        from scoring_diagnosis_v3_1 import validate_item
        validate_item(item)
        frozen.check(0<len(item['input_ids'])<=1024,'scoring_token_limit_no_truncation')
        frozen.check(self.model is not None,'scoring_condition_not_loaded')
        import torch
        ids=torch.tensor([item['input_ids']],dtype=torch.long,device='cuda:0')
        with torch.inference_mode():
            logits,loss,values=self.model(input_ids=ids,attention_mask=torch.ones_like(ids),
                return_probs=True,use_cache=False)
        frozen.check(tuple(values.shape)==(1,len(item['input_ids'])) and loss is None,
                     'scoring_reward_shape_or_loss_mismatch')
        frozen.check(bool(torch.isfinite(values).all().item()) and
                     bool(((values>=0)&(values<=1)).all().item()),'scoring_nonfinite_or_out_of_range_reward')
        result=[float(values[0,i].item()) for i in item['reward_positions']]
        frozen.check(len(result)==len(item['reward_positions']) and
            all(math.isfinite(v) and 0<=v<=1 for v in result),'scoring_reward_alignment_failed')
        del logits,values,ids
        return result


def conditions(model_plan,device,fit_evidence_sha256):
    """Matched condition identities; never a claim that a fit actually occurred."""
    validate_model_plan(model_plan)
    model=model_plan['models_private'];art={a['id']:a for a in model['artifacts_private']}
    software={'installation_plan_sha256':frozen.PLAN_INSTALL,'lock_sha256':frozen.LOCK,
        'packages':model_plan['runtime_private'].get('packages'),
        'runtime_evidence':model_plan['runtime_private'].get('qualification_sha256'),
        'fit_evidence_sha256':fit_evidence_sha256}
    hardware={k:device[k] for k in ('name','compute_capability','total_gpu_bytes','torch','cuda_build')}
    common={'base_weights_sha256':art['B001']['sha256'],'tokenizer_sha256':model['tokenizer_sha256'],
        'input_policy_sha256':frozen.capsule()[0]['files']['model_utils/io_utils.py'],
        'extraction_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'software_sha256':frozen.digest(software),'hardware_sha256':frozen.digest(hardware),
        'determinism_sha256':frozen.digest({'seed':42,'deterministic_algorithms':True,'tf32':False,
            'cudnn_benchmark':False,'use_cache':False,'batch_size':1,'cublas_workspace_config':':4096:8'}),
        'device':'cuda:0','compute_dtype':'float16','precision':'nf4',
        'quantization':{'bits':4,'type':'nf4','double_quant':True}}
    return {role:{**common,'adapter_bundle_sha256':art['A002']['sha256'] if role=='adapter_nf4' else None,
        'reward_head_sha256':art['H002']['checkpoint_file_sha256'] if role=='adapter_nf4' else
            frozen.digest({'file_sha256':art['B001']['checkpoint_file_sha256'],
                           'head':art['B001']['checkpoint']['head']})}
        for role in ('base_nf4','adapter_nf4')}
