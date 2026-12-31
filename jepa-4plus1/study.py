"""Freeze a seed plan, run or resume it, and verify that all expected records exist."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

import mujoco as mj
import numpy as np
from bench import TASKS, PUSH, Copula, Policy, run
from sim import eval as grader
from eval import shifted

ROOT = Path(__file__).resolve().parent
FILES = ('sim/policy.py', 'sim/eval.py', 'sim/env.py', 'sim/letters.py',
         'assets/agilex_piper/piper.xml', 'eval/shifted.py', 'baseline/copula.py',
         'bench.py', 'study.py', 'requirements.txt')
BANDS = (*TASKS, 'double')
# Well outside both our development seeds and the original published plans.
LOW, HIGH = 1 << 54, 1 << 60


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint():
    return {p: digest(ROOT / p) for p in FILES}


def freeze(dest, n):
    if n < 1:
        raise ValueError('need at least one trial')
    try:
        git = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT,
                                      stderr=subprocess.DEVNULL, text=True).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        git = None
    files = fingerprint()
    size = (ROOT / 'sim/policy.py').stat().st_size
    if size > 5000:
        raise ValueError('raw policy exceeds 5000 bytes')
    sample = random.SystemRandom().sample(range(LOW, HIGH), n * len(BANDS))
    # Decimal strings retain the full integer even in a JavaScript reader.
    groups = {name:[str(s) for s in sample[i*n:(i+1)*n]] for i,name in enumerate(BANDS)}
    plan = {'protocol': 1, 'word': 'JEPA', 'n': n, 'git': git,
            'created_utc': datetime.now(timezone.utc).isoformat(),
            'bytes':size, 'sha256':files, 'mujoco':mj.__version__,
            'numpy':np.__version__, 'python':platform.python_version(),
            'group_seeds':groups}
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.open('x') as f:
        json.dump(plan, f, indent=2)
        f.write('\n')
    print('plan', digest(dest), 'policy bytes', size, 'trials', n*14, flush=True)


def load_plan(path, check_runtime=False):
    plan = json.loads(path.read_text())
    if plan['sha256'] != fingerprint():
        raise ValueError('the policy, simulator or study differs from the plan')
    if check_runtime and (plan['mujoco'],plan['numpy']) != (mj.__version__,np.__version__):
        raise ValueError('restore the pinned MuJoCo and NumPy versions')
    n = plan['n']
    if plan['word']!='JEPA' or plan['protocol']!=1 or list(plan['group_seeds'])!=list(BANDS):
        raise ValueError('wrong protocol')
    seeds = {int(s) for group in plan['group_seeds'].values() for s in group}
    if (n<1 or any(len(a)!=n for a in plan['group_seeds'].values()) or
        len(seeds)!=n*len(BANDS) or not all(LOW<=s<HIGH for s in seeds)):
        raise ValueError('seed plan is inconsistent')
    return plan


def jobs(plan):
    # Round-robin across strata. The double-push factorial uses common starts.
    for idx in range(plan['n']):
        for task in TASKS:
            seed = plan['group_seeds'][task][idx]
            for mode in ('stock','shift5'):
                yield (mode, task, 'release', seed)
        seed = plan['group_seeds']['double'][idx]
        for mode in ('double','double_reverse'):
            for policy in ('original','release'):
                yield (mode,PUSH,policy,seed)


def evaluate(job):
    mode,task,name,seed = job
    s = int(seed)
    if mode == 'stock':
        r = grader.trial((task, s, 'JEPA'))
    elif mode == 'shift5':
        r = shifted.run((task, s, 5.0))
        assert r.pop('task') == task
    else:
        cls = Copula if name=='original' else Policy
        r = run(task,s,cls,force=2,reverse=mode=='double_reverse')
    assert r.pop('seed') == s
    return {'mode':mode,'task':task,'policy':name,'seed':seed,**r}


def key(r):
    return tuple(r[k] for k in ('mode','task','policy','seed'))


def records(plan, path, allow_partial=False):
    expected = list(jobs(plan))
    rows = {}
    if path.exists():
        with path.open() as f:
            for i,l in enumerate(f):
                r = json.loads(l)
                if (i>=len(expected) or key(r)!=expected[i] or type(r.get('passed')) is not bool
                    or ('reason' in r)==r['passed'] or not 0<r['seconds']<=38.8):
                    raise ValueError(f'bad, duplicate or out-of-order row {i+1}')
                if r['mode']=='shift5':
                    if not np.allclose(np.linalg.norm(r['offset_mm'],axis=1),5,atol=1e-10,rtol=0):
                        raise ValueError(f'wrong offset in row {i+1}')
                rows[key(r)] = r
    if not allow_partial and len(rows)!=len(expected):
        raise ValueError(f'incomplete: {len(rows)}/{len(expected)}')
    return rows


def execute(path, out, workers):
    plan=load_plan(path, True)
    out.parent.mkdir(exist_ok=True,parents=True)
    stamp = out.with_suffix(out.suffix+'.plan')
    if not stamp.exists() and not out.exists():
        stamp.write_text(digest(path)+'\n')
    if stamp.read_text().strip()!=digest(path):
        raise ValueError('cannot append to runs from other plans')
    rows=records(plan, out, allow_partial=True)
    pending=list(jobs(plan))[len(rows):]
    start=time.monotonic()
    print(f'{len(rows)} existing, {len(pending)} remaining, {workers} workers',flush=True)
    with out.open('a') as f, ProcessPoolExecutor(workers) as pool:
        for i, r in enumerate(pool.map(evaluate, pending, chunksize=2),1):
            print(json.dumps(r,separators=(',',':'),allow_nan=False),file=f,flush=True)
            if not r['passed']:
                print('MISS', key(r), r.get('reason'), flush=True)
            if i % 140 == 0 or i==len(pending):
                elapsed=time.monotonic()-start
                print(f'{i+len(rows)}/{14*plan["n"]}  {elapsed:.1f}s  {i/elapsed:.2f} trials/s',flush=True)
    load_plan(path, True)
    check(path,out)


def check(path,out):
    plan=load_plan(path)
    if out.with_suffix(out.suffix+'.plan').read_text().strip()!=digest(path):
        raise ValueError('trial log belongs to another plan')
    rows=records(plan,out)
    print('All records present:',len(rows), 'SHA-256',digest(out))
    for k,count in sorted(Counter((*key(r)[:3],r.get('reason','pass')) for r in rows.values()).items()):
        print(*k,count)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','run','check'])
    p.add_argument('plan',type=Path)
    p.add_argument('--n',type=int,default=1000)
    p.add_argument('--out',type=Path)
    p.add_argument('--jobs',type=int,default=min(os.cpu_count() or 1,4))
    a=p.parse_args()
    if a.action=='freeze':
        freeze(a.plan,a.n)
    elif not a.out:
        p.error('--out required')
    elif a.action=='run':
        execute(a.plan,a.out,a.jobs)
    else:
        check(a.plan,a.out)
