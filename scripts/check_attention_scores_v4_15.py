"""Tiny synthetic CPU tests of the actual pinned Qwen2 attention projection."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'research/prm_arabic_english'))
import attention_scores_v4_15 as repair
import forward_diagnostics_v4_13 as diagnostics


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=False)
    import torch,transformers
    from transformers.models.qwen2 import modeling_qwen2 as qwen
    assert torch.__version__=='2.8.0+cpu' and transformers.__version__=='4.57.3'
    torch.manual_seed(415);results={};raw=qwen.__loader__.get_data(qwen.__file__)
    original=qwen.eager_attention_forward;fixed=repair.bind(qwen)
    # All non-target statements are structurally identical to the pinned source.
    before,after=repair.projected_tree(raw)
    for i,(x,y) in enumerate(zip(before.body,after.body)):
        if i==2: assert isinstance(y,ast.With)
        elif isinstance(x,ast.If):
            assert repair.same(x.test,y.test) and repair.same(x.body[1],y.body[-1])
        else: assert repair.same(x,y)
    assert len(before.body)==len(after.body)
    results['exact_source_and_all_untargeted_statements_preserved']=True
    for bad in (raw+b'\n',raw.replace(b'* scaling',b'* 1.0',1)):
        try: repair.projected_tree(bad)
        except ValueError: pass
        else: raise AssertionError('changed installed source accepted')
    results['different_installed_source_rejected']=True

    def mask(length,dtype,finite=False):
        m=torch.zeros(1,1,length,length,dtype=dtype)
        return m.masked_fill(torch.ones(length,length,dtype=torch.bool).triu(1),torch.finfo(dtype).min if finite else -torch.inf)
    def reference(module,q,k,v,m,scale):
        k=k.float().repeat_interleave(module.num_key_value_groups,dim=1)
        v=v.float().repeat_interleave(module.num_key_value_groups,dim=1)
        scores=(q.float()@k.transpose(2,3))*scale
        if m is not None:
            sliced=m[:,:,:,:k.shape[-2]].float()
            sliced=sliced.masked_fill(sliced==torch.finfo(m.dtype).min,-torch.inf)
            scores=scores+sliced
        probs=torch.softmax(scores,dim=-1)
        return (probs@v).transpose(1,2).contiguous(),probs

    module=SimpleNamespace(num_key_value_groups=6,training=False,layer_idx=0)
    q=torch.ones(1,12,32,128,dtype=torch.float16)
    # Synthetic values only, within the retained marginal ranges. Deliberately
    # poison 65 head/query rows; this is NOT a replay of unavailable raw tensors.
    q.view(-1,128)[:65]=100
    k=torch.full((1,2,32,128),380,dtype=torch.float16)
    v=torch.linspace(-1,1,32*128,dtype=torch.float16).reshape(1,1,32,128).repeat(1,2,1,1)
    for finite in (False,True):
        m=mask(32,q.dtype,finite)
        bad,bp=original(module,q,k,v,m,128**-0.5)
        assert int(torch.isnan(bad).sum())==8320 and torch.isfinite(q).all() and torch.isfinite(k).all()
        good,gp=fixed(module,q,k,v,m,128**-0.5)
        expected,ep=reference(module,q,k,v,m,128**-0.5)
        assert torch.isfinite(good).all() and torch.isfinite(gp).all()
        torch.testing.assert_close(good.float(),expected,rtol=0.002,atol=0.002)
        torch.testing.assert_close(gp.float(),ep,rtol=0.002,atol=0.0005)
        assert torch.count_nonzero(gp.triu(1))==0 and good.dtype==q.dtype and gp.dtype==q.dtype
    results['finite_qkv_fp16_score_overflow_reproduces_8320_synthetic_nans_not_laptop_replay']=True
    results['fp32_reference_and_causal_mask_both_sentinel_forms']=True
    # A naive score-only promotion loses finite mask blocking for large scores.
    m=mask(32,q.dtype,True)
    # Put a larger score on a FUTURE key. Equal scores on all keys would
    # still suppress a -65504 sentinel and would not test this regression.
    future_k=k.clone();future_k[:,:,0,:]=-380;future_k[:,:,1,:]=400
    naive=(q.float()@qwen.repeat_kv(future_k,6).float().transpose(2,3))*128**-0.5+m.float()
    assert torch.count_nonzero(torch.softmax(naive,dim=-1).triu(1))>0
    _,blocked=fixed(module,q,future_k,v,m,128**-0.5)
    assert torch.count_nonzero(blocked.triu(1))==0
    results['finite_mask_sentinel_promotion_is_necessary_not_activation_clipping']=True
    for dtype in (torch.float16,torch.bfloat16,torch.float32):
        qs=torch.randn(1,4,7,8,dtype=dtype)*0.25;ks=torch.randn(1,2,7,8,dtype=dtype)*0.25
        vs=torch.randn_like(ks);mod=SimpleNamespace(num_key_value_groups=2,training=False,layer_idx=0)
        for m in (None,mask(7,dtype),mask(7,dtype,True)):
            good,prob=fixed(mod,qs,ks,vs,m,8**-0.5)
            expected,ep=reference(mod,qs,ks,vs,m,8**-0.5)
            torch.testing.assert_close(good.float(),expected,rtol=0.02,atol=0.01)
            assert good.shape==(1,7,4,8) and good.dtype==dtype and prob.dtype==dtype
        # Explicitly expanded KV heads give the same result as grouped-query.
        expanded=SimpleNamespace(num_key_value_groups=1,training=False,layer_idx=0)
        x,p1=fixed(mod,qs,ks,vs,None,0.5)
        y,p2=fixed(expanded,qs,ks.repeat_interleave(2,1),vs.repeat_interleave(2,1),None,0.5)
        torch.testing.assert_close(x,y,rtol=0,atol=0);torch.testing.assert_close(p1,p2,rtol=0,atol=0)
    results['gqa_output_dtype_no_mask_and_finite_reference']=True
    qs=torch.randn(1,2,4,8,dtype=torch.float16);ks=torch.randn_like(qs);vs=torch.randn_like(qs)
    mod=SimpleNamespace(num_key_value_groups=1,training=False,layer_idx=0)
    bias=torch.randn(1,1,4,4,dtype=torch.float16)*0.1
    x,p1=fixed(mod,qs,ks,vs,bias,0.5);y,p2=reference(mod,qs,ks,vs,bias,0.5)
    torch.testing.assert_close(x.float(),y,rtol=0.002,atol=0.002)
    results['ordinary_finite_attention_bias_preserved']=True
    longmask=torch.cat((mask(4,qs.dtype),torch.zeros(1,1,4,2,dtype=qs.dtype)),dim=-1)
    x,_=fixed(mod,qs,ks,vs,longmask,0.5);y,_=fixed(mod,qs,ks,vs,longmask[:,:,:,:4],0.5)
    assert torch.equal(x,y)
    results['mask_key_length_slicing_preserved']=True

    # Test unchanged actual RoPE, not an invented pre-RoPE precision remedy.
    angle=torch.arange(4,dtype=torch.float32)[:,None]*torch.arange(1,9,dtype=torch.float32)[None,:]*0.13
    rq,rk=qwen.apply_rotary_pos_emb(qs,ks,angle.cos().half().unsqueeze(0),angle.sin().half().unsqueeze(0))
    assert torch.isfinite(rq).all() and torch.isfinite(rk).all()
    x,_=fixed(mod,rq,rk,vs,mask(4,qs.dtype),0.5);y,_=reference(mod,rq,rk,vs,mask(4,qs.dtype),0.5)
    torch.testing.assert_close(x.float(),y,rtol=0.002,atol=0.002)
    huge=torch.full_like(qs,60000);cos=torch.full((1,4,8),0.7071,dtype=torch.float16)
    rq,rk=qwen.apply_rotary_pos_emb(huge,huge,cos,cos)
    assert not torch.isfinite(rq).all()
    x,_=fixed(mod,rq,rk,vs,mask(4,qs.dtype),0.5)
    assert not torch.isfinite(x).all()
    results['rope_preserved_and_bad_post_rope_inputs_not_replaced']=True
    for failure in ('nan_mask','posinf_mask','all_masked','nan_query','bad_scale'):
        qq=qs.clone();m=mask(4,qs.dtype);scale=0.5
        if failure=='nan_mask':m[:,:,0,0]=torch.nan
        if failure=='posinf_mask':m[:,:,0,0]=torch.inf
        if failure=='all_masked':m[:,:,0,:]=-torch.inf
        if failure=='nan_query':qq[:,:,0,:]=torch.nan
        if failure=='bad_scale':scale=torch.inf
        x,_=fixed(mod,qq,ks,vs,m,scale)
        assert not torch.isfinite(x).all()
    results['invalid_inputs_masks_and_scale_stay_invalid']=True
    mod.training=True
    torch.manual_seed(415);x,p1=fixed(mod,qs,ks,vs,None,0.5,dropout=0.25)
    torch.manual_seed(415);y,p2=fixed(mod,qs,ks,vs,None,0.5,dropout=0.25)
    assert torch.equal(x,y) and torch.equal(p1,p2);mod.training=False
    results['original_dropout_and_training_semantics_retained']=True
    recorded=[]
    traced=repair.bind(qwen,lambda mod,role,tensor:recorded.append((role,tensor.dtype)))
    with torch.autocast('cpu',dtype=torch.bfloat16):traced(mod,qs,ks,vs,None,0.5)
    assert ('fp32_scaled_scores_before_mask',torch.float32) in recorded
    results['score_matmul_is_fp32_even_inside_autocast']=True
    # Actual Qwen2Attention dispatch for two independent synthetic conditions.
    cfg=transformers.Qwen2Config(hidden_size=8,num_attention_heads=2,num_key_value_heads=1,num_hidden_layers=1)
    cfg._attn_implementation='eager'
    models=[qwen.Qwen2Attention(cfg,0).half().eval() for _ in range(2)]
    saved=[{n:t.detach().clone() for n,t in m.state_dict().items()} for m in models]
    hidden=torch.randn(1,4,8,dtype=torch.float16)*0.1
    rope=(torch.ones(1,4,4,dtype=torch.float16),torch.zeros(1,4,4,dtype=torch.float16))
    with repair.Projection(a.output_dir) as projection:
        for model in models:
            with torch.inference_mode():out,_=model(hidden,rope,mask(4,hidden.dtype))
            assert out.dtype==hidden.dtype and torch.isfinite(out).all()
            assert qwen.eager_attention_forward is projection.repaired
    assert qwen.eager_attention_forward is original
    assert all(torch.equal(v,saved[i][n]) for i,m in enumerate(models) for n,v in m.state_dict().items())
    trace=json.loads((a.output_dir/'attention_arithmetic_private.json').read_text())
    assert len(trace['events'])==18 and not trace['checkpoints_modified']
    try:
        with repair.Projection():raise RuntimeError('SYNTHETIC')
    except RuntimeError:pass
    assert qwen.eager_attention_forward is original and hashlib.sha256(raw).hexdigest()==repair.QWEN_SHA256
    results['actual_qwen_dispatch_both_conditions_same_function_and_unchanged_weights']=True
    results['context_restores_on_failure_and_installed_source_unchanged']=True
    # Actual frozen wrapper and strict bounded original-head restoration, with
    # a tiny CPU body. Only the CPU fixture's device call is different from the
    # GPU engine; its finite/range guard is copied literally and must still fail
    # on the unrepaired attention output. No real checkpoint is opened.
    sys.path.insert(0,str(ROOT))
    from model_utils.prm_model import PRM_MODEL
    import gpu_fit_worker_v4_7 as frozen
    import checkpoint_slices_v4_6_1 as slices
    class Body(torch.nn.Module):
        def __init__(self):
            super().__init__();self.config=SimpleNamespace(hidden_size=1536,summary_dropout_prob=0.0,is_encoder_decoder=False)
            self.lm_head=torch.nn.Linear(1,1);self.prepare_inputs_for_generation=lambda *a,**k:None
        def forward(self,**kwargs):
            context,_=qwen.eager_attention_forward(module,q,k,v,mask(32,q.dtype,True),128**-0.5)
            return SimpleNamespace(hidden_states=(context.reshape(1,32,1536),),logits=torch.zeros(1,32,7,dtype=torch.float16),loss=None)
    class CPUOnly(frozen.Engine):
        def forward(self,length):
            with torch.inference_mode():_,_,values=self.model(input_ids=torch.ones(1,32,dtype=torch.long),return_probs=True,use_cache=False)
            diagnostics.check(bool(torch.isfinite(values).all().item()) and bool(((values>=0)&(values<=1)).all().item()),'invalid_reward_values')
            return {'valid':True}
    checkpoint=a.output_dir/'synthetic_head.pt'
    torch.save({'v_head.summary.weight':torch.full((1,1536),0.001,dtype=torch.bfloat16),
                'v_head.summary.bias':torch.zeros(1,dtype=torch.bfloat16)},checkpoint)
    identity=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    artifact={'id':'B001','checkpoint_file_private':str(checkpoint),'checkpoint_file_sha256':identity,'checkpoint':slices.archive_metadata(checkpoint)}
    for repaired in (False,True):
        dest=a.output_dir/('wrapper_repaired' if repaired else 'wrapper_original');dest.mkdir()
        model=PRM_MODEL(Body());model.is_peft_model=False
        factory=repair.engine_class(CPUOnly,dest,None) if repaired else diagnostics.engine_class(CPUOnly,dest,None)
        engine=factory({'models_private':{'artifacts_private':[artifact]}})
        engine.restore_condition_head(model,False);model.v_head.half();model.eval();engine.model=model
        if repaired:
            with repair.Projection():assert engine.forward(32)=={'valid':True}
        else:
            try:engine.forward(32)
            except ValueError as exc:assert str(exc)=='invalid_reward_values'
            else:raise AssertionError('nonfinite original rewards were accepted')
        doc=json.loads((dest/'forward_stages_private.json').read_text())
        assert doc['validation']['frozen_validation_passes']==repaired
        if repaired:assert doc['attention_score_arithmetic_changed'] and not doc['checkpoint_weights_changed']
        else:assert not doc['weights_or_precision_changed']
        assert all(json.loads((dest/'head_restoration_private.json').read_text())['exact_expected_conversion'].values())
        assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==identity
    results['actual_frozen_wrapper_strict_head_and_unchanged_reward_guard']=True
    summary={'schema':'arabicprm-attention-score-synthetic-v4.15','results':results,
        'torch':torch.__version__,'transformers':transformers.__version__,'source_sha256':repair.QWEN_SHA256,
        'real_model_operations':0,'laptop_score_overflow_proven':False,'real_model_fit_demonstrated':False}
    with (a.output_dir/'summary.json').open('x') as f:json.dump(summary,f,sort_keys=True,indent=2)
    print('ATTENTION SCORE REPAIR PASSED:',len(results),'synthetic checks; no real model operation.')


if __name__=='__main__':main()
