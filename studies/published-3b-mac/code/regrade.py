"""Re-identify the enabled suite's 54 prompts, decode IDs, recompute repetition and primary verdicts without inference."""
import json,sys
from pathlib import Path
s=Path(__file__).resolve().parents[1];l=s/'upstream/labs'; sys.path[:0]=[str(l/'local_mac_lab/pillar2_lab'),str(l/'unified_smooth_lab')];import eval_rcm_m5 as e
import u7_pinned
q=e.qpg;d=Path(sys.argv[1]);tok=e.load_qwen4_tokenizer(d/'cold-inputs');it=iter(map(json.loads,(d/'cold-transcripts.jsonl').read_text().splitlines()));res=json.loads((d/'cold-results.json').read_text());count=0
user=lambda x:dict(role='user',content=x)
def step(msgs,cap,tools=None):
 global count
 r=next(it);count+=1; ids=r['ids'];rep=q.compute_token_rep4(ids);txt=tok.decode(ids,skip_special_tokens=True).strip(); assert q.encode_qwen4_chat_ids(tok,msgs,tools=tools,reasoning_effort='off')==r['prompt'] and txt==r['text'] and rep==r['r4'] and len(ids)<=cap;return txt,rep,ids,r['stop']
for _,x,_ in e.ARITH8_SUITE:step([user(x)],32)
for c in e.SOCRATIC_9_SUITE:
 m=[dict(role=a,content=b) for a,b in c['turns']];cap=c['max_tok'];k=c['id'];
 if k=='Seating_Twist':m.insert(1,dict(role='assistant',content=step(m[:1],cap)[0]))
 t,r,ids,_=step(m,cap);assert e.grade_socratic_item(k,t,r,len(ids),cap)['pass']==res['socratic_rows'][k]['pass']
for c in e.NATIVE_TOOL_SUITE:step([user(c['q'])],128,q.NATIVE_TOOLS_SCHEMA if c['tools'] else None)
for c in e.GLK64_SUITE:
 t,r,ids,stop=step([user(c['q'])],64);assert q.grade_trivia_claim_first(t,c,gen_ids=ids,stop_reason=stop,tok=tok)['bucket']==res['glk64']['rows'][c['id']]['bucket']
for _,x,_ in e.ENTITY_COPY_6_SUITE:step([user(x)],32)
for c in e.OOD_UNSCRIPTED_8:
 t,r,ids,stop=step([user(c['q'])],c['max_tok']);
 if c['id']=='OOD6_Bicycle_Fluency': assert u7_pinned._grade_ood_item(c['id'],t,r)==res['reviewer_bicycle']['passed']
assert count==54 and next(it,None) is None;print('54/54 prompt IDs, decoded texts and repetition scores matched; core labels, GLk buckets and bicycle verdict regraded.')
