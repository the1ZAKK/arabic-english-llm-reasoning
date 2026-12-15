"""Actual frozen PRM/head path, two conditions/four lengths; synthetic CPU only."""
import argparse,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'research/prm_arabic_english'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();a.output_dir.mkdir(parents=True,exist_ok=False)
    import torch,transformers
    from transformers.models.qwen2 import modeling_qwen2 as qwen
    from model_utils.prm_model import PRM_MODEL
    import gpu_fit_worker_v4_7 as frozen
    import checkpoint_slices_v4_6_1 as slices
    import matched_diagnostics_v4_16 as matched
    import forward_diagnostics_v4_13 as diagnostic
    assert torch.__version__=='2.8.0+cpu' and transformers.__version__=='4.57.3'
    torch.manual_seed(416)
    class Body(torch.nn.Module):
        def __init__(self):
            super().__init__();self.config=SimpleNamespace(hidden_size=1536,summary_dropout_prob=0.0,is_encoder_decoder=False)
            self.lm_head=torch.nn.Linear(1,1);self.prepare_inputs_for_generation=lambda *a,**k:None
        def forward(self,input_ids=None,**kwargs):
            n=input_ids.shape[1];q=torch.full((1,12,n,128),64,dtype=torch.float16)
            k=torch.full((1,2,n,128),128,dtype=torch.float16);v=torch.full_like(k,0.25)
            mask=torch.zeros(1,1,n,n,dtype=torch.float16).masked_fill(torch.ones(n,n,dtype=torch.bool).triu(1),torch.finfo(torch.float16).min)
            context,_=qwen.eager_attention_forward(SimpleNamespace(num_key_value_groups=6,layer_idx=0,training=False),q,k,v,mask,128**-0.5)
            return SimpleNamespace(hidden_states=(context.reshape(1,n,1536),),logits=torch.zeros(1,n,7,dtype=torch.float16),loss=None)
    class CPUOnly(frozen.Engine):
        def load_tokenizer(self):
            self.inputs={n:[1]*n for n in (32,1024)}
            return {'input_ids_sha256':{str(n):frozen_digest(ids) for n,ids in self.inputs.items()},'synthetic_only':True,'vocabulary_size':151936}
        def load_condition(self,adapted):
            self.close();model=PRM_MODEL(Body());model.is_peft_model=False
            self.restore_condition_head(model,adapted);model.v_head.half();model.eval();self.model=model
            return {'condition':'adapter_nf4' if adapted else 'base_nf4','head_restored_strictly':True,'historical_training_pairing_verified':False}
        def forward(self,n):
            ids=torch.tensor([self.inputs[n]],dtype=torch.long)
            with torch.inference_mode():_,_,values=self.model(input_ids=ids,return_probs=True,use_cache=False)
            diagnostic.check(bool(torch.isfinite(values).all().item()) and bool(((values>=0)&(values<=1)).all().item()),'invalid_reward_values')
            return {'length':n,'batch_size':1,'input_ids_sha256':frozen_digest(self.inputs[n]),'rewards_finite_and_in_unit_interval':True}
        def close(self):self.model=None
    from gpu_fit_v4_7 import digest as frozen_digest
    artifacts=[];hashes={}
    for key,prefix,value in (('B001','v_head.summary.',0.001),('H002','summary.',0.002)):
        path=a.output_dir/(key+'.pt')
        torch.save({prefix+'weight':torch.full((1,1536),value,dtype=torch.bfloat16),prefix+'bias':torch.zeros(1,dtype=torch.bfloat16)},path)
        h=hashlib.sha256(path.read_bytes()).hexdigest();hashes[str(path)]=h
        artifacts.append({'id':key,'checkpoint_file_private':str(path),'checkpoint_file_sha256':h,'checkpoint':slices.archive_metadata(path,prefix)})
    report=a.output_dir/'matched';report.mkdir();plan={'models_private':{'artifacts_private':artifacts}}
    expected={'input_ids_sha256':{str(n):frozen_digest([1]*n) for n in (32,1024)},'synthetic_only':True,'vocabulary_size':151936}
    engine=matched.engine_class(CPUOnly,report,expected)(plan);assert engine.load_tokenizer()==expected
    rows=[];original=qwen.eager_attention_forward
    for adapted in (False,True):
        loaded=engine.load_condition(adapted);condition='adapter' if adapted else 'base'
        expected_weight=0.002 if adapted else 0.001
        assert torch.equal(engine.model.v_head.summary.weight.detach(),torch.full((1,1536),expected_weight,dtype=torch.bfloat16).half())
        for length in (32,1024):
            result=engine.forward(length);assert result['condition']==condition and result['matched_input_ids_sha256']==expected['input_ids_sha256'][str(length)]
            assert qwen.eager_attention_forward is original
            directory=report/'conditions'/condition/('forward_'+str(length))
            doc=json.loads((directory/'forward_stages_private.json').read_bytes())
            assert doc['validation']['frozen_validation_passes'] and doc['attention_score_arithmetic_changed']
            arithmetic=json.loads((directory/'attention_arithmetic_private.json').read_bytes())
            assert arithmetic['spec']=='qwen2-eager-fp32-scores-mask-sentinels-v4.15'
            assert all(e['all_finite'] for e in arithmetic['events'] if e['tensor_role'] not in ('additive_mask','scores_after_mask'))
            rows.append({'condition':condition,'tokens':length,'finite_unit_rewards':True,'same_v4_15_attention':True})
        for name,key in (('head_restoration_private.json','exact_expected_conversion'),('head_after_final_cast_private.json','exact_expected_fp16_conversion')):
            assert all(json.loads((report/'conditions'/condition/name).read_bytes())[key].values())
    engine.close();assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
    summary={'kind':'matched_frozen_wrapper_synthetic_cpu_v4.16','cases':rows,'strict_original_and_saved_heads':True,
        'matched_token_ids':True,'checkpoint_bytes_unchanged':True,'real_model_operations':0,'real_gpu_fit_demonstrated':False,
        'NF4_real_load_tested':False,'independent_human_labels':0,'controlled_scoring_cells':0}
    with (a.output_dir/'summary.json').open('x') as f:json.dump(summary,f,sort_keys=True,indent=2)
    print('MATCHED DIAGNOSTICS PASSED: four synthetic condition/length forwards, strict saved heads, unchanged v4.15 attention; no real model operations.')


if __name__=='__main__':main()
