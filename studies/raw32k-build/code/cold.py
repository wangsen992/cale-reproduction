"""Teacher-free benchmark using the v2-format MLX implementation on the allocated CUDA GPU."""
import hashlib
import json
import math
import os
import sys
from pathlib import Path
import numpy as np
from safetensors import safe_open
import mlx.core as mx
mx.set_default_device(mx.gpu)
from eval_rcm_m5 import evaluate_mlx_model, load_qwen4_tokenizer, load_cold_standalone_mlx_rcm
from backbone_compress_m5 import build_remapper_from_sub_to_orig
from exp_u7_ultragen_pyramid_bf16 import _grade_ood_item
import qwen4_protocol_and_graders as qpg

ckpt, = Path('out').glob('*.safetensors')
ref=json.loads(Path('upstream-manifest.json').read_text()); man=json.loads(ckpt.with_suffix('.manifest.json').read_text())
for key in ['format','vocab_mode','v_sub','router_mode','quantization','ple_enabled','core_kinds','core_layer_params','total_real_bf16_params']:
    assert man[key]==ref[key],key
assert man['text_config']['kept_orig_layers']==ref['text_config']['kept_orig_layers']
with safe_open(ckpt,framework='numpy') as f:
    count=sum(math.prod(f.get_slice(k).get_shape()) for k in f.keys() if f.get_slice(k).get_dtype() in {'BF16','F16','F32','F64'})
    assert count==2961235520
    ids=f.get_tensor('embed_corebpe_raw.sub_to_orig'); assert len(np.unique(ids))==32768 and ids.min()>=0 and ids.max()<man['text_config']['vocab_size']
    np.testing.assert_array_equal(ids,f.get_tensor('lm_head_corebpe_raw.sub_to_orig'))
    for k in ['embed_corebpe_raw.weight','lm_head_corebpe_raw.weight']:
        assert f.get_slice(k).get_shape()==[32768,2048] and f.get_slice(k).get_dtype()=='BF16'
model,_=load_cold_standalone_mlx_rcm(ckpt,dtype=mx.bfloat16)
tok=load_qwen4_tokenizer(Path('cold-inputs')); remap=build_remapper_from_sub_to_orig(ids.tolist(),Path('cold-inputs/tokenizer-compat/tokenizer.json'))
orig=model.generate_greedy
bicycle={}
from ultragen_corpus_and_ood import OOD_UNSCRIPTED_8
item=next(o for o in OOD_UNSCRIPTED_8 if o['id']=='OOD6_Bicycle_Fluency'); target=qpg.encode_qwen4_user_ids(tok,item['q'],reasoning_effort='off')
def capture(prompt,*args,**kwargs):
    result=orig(prompt,*args,**kwargs); gen=list(map(int,result['gen_ids'])); text=tok.decode(gen,skip_special_tokens=True).strip(); r4=qpg.compute_token_rep4(gen)
    with open('cold-transcripts.jsonl','a') as f: f.write(json.dumps(dict(prompt=list(map(int,prompt)),ids=gen,text=text,r4=r4,stop=result['stop_reason']))+'\n')
    if list(prompt)==list(target): bicycle.update(text=text,r4=r4,passed=bool(_grade_ood_item(item['id'],text,r4)))
    return result
model.generate_greedy=capture
res=evaluate_mlx_model(model,tok,remapper=remap,run_glk64=False,run_tools=False,run_ood=True)
assert bicycle and res['det_err']==0 and res['max_nodc']==0
res['reviewer_bicycle']=bicycle; res['size']=count; res['device']=str(mx.default_device())
Path('cold-results.json').write_text(json.dumps(res,indent=2))
