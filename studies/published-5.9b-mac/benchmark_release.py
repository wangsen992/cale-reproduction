#!/usr/bin/env python3
"""Run the verified published export through a frozen, adapted upstream harness."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import time
import types

ROOT = Path(__file__).resolve().parent
MODEL = (ROOT / 'model').resolve()
DECOMP = ROOT / 'upstream/labs/decomposition'
SMOKE = 'Compute (17 * 29) - 43 step by step, then state the final integer.'

def hash_file(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + '\n')

def add_jsonl(path, obj):
    with open(path, 'a') as f:
        f.write(json.dumps(obj, sort_keys=True, ensure_ascii=True) + '\n')

def verify_inputs():
    from contract_schema import Contract
    contract = Contract.model_validate_json((ROOT / 'contract.json').read_text())
    for line in (ROOT / 'frozen.sha256').read_text().splitlines():
        expected, rel = line.split(maxsplit=1)
        if hash_file(ROOT / rel) != expected:
            raise RuntimeError(f'Frozen study input mismatch: {rel}')
    for line in (ROOT / 'suite-sources.sha256').read_text().splitlines():
        expected, rel = line.split(maxsplit=1)
        if hash_file(ROOT / rel) != expected:
            raise RuntimeError(f'Frozen suite input mismatch: {rel}')
    hashes = {}
    for line in (ROOT / 'published-release.SHA256SUMS').read_text().splitlines():
        expected, name = line.split()
        path = MODEL / name
        if path.is_symlink() or not path.is_file() or hash_file(path) != expected:
            raise RuntimeError(f'Published release checksum mismatch: {name}')
        hashes[name] = expected
    if not (MODEL / 'core_meta.json').is_file() or len(hashes) != 21:
        raise RuntimeError('Manifest incomplete')
    return contract, hashes

def inspect_fixture(workspace):
    files = {}
    total = 0
    for path in workspace.rglob('*'):
        st = path.lstat()
        if path.is_symlink() or not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode)):
            raise RuntimeError('Unsafe fixture path after tool call')
        if path.is_dir():
            continue
        total += st.st_size
        if st.st_nlink != 1 or total > 256 * 1024 or len(files) >= 200:
            raise RuntimeError('Fixture growth or hardlink limit exceeded')
        files[str(path.relative_to(workspace))] = path
    return files

def register_benchmark(official_tok, out):
    import encoding_qwen4
    import nt_caveman_eval as caveman
    from hyperlab import circuit_microscope, cross_pillar_holdout, hyper_arena, merge_6b_vector_lab
    from tool_isolation import self_test, tool_boundary
    from verify_boundary import verify_x2
    from arena_cache_compat import attach, self_test as cache_self_test

    self_test(out)
    verify_x2()
    cache_self_test()
    attach(hyper_arena)
    # Public release includes the parser; the upstream arena's original import points at a separate Topia checkout.
    topia = types.ModuleType('topia')
    protocol = types.ModuleType('topia.protocol')
    topia.protocol = protocol
    protocol.encoding_qwen4 = encoding_qwen4
    sys.modules.update({'topia': topia, 'topia.protocol': protocol,
                        'topia.protocol.encoding_qwen4': encoding_qwen4})

    class TokAdapter:
        effort = 'low'
        stop_ids = official_tok.stop_ids
        def encode_chat(self, msgs, tools=None, **kw):
            return list(official_tok.chat_encoder.render_tokens(msgs, tools, reasoning_effort=self.effort, **kw))
        def decode(self, ids, **kw):
            if kw.get('skip_special_tokens'):
                special = set(official_tok.special_to_id.values())
                ids = [x for x in ids if x not in special]
            return official_tok.decode(ids)
        def control_id(self, name):
            ids = official_tok.tokenize_segment(name, allow_special=True)
            if len(ids) != 1:
                raise ValueError(f'Expected one control token: {name}')
            return ids[0]
        def tokenize_segment(self, text, *, allow_special=False):
            return official_tok.tokenize_segment(text, allow_special=allow_special)

    # Undefined in this public arena function, but reports explicitly label greedy/no-seed.
    hyper_arena.temperature, hyper_arena.top_p, hyper_arena.seed = 0.0, 0.95, None
    original_finalize = hyper_arena.finalize_session_turn

    def capture_finalize(sess, gen_ids, text, stop_reason, ple_rows, dt_step, **kwargs):
        turn_id = f"{sess.task['id']}:{sess.turn + 1}"
        pids = kwargs['tok'].encode_chat(sess.msgs, tools=sess.active_tools,
                                         add_generation_prompt=True, preserve_thinking=True)
        if sess.cached_ids[:len(pids)] != pids:
            raise RuntimeError(f'Arena prompt/cached token mismatch: {turn_id}')
        add_jsonl(out / 'arena-tokens.jsonl', dict(id=turn_id, prompt_ids=pids,
                                                   gen_ids=gen_ids, text=text, stop=stop_reason))
        dispatch = kwargs['dispatch_fn']
        def checked(workspace, *args):
            inspect_fixture(workspace)
            with tool_boundary(workspace):
                result = dispatch(workspace, *args)
            inspect_fixture(workspace)
            return result
        kwargs['dispatch_fn'] = checked
        return original_finalize(sess, gen_ids, text, stop_reason, ple_rows, dt_step, **kwargs)

    hyper_arena.finalize_session_turn = capture_finalize

    def protector(task):
        task = dict(task)
        verify = task['verify']
        def capture_verify(ws, reply, result):
            from base64 import b64encode
            files = {p: b64encode(path.read_bytes()).decode() for p, path in inspect_fixture(ws).items()}
            add_jsonl(out / 'grader-inputs.jsonl', dict(id=task['id'], files_base64=files,
                                                      final_reply=reply, result=result))
            with tool_boundary(ws):
                verdict = verify(ws, reply, result)
            inspect_fixture(ws)
            return verdict
        task['verify'] = capture_verify
        return task

    vv = [protector(t) for t in caveman.build_caveman_suite_v2()]
    xx = [protector(t) for t in cross_pillar_holdout.build_cross_pillar_suite()]
    return TokAdapter(), hyper_arena, circuit_microscope, merge_6b_vector_lab, caveman, vv, xx

def run_short_suite(e, arena, microscope, trivia, out, micro_batch):
    m = microscope.build_3axis_probes()
    h = trivia._get_ht_probes()
    assert len(m) == 18 and len(h) == 6
    for kind, probes, batch in [('micro', m, micro_batch), ('trivia', h, 6)]:
        path = out / f'{kind}.jsonl'
        for i in range(0, len(probes), batch):
            group = probes[i:i+batch]
            pids = [e.tok.encode_chat(p.get('msgs') or [{'role': 'user', 'content': p.get('q')}],
                                      tools=p.get('tools'), add_generation_prompt=True, preserve_thinking=True)
                    for p in group]
            caps = [int(p['max_tok']) if kind == 'micro' else 96 for p in group]
            rows = arena.generate_batch_prefix_shared(e, pids, caps, repeat_loop_k=8, enable_mtp_tail=False)
            assert len(rows) == len(group)
            for p, pid, row in zip(group, pids, rows):
                text = row['text']
                grade = (microscope.check_3axis_probe(p, text) if kind == 'micro' else
                         trivia.classify_trivia_3bucket(text.strip().split('</think>', 1)[-1].strip(), p['leak']))
                add_jsonl(path, dict(id=p['id'], axis=p.get('axis'), prompt_ids=pid, gen_ids=row['gen_ids'],
                                     text=text, stop=row['stop_reason'], grade=grade))
                print(kind, p['id'], grade, row['stop_reason'], flush=True)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--part', choices=['short', 'v12', 'x6'], required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=False, exist_ok=False)
    contract, hashes = verify_inputs()
    sys.path[:0] = [str(MODEL), str(DECOMP)]
    import mlx.core as mx
    import run as official
    assert Path(official.__file__).resolve() == MODEL / 'run.py'
    assert os.environ['HF_HUB_OFFLINE'] == '1' and os.environ['TRANSFORMERS_OFFLINE'] == '1'
    assert mx.metal.is_available() and mx.default_device() == mx.gpu
    mx.set_cache_limit(128 * (1 << 20))
    write_json(out / 'environment.json', dict(
        model=str(MODEL), files=hashes, platform=platform.platform(), python=sys.version,
        chip=subprocess.check_output(['/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip(),
        git=contract.source_rev, hf=contract.hf_rev, mlx_device=str(mx.default_device()),
        metal=mx.device_info(), packages={k: importlib.metadata.version(k) for k in ('mlx', 'mlx-lm', 'mlx-vlm', 'tiktoken')},
        part=args.part, pid=os.getpid(), contract_sha256=hash_file(ROOT / 'contract.json'),
        runtime_state_sha256=hash_file(ROOT / 'runtime-state.json')))
    t0 = time.perf_counter()
    model, tok, meta = official.load_standalone_core(MODEL)
    load_s = time.perf_counter() - t0
    print(f'Loaded release in {load_s:.3f}s', flush=True)
    write_json(out / 'load.json', dict(load_s=load_s, load_peak_rss_gib=official._peak_rss_gib(),
                                      active_gib=mx.get_active_memory() / (1 << 30),
                                      routed_bits=meta['moe_bits'], layers=len(model.language_model.layers),
                                      total_B=meta['budget']['total_B']))
    if args.part == 'short':
        pid = tok.encode_chat([{'role': 'user', 'content': SMOKE}])
        gen, stats = official.generate_reply(model, tok, pid, max_tokens=256, temp=0, stream=False)
        write_json(out / 'smoke.json', dict(prompt=SMOKE, prompt_ids=pid, gen_ids=gen, text=tok.decode(gen), **stats))
    tok2, arena, micro, trivia, caveman, vv, xx = register_benchmark(tok, out)
    e = types.SimpleNamespace(model=model.language_model, tok=tok2, ple=None, effort='low')
    if args.part == 'short':
        run_short_suite(e, arena, micro, trivia, out, contract.micro_batch)
    else:
        tasks = vv if args.part == 'v12' else xx
        assert len(tasks) == (12 if args.part == 'v12' else 6)
        caveman.build_caveman_suite_v2 = lambda: tasks
        report = arena.run_caveman_v2_continuous(e, tag=args.part, model_label='published_hf_4bit',
                                                 max_turns=contract.max_turns, max_step_tokens=contract.max_step_tokens,
                                                 max_ctx_tokens=contract.max_ctx_tokens,
                                                 enable_mtp_tail=False, save_report=False, verbose=True)
        report['replay'] = {'study': contract.study, 'initial_batch': len(tasks), 'tool_boundary': contract.tool_boundary}
        write_json(out / f'{args.part}.json', report)
    write_json(out / 'finish.json', dict(peak_rss_gib=official._peak_rss_gib(), peak_mlx_gib=mx.get_peak_memory() / (1 << 30)))

if __name__ == '__main__':
    main()
