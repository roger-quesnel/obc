"""Run every load script in sequence (one process at a time): python3 -I tools/step4/load/run_all.py"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ['orfeo_load.py', 'ntu_load.py', 'google_load.py', 'cineca_load.py', 'lrz_load.py', 'inl_load.py',
           'frontier_load.py', 'summary.py']

for s in SCRIPTS:
    t = time.time()
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, s)], capture_output=True, text=True)
    print(f'{s}: exit {r.returncode} in {time.time() - t:.0f} s')
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-4000:])
        sys.exit(r.returncode)
