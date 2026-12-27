"""Derive strict rejections using upstream grading; no execution of generated programs."""
from pathlib import Path
import ast,json,re,sys,collections
s=Path(__file__).resolve().parents[1]; cases={c['id']:c for c in json.loads((s/'trace/frozen.json').read_text())};src=s/'upstream/labs/decomposition/hyperlab/trace_study/grade.py';tree=ast.parse(src.read_text());logic=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='logic');check=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='check_python');end=next(i for i,n in enumerate(check.body) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='group');check.body=check.body[:end]+ast.parse("return None, 'requires sandboxed EvalPlus tests'").body;exec(compile(ast.fix_missing_locations(ast.Module(body=[logic,check],type_ignores=[])),str(src),'exec'))
rows=[json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()];assert len(rows)==len(cases)==72 and set(r['id'] for r in rows)==set(cases);out=[]
for r in rows:
 c=cases[r['id']];assert r['prompt']==c['prompt'];t=r['text'].split('</think>')[-1].split('<|im_end|>')[0].strip()
 if r['stop_reason']!='eos':ok,why=False,'unfinished'
 elif c['skill']!='python':ok,why=logic(c,t)
 else:
  name=re.search(r'(?:^\s*def\s+|^Define )([A-Za-z_]\w*)',c['prompt'],re.M); assert name;ok,why=check_python({'entry_point':name[1]},t)
 out.append(dict(id=c['id'],skill=c['skill'],passed=ok,detail=why))
print(json.dumps(dict(counts=dict(collections.Counter(str(r['passed']) for r in out)),rows=out),indent=2))
