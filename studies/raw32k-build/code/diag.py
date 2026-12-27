"""Preserve upstream child stderr and synthetic fixture before TemporaryDirectory cleanup. No grader changes."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import mlx.core as mx
from mlx_rcm_runtime import run_smoke

mx.set_default_device(mx.gpu)
original = subprocess.run

def traced(argv, **opts):
    if isinstance(argv,list) and len(argv)==3 and argv[:2]==[sys.executable,'-c'] and 'SUBPROCESS_OK' in argv[2]:
        matches = re.findall(r"Path\('([^']+/smoke_mlx_rcm.safetensors)'\)", argv[2]); assert len(matches)==1
        folder=Path(matches[0]).parent; dest=Path('fixture').resolve(); shutil.copytree(folder,dest)
        Path('child.py').write_text(argv[2].replace(str(folder),str(dest)))
        try:
            out=original(argv,**opts)
        except subprocess.CalledProcessError as exc:
            Path('nested.stderr').write_text(exc.stderr or ''); Path('nested.stdout').write_text(exc.stdout or '');raise
        Path('nested.stdout').write_text(out.stdout);return out
    return original(argv,**opts)
subprocess.run=traced
run_smoke()
