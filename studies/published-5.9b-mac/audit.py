#!/usr/bin/env python3
"""Pure-stdlib tally and transcript comparisons; treats all outputs as data, never as code."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def check_manifest(root, manifest):
    root = root.resolve()
    for line in manifest.read_text().splitlines():
        expected, filename = line.split(maxsplit=1)
        p = (root / filename).resolve(strict=True)
        p.relative_to(root)
        with p.open('rb') as f:
            actual = hashlib.file_digest(f, 'sha256').hexdigest()
        if actual != expected:
            raise SystemExit(f'Integrity mismatch: {p.name}')


def readj(path):
    return json.loads(path.read_text())


def readlines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def inject(table, label, rows):
    work = {}
    for row in rows:
        key = row['id']
        if key in work:
            raise ValueError(f'Duplicate observed row: {key}')
        work[key] = tuple(row.get(k) for k in ('prompt_ids', 'gen_ids', 'text', 'stop', 'grade'))
    table[label] = work


def tally(directory):
    results, transcripts, verdicts = {}, {}, {}
    for side in (1, 2):
        short = directory / f'run-{side}-short'
        scores = results[str(side)] = {}
        if (short / 'smoke.json').exists():
            smoke = readj(short / 'smoke.json')
            inject(transcripts, (side, 'smoke'), [dict(smoke, id='smoke', stop=smoke['stop_reason'])])
            scores['smoke'] = {k: smoke[k] for k in ('decode_tok_s', 'peak_rss_gib', 'generated_tokens', 'stop_reason')}
        for suite in ('micro', 'trivia'):
            path = short / f'{suite}.jsonl'
            if not path.exists():
                scores[suite] = {'status': 'unmeasured'}
                continue
            rows = readlines(path)
            inject(transcripts, (side, suite), rows)
            expected = 18 if suite == 'micro' else 6
            detail = {'observed': len(rows), 'expected': expected, 'status': 'complete' if len(rows) == expected else 'partial'}
            if suite == 'micro':
                detail.update(passed=sum(bool(r['grade'][0]) for r in rows),
                              axes={axis: sum(bool(r['grade'][0]) for r in rows if r['axis'] == axis)
                                    for axis in ('read', 'write', 'trust')})
            else:
                detail['counts'] = dict(Counter(r['grade'] for r in rows))
            scores[suite] = detail
        for suite, expected in (('v12', 12), ('x6', 6)):
            path = directory / f'run-{side}-{suite}'
            if (path / 'arena-tokens.jsonl').exists():
                inject(transcripts, (side, suite), readlines(path / 'arena-tokens.jsonl'))
            if not (path / f'{suite}.json').exists():
                scores[suite] = {'status': 'unmeasured', 'recorded_turns': len(transcripts.get((side, suite), {}))}
                continue
            data = readj(path / f'{suite}.json')
            cases = {r['id']: bool(r['passed']) for r in data['rows']}
            assert len(cases) == len(data['rows']) == expected
            n = sum(cases.values())
            assert data['summary']['score_str'] == f'{n}/{expected}'
            verdicts[side, suite] = cases
            scores[suite] = {'status': 'complete', 'passed': n, 'expected': expected, 'passed_ids': sorted(k for k, v in cases.items() if v),
                             'errors': sum(int(r['n_errors']) for r in data['rows']),
                             'recovered': sum(int(r['n_recovered']) for r in data['rows'])}
            if suite == 'v12':
                row = next(r for r in data['rows'] if r['id'].startswith('V12_'))
                scores[suite]['v12_final_reply'] = row['final_reply']
    return results, transcripts, verdicts


def parity(a, b):
    shared = set(a) & set(b)
    matching = {k for k in shared if a[k] == b[k]}
    return dict(matched=len(matching), shared=len(shared), union=len(set(a) | set(b)),
                changed=sorted((set(a) | set(b)) - matching))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs', type=Path, help='Replay output to compare against packaged historical reference')
    args = p.parse_args()
    check_manifest(ROOT, ROOT / 'CONTENTS.sha256')
    ref, rt, rv = tally(ROOT / 'reference/runs')
    suites = ('smoke', 'micro', 'trivia', 'v12', 'x6')
    same = lambda table, keys: {k: parity(table[1, k], table[2, k]) for k in keys if (1, k) in table and (2, k) in table}
    summary = {'reference_scores': ref, 'reference_pair_transcripts': same(rt, suites), 'reference_pair_arena_verdicts': same(rv, ('v12', 'x6')),
               'reference_review_correction': 'V12 run 2 got the 515 s gap but explicitly named start 1145, not 1410. Auto grade 9/12 preserved; this individual correction gives 8/12 for run 2.'}
    if args.runs:
        got, gt, gv = tally(args.runs)
        summary.update(replay_scores=got, replay_pair_transcripts=same(gt, suites), replay_pair_arena_verdicts=same(gv, ('v12', 'x6')),
                       reference_vs_replay_transcripts={f'{side}:{suite}': parity(rt[side, suite], recorded) for (side, suite), recorded in gt.items() if (side, suite) in rt},
                       reference_vs_replay_arena_verdicts={f'{side}:{suite}': parity(rv[side, suite], recorded) for (side, suite), recorded in gv.items() if (side, suite) in rv})
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
