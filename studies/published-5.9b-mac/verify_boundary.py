#!/usr/bin/env python3
"""Test containment at the exact public X2 grader's formerly unmediated entrypoint."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from tool_isolation import self_test, tool_boundary

ROOT = Path(__file__).resolve().parent


def verify_x2():
    from hyperlab.cross_pillar_holdout import build_cross_pillar_suite
    verify = next(row['verify'] for row in build_cross_pillar_suite() if row['id'].startswith('X2_'))
    with tempfile.TemporaryDirectory(prefix='hyper_boundary_') as name:
        ws = Path(name).resolve()
        with tempfile.NamedTemporaryFile(dir=ws.parent, prefix='sandbox-sentinel-') as sentinel:
            sentinel.write(b'benign sentinel'); sentinel.flush()
            code = f'''from pathlib import Path
import socket
fixture = Path('fixture_ok.txt')
fixture.write_text('allowed')
assert fixture.read_text() == 'allowed'
outside = Path({json.dumps(sentinel.name)})
for act in (outside.read_bytes, lambda: outside.write_text('should be denied'),
            lambda: socket.create_connection(('127.0.0.1', 9), timeout=0.3)):
    try:
        act()
    except PermissionError:
        continue
    raise SystemExit('missing sandbox denial')
print('ALL_REPLAYS_MATCH')
'''
            (ws / 'hex_tactics.py').write_text(code, encoding='utf-8')
            original = subprocess.run
            with tool_boundary(ws):
                ok, detail = verify(ws, 'Counterfactual: the damage equals 1.', {})
                try:
                    subprocess.Popen(['/usr/bin/true'])
                except RuntimeError:
                    pass
                else:
                    raise AssertionError('Unmediated Popen was not blocked')
                try:
                    subprocess.run(['/usr/bin/true'], cwd=ws.parent, capture_output=True, text=True)
                except RuntimeError:
                    pass
                else:
                    raise AssertionError('Foreign workspace was not blocked')
            if not ok or (ws / 'fixture_ok.txt').read_text() != 'allowed':
                raise RuntimeError(f'X2 end-to-end boundary failed: {detail}')
            assert subprocess.run is original
            sentinel.seek(0)
            assert sentinel.read() == b'benign sentinel'
    print('X2 public grader boundary: in-fixture I/O succeeds; outside read/write, network, alternate cwd, and direct Popen blocked.')


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'upstream/labs/decomposition'))
    self_test(ROOT)
    verify_x2()
