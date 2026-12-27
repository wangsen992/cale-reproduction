import ast,hashlib,sys,os,json,runpy,platform,importlib.metadata as md
from pathlib import Path
import mlx.core as mx
from mlx_rcm_runtime import load_cold_standalone_mlx_rcm
from eval_rcm_m5 import GLK64_SUITE
import inspect
S=Path(__file__).resolve().parents[1];p=Path.cwd();u=S/'upstream/labs/unified_smooth_lab/exp_u7_ultragen_pyramid_bf16.py'
def fn(path):return ast.dump(next(x for x in ast.parse(path.read_text()).body if getattr(x,'name',None)=='_grade_ood_item'))
assert fn(u)==fn(S/'code/u7_pinned.py');assert mx.metal.is_available() and len(GLK64_SUITE)==13
files={}
for f in sorted(list((p/'out').glob('*'))+list((p/'cold-inputs/tokenizer-compat').glob('*'))):
 with f.open('rb') as fd:h=hashlib.file_digest(fd,'sha256').hexdigest()
 files[f.name]=dict(path=str(f.resolve()),sha256=h)
expected=dict((Path(k).name,h) for h,k in (l.split(None,1) for l in (S/'input-sha256.txt').read_text().splitlines()));assert {k:v['sha256'] for k,v in files.items()}==expected
(p/'startup.json').write_text(json.dumps(dict(files=files,device=mx.device_info(),os=platform.platform(),python=sys.version,versions={n:md.version(n) for n in ('mlx','mlx-lm','transformers','safetensors')},loader=inspect.getfile(load_cold_standalone_mlx_rcm)),indent=2));runpy.run_path(str(S/'code/cold.py'),run_name='__main__')
