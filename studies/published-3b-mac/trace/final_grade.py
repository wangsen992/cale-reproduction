"""Close any remaining undecided constant-only fall-through function by a published base-test counterexample. Never execute model code."""
import sys,json,ast,gzip
from pathlib import Path
s=Path(__file__).resolve().parent;out=Path(sys.argv[1]);score=json.loads((out/'strict.json').read_text());rows={r['id']:r for r in map(json.loads,(out/'trace.jsonl').read_text().splitlines())};cases={r['id']:r for r in json.loads((s/'frozen.json').read_text())};hum={r['task_id']:r for r in map(json.loads,gzip.decompress((s/'HumanEval.jsonl.gz').read_bytes()).decode().splitlines())}
for r in score['rows']:
 if r['passed'] is not None:continue
 case=cases[r['id']];x=rows[r['id']];ref=hum[case['answer']];tree=ast.parse(x['text'].strip());assert len(tree.body)>=1 and isinstance(tree.body[0],ast.FunctionDef);fn=tree.body[0];assert fn.name==ref['entry_point'] and not fn.decorator_list and len(fn.args.args)==1 and not fn.args.defaults
 # All statements in function and remaining module evaluate integer literals and do nothing.
 assert all(isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and type(n.value.value) is int for n in [*fn.body,*tree.body[1:]])
 t=next(t for t in ast.walk(ast.parse(ref['test'])) if isinstance(t,ast.Assert) and isinstance(t.test,ast.Compare) and isinstance(t.test.left,ast.Call) and isinstance(t.test.left.func,ast.Name) and t.test.left.func.id=='candidate' and isinstance(t.test.ops[0],ast.Eq) and isinstance(t.test.comparators[0],ast.Constant) and type(t.test.comparators[0].value) is int)
 r.update(passed=False,detail='implicit None; fails published base test: '+ast.unparse(t))
assert len(score['rows'])==72 and all(type(r['passed']) is bool for r in score['rows']); print(json.dumps(dict(native72=sum(r['passed'] for r in score['rows']),rows=score['rows']),indent=2))
