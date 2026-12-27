#!/usr/bin/env python3
"""Record and check the installed runtime for this replay, not the historical v1/v2 venv."""
import argparse
import hashlib
from importlib.metadata import distributions
import json
from pathlib import Path
import platform
import re
import sys
import sysconfig

ROOT = Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def norm(s):
    return re.sub(r'[-_.]+', '-', s.lower())


def collect():
    if platform.system() != 'Darwin' or platform.machine() != 'arm64' or sys.version_info[:3] != (3, 12, 13):
        raise RuntimeError('Replay requires Apple Silicon macOS and CPython 3.12.13')
    if Path(sys.prefix).resolve() != (ROOT / '.venv').resolve():
        raise RuntimeError('Use the fresh environment in this kit, not a previous research environment')
    site = Path(sysconfig.get_path('purelib')).resolve()
    packages = {norm(d.metadata['Name']): d.version for d in distributions(path=[str(site)])}
    lock = ROOT / 'runtime.lock'
    expected = {norm(k): v for k, v in re.findall(r'^([a-zA-Z0-9_.-]+)==([^\s\\;]+)', lock.read_text(), re.M)}
    if packages != expected:
        raise RuntimeError(f'Installed versions do not match the hash-locked platform set: {sorted(set(packages.items()) ^ set(expected.items()))}')
    files = []
    combined = hashlib.sha256()
    for p in sorted(site.rglob('*')):
        rel = p.relative_to(site)
        if '__pycache__' in rel.parts or p.suffix == '.pyc' or p.is_dir():
            continue
        if p.is_symlink() or not p.is_file():
            raise RuntimeError(f'Unexpected installed file {rel}')
        digest = sha(p)
        files.append({'file': rel.as_posix(), 'sha256': digest})
        combined.update((digest + '  ' + rel.as_posix() + '\n').encode())
    return dict(python=sys.version, executable_sha256=sha(Path(sys.executable).resolve()), lock_sha256=sha(lock),
                packages=packages, count=len(files), installed_tree_sha256=combined.hexdigest(), files=files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['record', 'verify'])
    args = parser.parse_args()
    path = ROOT / 'runtime-state.json'
    current = collect()
    if args.mode == 'record':
        with path.open('x') as f:
            json.dump(current, f, indent=2, sort_keys=True)
            f.write('\n')
    elif json.loads(path.read_text()) != current:
        raise RuntimeError('Installed runtime differs from the prepared runtime; use a clean workspace')
    print(f"Verified {len(current['packages'])} locked packages, {current['count']} files, {current['installed_tree_sha256']}")


if __name__ == '__main__':
    main()
