"""Run the full analysis from the raw data in data/raw (scripts 03-21, in order).
The download scripts (01, 02) are not run: the raw files they produced are included in data/raw/comtrade.
Usage: python code/run_all.py            (about 6-10 hours on two CPU cores; the randomization scripts dominate)"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = sorted(p.name for p in HERE.glob("[0-2][0-9]_*.py") if p.name[:2] not in ("01", "02"))
for s in SCRIPTS:
    t0 = time.time()
    print(f"--> {s}", flush=True)
    r = subprocess.run([sys.executable, s], cwd=HERE)
    if r.returncode:
        sys.exit(f"{s} failed")
    print(f"    done in {time.time() - t0:.0f} s", flush=True)
