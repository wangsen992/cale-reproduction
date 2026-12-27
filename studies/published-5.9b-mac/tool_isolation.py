"""Restrict upstream shell/Python child calls to the individual temporary fixture."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile


_NATIVE_POPEN = subprocess.Popen


@contextmanager
def tool_boundary(workspace):
    """Mediate pinned synchronous tool/verifier callbacks, including local imports."""
    work = Path(workspace).resolve(strict=True)
    original = {name: getattr(subprocess, name) for name in ('run', 'Popen', 'call', 'check_call', 'check_output')}
    if original['Popen'] is not _NATIVE_POPEN:
        raise RuntimeError('Nested or modified subprocess boundary')

    def blocked(*args, **kwargs):
        raise RuntimeError('Only the bounded subprocess.run interface may execute a fixture child')

    def run(args, *, cwd=None, **kw):
        if cwd is not None and Path(cwd).resolve(strict=True) != work:
            raise RuntimeError('Verifier/tool requested a different workspace')
        return sandbox_run(args, cwd=work, **kw)

    try:
        for name in original:
            setattr(subprocess, name, run if name == 'run' else blocked)
        yield
    finally:
        for name, fn in original.items():
            setattr(subprocess, name, fn)


def sandbox_run(args, *, cwd=None, capture_output=False, text=False, timeout=None, env=None, **extra):
    if extra or not (capture_output and text) or not isinstance(args, (list, tuple)):
        raise RuntimeError('Unexpected tool subprocess call contract')
    work = Path(cwd or os.getcwd()).resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    if not work.is_dir() or work.parent != temp or not work.name.startswith('hyper_'):
        raise RuntimeError('Tool subprocess requires a private per-case temporary workspace')
    cli_python = Path(os.path.abspath(sys.executable))
    args = [str(cli_python) if i == 0 and a == sys.executable else a for i, a in enumerate(args)]
    base_python = cli_python.resolve().parent.parent
    paths = ['/System', '/usr/lib', '/usr/bin', '/usr/share/locale', '/bin', str(base_python)]
    ro = ' '.join(f'(subpath {json.dumps(p)})' for p in paths)
    ws = json.dumps(str(work))
    py = json.dumps(str(cli_python))
    pycfg = json.dumps(str(cli_python.parent.parent / 'pyvenv.cfg'))
    policy = f'''(version 1) (allow default)
    (deny process-exec (require-not (require-any (subpath "/bin") (subpath "/usr/bin") (literal {py}) (literal {json.dumps(str(cli_python.resolve()))}))))
    (deny file-read-data (require-not (require-any {ro} (literal "/") (literal "/dev/null") (literal "/dev/urandom") (subpath {ws}) (literal {py}) (literal {pycfg}))))
    (deny file-write* (require-not (require-any (literal "/dev/null") (subpath {ws}))))
    (deny mach-lookup)
    (deny iokit-open)
    (deny signal)
    (deny network*)'''
    newenv = {'HOME': str(work), 'TMPDIR': str(work), 'PATH': f'{cli_python.parent}:/usr/bin:/bin',
              'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1', 'LC_ALL': 'en_US.UTF-8'}
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        with _NATIVE_POPEN(['/usr/bin/sandbox-exec', '-p', policy, '/bin/sh', '-c',
                               'ulimit -t 10; ulimit -f 16384; ulimit -n 128; exec "$@"', 'bounded', *map(str, args)],
                              cwd=work, env=newenv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                              start_new_session=True) as proc:
            try:
                proc.wait(timeout=min(timeout or 10, 10))
            finally:
                # Remove any children still attached to this process group.
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        if proc.returncode == 126 or proc.returncode == 127:
            stderr.seek(0)
            diagnostic = stderr.read(1000).decode(errors='replace')
            if 'sandbox-exec' in diagnostic:
                raise RuntimeError(f'Failed to establish fixture sandbox: {diagnostic}')
        stdout.seek(0)
        stderr.seek(0)
        return subprocess.CompletedProcess(args, proc.returncode, stdout.read(65536).decode(errors='replace'),
                                           stderr.read(65536).decode(errors='replace'))


def self_test(root):
    with tempfile.NamedTemporaryFile(dir=root) as forbidden, tempfile.TemporaryDirectory(prefix='hyper_selftest_') as ws:
        forbidden.write(b'outside workspace sentinel'); forbidden.flush()
        source = '''import socket, sys
from pathlib import Path
p = Path("allowed.txt")
p.write_text("fixture_ok")
assert p.read_text() == "fixture_ok"
for action in (lambda: Path(sys.argv[1]).read_text(), lambda: Path(sys.argv[1]).write_text("should fail"), lambda: socket.create_connection(('127.0.0.1', 9), timeout=0.3)):
    try:
        action()
    except PermissionError:
        pass
    else:
        raise SystemExit("sandbox denial missing")
print("sandbox-ok")
'''
        res = sandbox_run([sys.executable, '-c', source, forbidden.name], cwd=ws,
                          text=True, capture_output=True, timeout=5)
        if res.returncode != 0 or res.stdout.strip() != 'sandbox-ok':
            raise RuntimeError(f'Isolation self-test failed: {res!r}')
