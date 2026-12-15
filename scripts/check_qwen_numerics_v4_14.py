"""Pinned Qwen2 functional boundary tests; tiny synthetic CPU values only."""
import argparse,json
from pathlib import Path
from types import SimpleNamespace


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=False)
    import torch,transformers
    from transformers.models.qwen2.modeling_qwen2 import eager_attention_forward,Qwen2MLP,Qwen2RMSNorm
    from transformers import Qwen2Config
    assert torch.__version__=='2.8.0+cpu' and transformers.__version__=='4.57.3'
    torch.manual_seed(42);results={}
    module=SimpleNamespace(num_key_value_groups=1,training=False)
    query=torch.ones(1,1,4,4,dtype=torch.float16);value=torch.ones_like(query)
    mask=torch.zeros(1,1,4,4,dtype=torch.float16)
    mask.masked_fill_(torch.ones(4,4,dtype=torch.bool).triu(1),-torch.inf)
    output,prob=eager_attention_forward(module,query,query,value,mask,0.5)
    assert torch.isfinite(prob).all() and torch.isfinite(output).all()
    results['ordinary_causal_mask_negative_infinity_is_valid']=True
    invalid=mask.clone();invalid[:,:,2,:]=-torch.inf
    output,prob=eager_attention_forward(module,query,query,value,invalid,0.5)
    assert torch.isnan(prob[:,:,2,:]).all() and torch.isnan(output[:,2,:,:]).all()
    results['all_masked_row_is_invalid']=True
    invalid=mask.clone();invalid[:,:,0,0]=torch.inf
    _,prob=eager_attention_forward(module,query,query,value,invalid,0.5)
    assert torch.isnan(prob[:,:,0,:]).any()
    results['positive_infinity_mask_is_invalid']=True
    large=query*256
    assert torch.isfinite(large).all()
    output,prob=eager_attention_forward(module,large,large,value,mask,0.5)
    assert torch.isnan(prob).any() and torch.isnan(output).any()
    assert torch.isinf(large@large.transpose(-1,-2)).any()
    # Counterfactual changes score arithmetic precision; never a laptop policy.
    scores=(large.float()@large.float().transpose(-1,-2))*0.5+mask.float()
    stable=torch.softmax(scores,dim=-1).to(value.dtype)@value
    assert torch.isfinite(stable).all()
    results['fp16_qk_can_overflow_before_existing_fp32_softmax']=True
    results['counterfactual_fp32_score_arithmetic_works_for_this_fixture']=True
    cfg=Qwen2Config(hidden_size=4,intermediate_size=4,hidden_act='silu')
    mlp=Qwen2MLP(cfg).half().eval()
    with torch.no_grad():
        mlp.gate_proj.weight.fill_(1);mlp.up_proj.weight.fill_(1);mlp.down_proj.weight.fill_(0.001)
    x=torch.full((1,2,4),125,dtype=torch.float16)
    captured=[]
    h=mlp.down_proj.register_forward_pre_hook(lambda m,args:captured.append(args[0].detach().clone()))
    with torch.inference_mode():bad=mlp(x)
    h.remove();assert torch.isinf(captured[0]).any() and not torch.isfinite(bad).all()
    gate=mlp.act_fn(mlp.gate_proj(x));up=mlp.up_proj(x)
    assert torch.isfinite(gate).all() and torch.isfinite(up).all()
    assert torch.isinf((gate.float()*up.float()).half()).any()
    with torch.inference_mode():good=mlp.float()(x.float())
    assert torch.isfinite(good).all()
    results['gated_product_can_fail_between_finite_leaf_outputs']=True
    results['fp32_product_cast_back_to_fp16_is_not_a_fix']=True
    gate=torch.tensor([500.0,0.0],dtype=torch.float16);up=torch.tensor([0.0,500.0],dtype=torch.float16)
    assert float(gate.max())*float(up.max())>65504 and torch.isfinite(gate*up).all()
    results['marginal_extrema_do_not_prove_coincident_product_overflow']=True
    residual=torch.full((1,2,4),40000,dtype=torch.float16)
    norm=Qwen2RMSNorm(4).half()
    assert torch.isinf(residual+residual).all()
    assert torch.isnan(norm(residual+residual)).all()
    assert torch.isfinite(norm(residual.float()+residual.float())).all()
    results['residual_overflow_precedes_existing_norm_fp32_conversion']=True
    summary={'kind':'pinned_qwen2_synthetic_numerics_v4.14','torch':torch.__version__,'transformers':transformers.__version__,
        'results':results,'real_model_operations':0,'real_checkpoints_read':0,
        'actual_laptop_cause_established':False,'production_precision_changed':False}
    with (a.output_dir/'summary.json').open('x') as f:json.dump(summary,f,sort_keys=True,indent=2)
    print('QWEN NUMERICAL BOUNDARIES PASSED:',len(results),'synthetic checks; zero real model operations or precision-policy changes.')


if __name__=='__main__':main()
