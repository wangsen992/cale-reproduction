"""Compare primary decisions, exact token transcripts and (when provided) artifact bytes separately."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent; d=Path(sys.argv[1]); ref=root/'reference'
def load(p):return json.loads(p.read_text())
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
keys='Seating_Base Seating_Twist Nerva_Cut Python_7x2 Python_Slice OpenBook_Veyra'.split()
def score(r):
 labels=[r['socratic_rows'][k]['pass'] for k in keys]; bicycle=r['reviewer_bicycle']['passed'];assert all(type(x) is bool for x in labels+[bicycle]);return labels,bicycle
r=load(d/'cold-results.json');a=load(ref/'cold-results.json');tr=read(d/'cold-transcripts.jsonl');orig=read(ref/'cold-transcripts.jsonl');assert len(tr)==len(orig)==32 and r['det_err']==r['max_nodc']==0 and r['size']==2961235520 and 'gpu' in r['device'];labels,bike=score(r)
report=dict(labels=dict(zip(keys,labels)),core6=sum(labels),bicycle=bike,target_met=sum(labels)>=3 and bike,same_case_verdicts_as_018=score(a)==score(r),same_prompt_ids_as_018=all(x['prompt']==y['prompt'] for x,y in zip(orig,tr)),same_generation_ids_as_018=all(x['ids']==y['ids'] for x,y in zip(orig,tr)),same_stop_reasons_as_018=all(x['stop']==y['stop'] for x,y in zip(orig,tr)))
if (d/'out').is_dir():
 p,=(d/'out').glob('*.safetensors');h=hashlib.sha256();
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(8<<20),b''):h.update(chunk)
 report.update(checkpoint_sha256=h.hexdigest(),same_checkpoint_as_018=h.hexdigest()==(ref/'export.sha256').read_text().split()[0]); m,=(d/'out').glob('*.manifest.json');m=load(m);target=load(ref/'upstream-manifest.json');report['manifest_differences']=[k for k in sorted(set(m)|set(target)) if k not in ('export_s','file') and m.get(k)!=target.get(k)]
print(json.dumps(report,indent=2));assert report['same_prompt_ids_as_018'],'prompt mismatch; not a like-for-like comparison'
