"""Audit the trial log and regenerate the numerical results. No extra packages."""
from collections import Counter
from pathlib import Path
import argparse
import json
import math
import statistics

from study import BANDS, TASKS, PUSH, digest, load_plan, records

ROOT=Path(__file__).resolve().parent


def lower_bound(wins,n,alpha=.005):
    """Clopper–Pearson one-sided lower confidence limit by binomial inversion."""
    if not 0<=wins<=n or not n or not 0<alpha<1:
        raise ValueError('invalid binomial argument')
    if not wins:
        return 0.
    if wins==n:
        return alpha**(1/n)
    terms=[(i,math.log(math.comb(n,i))) for i in range(wins,n+1)]
    lo,hi=0.,1.
    for _ in range(55):
        p=(lo+hi)/2
        if p in (lo,hi):
            break
        lp,lq=math.log(p), math.log1p(-p)
        upper=math.fsum(math.exp(c+i*lp+(n-i)*lq) for i,c in terms)
        if upper<alpha:
            lo=p
        else:
            hi=p
    return (lo+hi)/2


def mcnemar(gains,losses):
    """Two-sided exact conditional test on discordant pairs only."""
    total=gains+losses
    numerator=2*sum(math.comb(total,i) for i in range(min(gains,losses)+1))
    return min(1., numerator/(1<<total))


def quantiles(values):
    # Inverse empirical CDF, without interpolation.
    if not values:
        return None
    values=sorted(values)
    return dict(min=values[0],median=statistics.median(values),
                p95=values[math.ceil(.95*len(values))-1],max=values[-1])


def cell(rows,primary=False):
    n=len(rows)
    wins=[r for r in rows if r['passed']]
    count=len(wins)
    result=dict(n=n,passed=count,rate=count/n,
                missed=dict(sorted(Counter(r['reason'] for r in rows if not r['passed']).items())),
                pass_seconds=quantiles([r['seconds'] for r in wins]),
                pass_max_error_mm=quantiles([r['max_error_mm'] for r in wins]))
    if primary:
        result.update(lower=lower_bound(count,n),above_99=(100*count>99*n))
    if all('push_mm' in r for r in rows):
        result['displacement_mm']=quantiles([r['push_mm'] for r in rows])
    if all('moves' in r for r in rows):
        result['episodes_per_action']=dict(sorted(Counter(m for r in rows for m in set(r['moves'])).items()))
    if wins and 'remaining_deg' in wins[0]:
        result['pass_remaining_deg']=quantiles([r['remaining_deg'] for r in wins])
    return result


def paired(old,new):
    if len(old)!=len(new):
        raise ValueError('missing paired trial')
    table=Counter()
    for a,b in zip(old,new):
        if any(a[k]!=b[k] for k in ('seed','mode','task','impulse_tick','origin_mm','force_N','item')):
            raise ValueError('intervention mismatch for '+a['seed'])
        table[a['passed'],b['passed']]+=1
    common,neither=table[True,True],table[False,False]
    gains,losses=table[False,True],table[True,False]
    return dict(original=cell(old),release=cell(new),
                same_input=len(old),same_displacement=sum(a.get('push_mm')==b.get('push_mm')
                    and 'push_mm' in a for a,b in zip(old,new)),
                both=common,only_release=gains,only_original=losses,neither=neither,
                difference_pp=round((gains-losses)*100/len(old),6),
                mcnemar_two_sided=mcnemar(gains,losses))


def summary(path,out):
    plan=load_plan(path)
    if out.with_suffix(out.suffix+'.plan').read_text().strip()!=digest(path):
        raise ValueError('log does not match plan')
    rows=records(plan,out)
    if plan['bytes']!=(ROOT/'sim/policy.py').stat().st_size:
        raise ValueError('wrong policy size')
    g=plan['group_seeds']
    cells={}
    for task,objects in zip(TASKS,(4,4,2,1,1),strict=True):
        cells[task]={}
        for mode in ('stock','shift5'):
            trials=[rows[(mode,task,'release',s)] for s in g[task]]
            for r in trials:
                if mode=='shift5' and len(r['offset_mm'])!=objects:
                    raise ValueError('wrong number of shifts')
                if r['passed'] and task==PUSH and r['push_mm']<25:
                    raise ValueError('implausible disturbance')
            cells[task][mode]=cell(trials,True)
    stress={}
    for mode in ('double','double_reverse'):
        old,new=([rows[(mode,PUSH,p,s)] for s in g['double']] for p in ('original','release'))
        for r in old+new:
            if 'push_step' in r and (r['push_step']!=r['impulse_tick'] or r['push_index']!=r['item']):
                raise ValueError('intervention not recorded consistently')
        stress[mode]=paired(old,new)
    for seed in g['double']:
        a,b=(rows[(m,PUSH,'original',seed)] for m in stress)
        if (any(a[k]!=b[k] for k in ('item','origin_mm','impulse_tick')) or
                a['force_N']!=[b['force_N'][0],-b['force_N'][1]]):
            raise ValueError('Y reversal inconsistent for '+seed)
    primary=[v for groups in cells.values() for v in groups.values()]
    failures=[]
    for r in rows.values():
        if r['passed'] or r['policy']!='release':
            continue
        failure={k:r[k] for k in ('mode','task','seed','reason','seconds','push_mm','push_target','item','moves') if k in r}
        if r['mode'] in stress:
            a=rows[(r['mode'],r['task'],'original',r['seed'])]
            failure['original']='pass' if a['passed'] else a['reason']
        failures.append(failure)
    return dict(protocol=plan['protocol'],runs=len(rows),unique_seeds=plan['n']*len(BANDS),
                policy_bytes=plan['bytes'],policy_sha256=plan['sha256']['sim/policy.py'],
                plan_sha256=digest(path),log_sha256=digest(out),
                primary_passed=sum(v['passed'] for v in primary),
                primary_n=sum(v['n'] for v in primary),
                primary_min_lower=min(v['lower'] for v in primary),
                primary_all_above_99=all(v['above_99'] for v in primary),
                alpha_per_test=.005,primary=cells,stress=stress,release_failures=failures)


def print_table(report):
    print(report['runs'],'trials verified with',report['unique_seeds'],'distinct seeds')
    for task,groups in report['primary'].items():
        for mode,v in groups.items():
            print(f"{task:17s} {mode:7s} {v['passed']:4d}/{v['n']}   simultaneous LCB {100*v['lower']:.5f}%")
    for mode,v in report['stress'].items():
        print(mode,v['original']['passed'],'->',v['release']['passed'],
              'added',v['only_release'],'lost',v['only_original'],'failed both',v['neither'],
              'exact p',v['mcnemar_two_sided'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,default=ROOT/'results/plan.json')
    p.add_argument('--log',type=Path,default=ROOT/'results/trials.jsonl')
    p.add_argument('--out',type=Path,default=ROOT/'results/summary.json')
    p.add_argument('--check',action='store_true',help='compare to the existing summary without changing it')
    args=p.parse_args()
    result=summary(args.plan,args.log)
    print_table(result)
    if args.check:
        if result!=json.loads(args.out.read_text()):
            raise SystemExit('summary differs')
        print('Summary matches the log.')
    else:
        args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
