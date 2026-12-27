#!/usr/bin/env python3
"""Launch two new processes per selected suite; never overwrite a previous run."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

from audit import check_manifest
from contract_schema import Contract

ROOT = Path(__file__).resolve().parent


def run_command(args, env, logfile, seconds):
    with logfile.open('x') as f:
        with subprocess.Popen(args, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, start_new_session=True) as process:
            try:
                return process.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                return 124
            except KeyboardInterrupt:
                os.killpg(process.pid, signal.SIGINT)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['short', 'v12', 'x6'], action='append', help='Select suites; default all')
    parser.add_argument('--output', type=Path, default=ROOT / 'replay-output', help='Fresh output directory')
    parser.add_argument('--part-timeout', type=int, default=45, choices=range(1, 46), metavar='MINUTES')
    args = parser.parse_args()
    check_manifest(ROOT, ROOT / 'CONTENTS.sha256')
    contract = Contract.model_validate_json((ROOT / 'contract.json').read_text())
    if Path(sys.prefix).resolve() != (ROOT / '.venv').resolve() or not (ROOT / 'prepared.ok').is_file():
        raise RuntimeError('Run prepare.sh, then use this kit’s .venv/bin/python')
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    home, scratch = output / 'empty-home', output / 'scratch'
    for directory in (home, scratch):
        directory.mkdir(mode=0o700)
    env = {'PATH': f'{ROOT}/.venv/bin:/usr/bin:/bin:/usr/sbin', 'HOME': str(home), 'TMPDIR': str(scratch),
           'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'PYTHONDONTWRITEBYTECODE': '1',
           'TOKENIZERS_PARALLELISM': 'false', 'PYTHONNOUSERSITE': '1'}
    python_cmd = [sys.executable, '-u']
    if run_command(python_cmd + ['runtime_stamp.py', 'verify'], env, output / 'runtime-check.log', 600) != 0:
        raise RuntimeError('Runtime integrity check failed; no inference executed')
    suites = list(dict.fromkeys(args.suite or contract.parts))
    failures = []
    for repeat in range(1, contract.repetitions + 1):
        for suite in suites:
            tag = f'run-{repeat}-{suite}'
            print('Starting', tag, flush=True)
            status = run_command(python_cmd + ['benchmark_release.py', str(output / tag), '--part', suite],
                                 env, output / f'{tag}.log', 60 * args.part_timeout)
            with (output / 'status.jsonl').open('a') as f:
                f.write(json.dumps(dict(run=repeat, part=suite, exit=status, utc=datetime.now(timezone.utc).isoformat()))+'\n')
            if status:
                failures.append(tag)
                if not (output / tag / 'load.json').exists():
                    raise SystemExit(f'{tag} failed before model load; see the log. Aborting remaining parts.')
    status = run_command(python_cmd + ['audit.py', '--runs', str(output)], env, output / 'comparison.json', 600)
    if status or failures:
        raise SystemExit(f'Incomplete: failed parts {failures}, audit exit {status}. See {output}.')
    print(f'All selected parts complete. Comparison: {output / "comparison.json"}')


if __name__ == '__main__':
    main()
