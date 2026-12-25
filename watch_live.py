"""Observe a running LR7 evaluator and snapshot finished episodes; no inference.

Use an explicit source directory. No remote uploads and no duplicate server.
When all 380 live episodes are present, run the finalization pipeline once.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
REQ={'base':90,'aa':90,'candidate':90,'fixed':90,'dev_off':10,'dev_on':10}

def counts(folder):
    out={}
    for v in REQ:
        # Episode files are atomically renamed by eval.py.
        out[v]=len(list((folder/'eval'/v/'episodes').glob('*.json')))
    return out

def step(*args):
    r=subprocess.run([sys.executable,*args],cwd=ROOT)
    if r.returncode:raise RuntimeError(f'{args[0]} exit {r.returncode}')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('--interval',type=int,default=60)
    parser.add_argument('--max-hours',type=float,default=24)
    parser.add_argument('--once',action='store_true')
    a=parser.parse_args();src=a.source.resolve()
    if src==ROOT or not (src/'eval').is_dir():parser.error('source must be a different LR7 evaluation directory')
    if a.interval<10 or a.max_hours<=0:parser.error('invalid interval or duration')
    start=time.monotonic()
    while True:
        incoming=counts(src);local=counts(ROOT)
        if any(incoming[v]<local[v] for v in REQ):raise RuntimeError('source is older than local checkpoint')
        if incoming!=local or a.once:
            step('sync_checkpoint.py',str(src))
            step('relocate.py');step('dashboard.py');step('checkpoint.py')
        current=counts(ROOT)
        print(datetime.now().isoformat(timespec='seconds'),sum(current.values()),'/380',current,flush=True)
        if all(current[v]==n for v,n in REQ.items()):
            # Trace export may finish asynchronously shortly after the last episode.
            time.sleep(10);step('sync_checkpoint.py',str(src));step('relocate.py')
            return subprocess.run([sys.executable,'finalize_lr7.py'],cwd=ROOT).returncode
        if a.once:return 0
        if time.monotonic()-start>=a.max_hours*3600:
            print('Observation window ended; saved episodes are retained.',flush=True)
            return 2
        time.sleep(a.interval)
if __name__=='__main__':raise SystemExit(main())
