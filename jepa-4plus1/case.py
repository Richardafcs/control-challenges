"""Inspect an arbitrary JEPA start under paired external pushes, without a viewer."""
import argparse
import json

from bench import PUSH, Copula, Policy, run


def trial(seed,policy,scale,reverse):
    history=[]
    previous=None
    def observe(k,m,d,a):
        nonlocal previous
        state=(a.phase,a.i)
        if state==previous:
            return
        previous=state
        if a.phase not in {'approach','sweep','drag','via','flip','recover','done'}:
            return
        event=dict(time=k/500,phase=a.phase)
        if a.phase!='done' and a.i>=0:
            idx=19+a.i
            event.update(letter='JEPA'[a.i],xyz_mm=(d.xpos[idx]*1000).round(3).tolist(),
                         normal_z=round(float(d.xmat[idx,8]),5))
        history.append(event)
    r=run(PUSH,seed,policy,force=scale,reverse=reverse,observe=observe)
    r['seed']=str(seed)
    return dict(score=r,events=history)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seed',type=int,nargs='?',default=20007)
    p.add_argument('--reverse',action='store_true',help='reverse only the Y force component')
    p.add_argument('--standard',action='store_true',help='use standard force magnitude')
    p.add_argument('--json',action='store_true')
    opt=p.parse_args()
    if opt.seed<0:
        p.error('expected a nonnegative seed')
    pair={name:trial(opt.seed,policy,1 if opt.standard else 2,opt.reverse)
          for name,policy in [('original',Copula),('release',Policy)]}
    if opt.json:
        print(json.dumps(pair,indent=2,allow_nan=False))
        return
    print('JEPA',opt.seed,'|',('1x' if opt.standard else '2x'),('Y reversed' if opt.reverse else 'original direction'))
    for label,record in pair.items():
        r=record['score']
        print(f"\n{label}   {r.get('reason','PASS')}   {r['seconds']:.3f} s")
        if 'item' in r:
            print('push', 'JEPA'[r['item']], 'at', r['impulse_tick']/500, 's',
                  '|',r.get('push_mm','?'),'mm')
        for ev in record['events']:
            print(f"{ev['time']:7.3f}  {ev['phase']:10} {ev.get('letter',' '):1}   "
                  f"{str(ev.get('xyz_mm','')):32} {ev.get('normal_z','')}")


if __name__=='__main__':
    main()
