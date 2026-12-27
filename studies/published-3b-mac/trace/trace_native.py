"""Native reasoning-off 72 prompts from frozen.json, upstream batch algorithm. No generated code executed."""
from __future__ import annotations
from typing import *
import re,ast,json,os,signal,time,hashlib,sys
from pathlib import Path
import numpy as np, mlx.core as mx
from eval_rcm_m5 import load_qwen4_tokenizer,load_cold_standalone_mlx_rcm,GLK64_SUITE,qpg
from backbone_compress_m5 import build_remapper_from_sub_to_orig
from safetensors import safe_open
s=Path(__file__).resolve().parents[1]; u=s/'upstream/labs/decomposition/hyperlab'; meta=json.loads(Path(sys.argv[1]).read_text());dest=Path.cwd();
def sourcefn(f,n):
 src=f.read_text();node=next(x for x in ast.parse(src).body if getattr(x,'name',None)==n);exec(ast.get_source_segment(src,node),globals())
sourcefn(u/'hyper_mtp.py','is_exact_ngram_loop');sourcefn(u/'trace_study/standalone.py','batch');sourcefn(u/'trace_study/grade.py','logic');f=next(x for k,x in meta['files'].items() if k.endswith('.safetensors'));ck=Path(f['path']);
for entry in meta['files'].values():
 with open(entry['path'],'rb') as fd:assert hashlib.file_digest(fd,'sha256').hexdigest()==entry['sha256']
td=Path(meta['files']['tokenizer.json']['path']).parent;tok=load_qwen4_tokenizer(td);mx.set_default_device(mx.gpu);model,man=load_cold_standalone_mlx_rcm(ck,dtype=mx.bfloat16)
with safe_open(ck,framework='numpy') as sf:remap=build_remapper_from_sub_to_orig(sf.get_tensor('embed_corebpe_raw.sub_to_orig').tolist(),td/'tokenizer.json')
def add_ids(rows):return [dict(r,prompt_ids=qpg.encode_qwen4_user_ids(tok,r['prompt'],reasoning_effort='off')) for r in rows]
# Descriptive B3 workload, not the unknown prompt/timing setup behind 59 tok/s.
bench=batch(add_ids([dict(id=x['id'],prompt=x['q']) for x in GLK64_SUITE[:3]]));Path('b3.json').write_text(json.dumps(dict(rows=bench,aggregate_generated_per_wall_s=sum(r['n_gen'] for r in bench)/bench[0]['batch_seconds']),indent=2));cases=json.loads((s/'trace/frozen.json').read_text());assert len(cases)==72
with open('trace.jsonl','x') as out:
 for pack in (0,1):
  rows=add_ids([c for c in cases if c['pack']==pack]);assert len(rows)==36
  for j in (0,18):
   for r,c in zip(batch(rows[j:j+18]),rows[j:j+18]):
    txt=r['text'].split('</think>')[-1].split('<|im_end|>')[0].strip()
    if r['stop_reason']!='eos':ok,note=False,'unfinished'
    elif c['skill']!='python':ok,note=logic(c,txt)
    else:
     blocks=re.findall(r'^\s*```(?:python3?|py)?\s*\n(.*?)```',txt,re.S|re.M|re.I);code=(blocks[0] if blocks else txt).strip();names=re.findall(r'^\s*def\s+(\w+)\s*\(',c['prompt'],re.M)
     try:tree=ast.parse(code)
     except (ValueError,SyntaxError):ok,note=False,'syntax'
     else:
      if names and not any(isinstance(x,ast.FunctionDef) and x.name==names[0] for x in tree.body):ok,note=False,'missing function'
      else:ok,note=None,'requires sandboxed EvalPlus grading'
    out.write(json.dumps(dict(r,skill=c['skill'],prompt_ids=c['prompt_ids'],strict_pass=ok,detail=note))+'\n');out.flush()
