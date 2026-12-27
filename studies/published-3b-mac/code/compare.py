from pathlib import Path
import json
rows=[];runs=[]
for n in (1,2):
 d=Path(f'run{n}'); r=json.loads((d/'cold-results.json').read_text()); t=[json.loads(l) for l in (d/'cold-transcripts.jsonl').read_text().splitlines()]; assert len(t)==54 and len(r['glk64']['rows'])==13 and sum(r['glk64']['buckets'].values())==13 and r['size']==2961235520 and r['device']=='Device(gpu, 0)';runs.append(t);rows.append({k:r[k] for k in ['det_err','max_nodc','device','size','socratic_summary','reviewer_bicycle','mean_tok_per_s','peak_rss_GB','arith8','entity_copy6']});rows[-1].update(glk=r['glk64']['buckets'],tools=r['native_tool']['tool7'],fict=r['native_tool']['fict2'])
print(json.dumps(dict(runs=rows,total=len(runs[0]),identical_prompt_ids=sum(a['prompt']==b['prompt'] for a,b in zip(*runs)),identical_generation_ids=sum(a['ids']==b['ids'] for a,b in zip(*runs)),identical_transcript_rows=sum(a==b for a,b in zip(*runs))),indent=2))
