"""One authenticated localhost client; text in, text out. No tool dispatcher."""
import json
import os
from pathlib import Path
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def backend(arm, work):
    import mlx.core as mx
    if not mx.metal.is_available():
        raise RuntimeError('Apple Metal required')
    mx.set_default_device(mx.gpu)
    if arm == '5.9b':
        path = (work/'model').resolve()
        sys.path.insert(0, str(path))
        from run import load_standalone_core, generate_reply
        model, tok, _ = load_standalone_core(path)
        def generate(p, cap):
            ids, stats = generate_reply(model, tok, p, max_tokens=cap, temp=0, stream=False)
            return tok.decode(ids), stats['stop_reason'] == 'eos'
        return lambda msgs: tok.encode_chat(msgs, reasoning_effort='off'), generate
    labs = work/'upstream/labs'
    sys.path[:0] = [str(labs/'local_mac_lab/pillar2_lab'), str(labs/'unified_smooth_lab')]
    from mlx_rcm_runtime import load_cold_standalone_mlx_rcm, load_qwen4_tokenizer
    from backbone_compress_m5 import build_remapper_from_sub_to_orig
    import qwen4_protocol_and_graders as qpg
    from safetensors import safe_open
    ckpt = work/'model/u17d_1_36l_raw32k_milestone1_sub3b_bf16.safetensors'
    with safe_open(ckpt, framework='numpy') as f:
        ids = f.get_tensor('embed_corebpe_raw.sub_to_orig').tolist()
    remap = build_remapper_from_sub_to_orig(ids, work/'tokenizer-compat/tokenizer.json')
    model, _ = load_cold_standalone_mlx_rcm(ckpt, dtype=mx.bfloat16)
    tok = load_qwen4_tokenizer(work)
    def encode(msgs):
        p = qpg.encode_qwen4_chat_ids(tok, msgs, reasoning_effort='off')
        if len(remap.encode_orig_ids_to_sub(p)) + 512 > 8192:
            raise ValueError('raw vocabulary context exceeded')
        return p
    def generate(p, cap):
        out = model.generate_greedy(p, max_new_tokens=cap, stop_ids=qpg.QWEN4_STOP_IDS, remapper=remap)
        return tok.decode(out['gen_ids'], skip_special_tokens=True), out['stop_reason'] == 'eos'
    return encode, generate


def serve(arm, work, state):
    key = os.environ.pop('CALE_CHAT_KEY')
    encode, generate = backend(arm, work)
    model_id = 'cale-' + arm
    class API(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def do_POST(self):
            if self.path != '/v1/chat/completions': return self.send_error(404)
            if not secrets.compare_digest(self.headers.get('Authorization',''), 'Bearer '+key): return self.send_error(403)
            try:
                n = int(self.headers['Content-Length'])
                if not 0 < n <= 131072: raise ValueError()
                req = json.loads(self.rfile.read(n)); msgs = []
                if req['model'] != model_id or req.get('tools'): raise ValueError()
                for m in req['messages']:
                    role, text = m['role'], m['content']
                    if role in ('system','developer'): continue  # exclude Pi wrapper instructions
                    if role not in ('user','assistant'): raise ValueError()
                    if isinstance(text,list):
                        if not all(p['type']=='text' for p in text): raise ValueError()
                        text = ''.join(p['text'] for p in text)
                    if not isinstance(text,str): raise ValueError()
                    msgs.append(dict(role=role,content=text))
                if not msgs or msgs[-1]['role']!='user': raise ValueError()
                p = encode(msgs); cap = min(512,int(req.get('max_completion_tokens') or req.get('max_tokens') or 512))
                if cap<1 or len(p)+cap>8192: raise ValueError()
            except (ValueError,TypeError,KeyError): return self.send_error(400,'Invalid text request or context limit')
            try: text,eos = generate(p,cap)
            except Exception: return self.send_error(500,'Local inference failed')
            reason='stop' if eos else 'length'
            base=dict(id='chatcmpl-local',created=int(time.time()),model=model_id)
            if req.get('stream'):
                choices=[dict(index=0,delta=dict(role='assistant',content=text),finish_reason=None),dict(index=0,delta={},finish_reason=reason)]
                body=''.join('data: '+json.dumps(dict(base,object='chat.completion.chunk',choices=[c]))+'\n\n' for c in choices)+'data: [DONE]\n\n'; typ='text/event-stream'
            else:
                body=json.dumps(dict(base,object='chat.completion',choices=[dict(index=0,message=dict(role='assistant',content=text),finish_reason=reason)]));typ='application/json'
            data=body.encode();self.send_response(200);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    with HTTPServer(('127.0.0.1',0),API) as http:
        config=dict(providers={'cale-local':dict(api='openai-completions',baseUrl=f'http://127.0.0.1:{http.server_port}/v1',apiKey='$CALE_CHAT_KEY',models=[dict(id=model_id,contextWindow=8192,maxTokens=512,input=['text'],reasoning=False)])})
        tmp=state/'models.tmp';tmp.write_text(json.dumps(config));tmp.replace(state/'models.json');http.serve_forever()

if __name__=='__main__':
    serve(sys.argv[1],Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
