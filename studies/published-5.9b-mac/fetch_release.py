#!/usr/bin/env python3
"""Single-copy download of the pinned public release, hash-check before loading."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'model'
BASE = ('https://huggingface.co/parkingsoman/Qwen4-35B-A3B-5.9B-Reasoning-Core-MLX'
        '/resolve/5b39047f897f55256877fd3b2c8127516fe4d198')

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def fetch(pair):
    digest, name = pair
    if Path(name).name != name:
        raise ValueError(f'Nonlocal name: {name}')
    dest = DEST / name
    if dest.exists():
        if sha(dest) != digest:
            raise ValueError(f'Existing file failed verification: {name}')
    else:
        part = dest.with_suffix(dest.suffix + '.part')
        subprocess.run(['/usr/bin/curl', '--fail', '--silent', '--show-error', '--location',
                        '--connect-timeout', '20', '--speed-limit', '2048', '--speed-time', '90',
                        '--max-time', '3600', '--continue-at', '-', '--output', str(part), f'{BASE}/{name}'], check=True)
        if sha(part) != digest:
            raise ValueError(f'Download failed verification: {name}')
        os.replace(part, dest)
    print(f'{digest}  {name}', flush=True)

def main():
    pairs = [x.split() for x in (ROOT / 'published-release.SHA256SUMS').read_text().splitlines() if x.strip()]
    DEST.mkdir(exist_ok=True)
    # Leave headroom; subtract only known destination or partial bytes, not HF cache.
    present = sum(p.stat().st_size for p in DEST.iterdir() if p.is_file())
    if shutil.disk_usage(ROOT).free < max(0, 22687987437 - present) + 8 * (1 << 30):
        raise SystemExit('Insufficient free disk after reserving 8 GiB headroom')
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch, pairs))
    (ROOT / 'download.verified').write_text(f'{len(pairs)} files matched pinned manifest\n')

if __name__ == '__main__':
    main()
