"""Check a second way of applying the same force, in temporary clean run trees.

Unlike bench.run, the subprocesses here use the original start() and mj_step().
Only the right-hand side of the external-force assignment is changed in a
temporary copy of the upstream evaluator. No working-tree files are edited.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from study import PUSH, load_plan, records, digest

ROOT=Path(__file__).resolve().parent
CORE=['sim/eval.py','sim/env.py','sim/letters.py','assets/agilex_piper/piper.xml']
EXTRA={'mode','task','policy','origin_mm','force_N','impulse_tick','item','final_mm','moves'}


def select(plan,rows,mode):
    """First start of each target kind and first pair of each outcome kind."""
    found={}
    for s in plan['group_seeds']['double']:
        a,b=[rows[mode,PUSH,p,s] for p in ('original','release')]
        found.setdefault(a['push_target'],s)
        found.setdefault((a['passed'],b['passed']),s)
    return list(dict.fromkeys(found.values()))


def check_clean(mode,policy,seeds,rows):
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        for path in CORE:
            (work/path).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/path,work/path)
        src=ROOT/('baseline/copula.py' if policy=='original' else 'sim/policy.py')
        shutil.copyfile(src,work/'sim/policy.py')
        path=work/'sim/eval.py'
        code=path.read_text()
        exp='push * m.body_mass[19 + target] / 0.019'
        if code.count(exp)!=1:
            raise ValueError('unexpected upstream evaluator')
        factors=[2,-2] if mode=='double_reverse' else [2,2]
        path.write_text(code.replace(exp,f'({exp}) * {factors}'))
        # Isolated Python import path. Only the five copied files are needed.
        program=f"""
import sys,json
sys.path.insert(0,'sim')
from eval import trial
print(json.dumps([trial(('{PUSH}',int(s),'JEPA')) for s in {seeds!r}]))
"""
        output=subprocess.check_output([sys.executable,'-I','-c',program],cwd=work,text=True)
        actual=json.loads(output)
        for seed,r in zip(seeds,actual,strict=True):
            row=rows[mode,PUSH,policy,seed]
            expected={k:v for k,v in row.items() if k not in EXTRA}
            expected['seed']=int(expected['seed'])
            if r!=expected:
                raise ValueError(f'{mode} {policy} {seed} mismatch: {r} vs {expected}')
    return len(seeds)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,default=ROOT/'results/plan.json')
    p.add_argument('--log',type=Path,default=ROOT/'results/trials.jsonl')
    opts=p.parse_args()
    plan=load_plan(opts.plan,True)
    if opts.log.with_suffix(opts.log.suffix+'.plan').read_text().strip()!=digest(opts.plan):
        raise ValueError('wrong plan')
    rows=records(plan,opts.log)
    count=0
    for mode in ['double','double_reverse']:
        seeds=select(plan,rows,mode)
        print(mode,', '.join(seeds),flush=True)
        for policy in ('original','release'):
            count+=check_clean(mode,policy,seeds,rows)
    print(count,'isolated physics trials matched every upstream score field.')


if __name__=='__main__':
    main()
