"""Cross-check the study, development history and self-contained replay.

By default, re-run each condition once and all release failures in the pinned
physics engine. Use --logs-only to skip re-simulation.
"""
import argparse
from base64 import b64decode
from collections import Counter
import gzip
from io import BytesIO
from zipfile import ZipFile
from viewer.bundle import MEMBERS, PREFIX
import json
from pathlib import Path
import re

from study import evaluate, jobs, key, load_plan, records, PUSH
from summarize import print_table, summary

ROOT=Path(__file__).resolve().parent


def check(value,text):
    if not value:
        raise ValueError(text)


def development(path):
    rows={}
    counts=Counter()
    for line in path.read_text().splitlines():
        r=json.loads(line)
        p=r['policy']
        k=(p,r['reverse'],r['seed'])
        check(k not in rows,'duplicate development run')
        check(type(r['reverse'])==type(r['passed'])==bool,'invalid episode flag')
        rows[k]=r
        counts[k[:2]]+=r['passed']
    groups=[('original',False),('original',True),('sweep',False),('waypoint',False),
            ('release',False),('release',True)]
    check(set(rows)=={(p,rev,k) for p,rev in groups for k in range(20000,20100)},'development group missing')
    for (policy,rev,seed),record in rows.items():
        base=rows['original',rev,seed]
        for field in ('force_N','origin_mm','item','impulse_tick'):
            check(record[field]==base[field],f'{field} differs for seed {seed}')
    print('Development pass counts:',dict(counts))
    return rows


def replay(report,rows,history,plan):
    html=(ROOT/'media/replay.html').read_text()
    blob=re.search(r'<script id="data"[^>]*>([^<]+)</script>',html)
    check(blob is not None,'missing offline recording')
    data=json.loads(gzip.decompress(b64decode(blob.group(1),validate=True)))
    check(data['policy'].encode()==(ROOT/'sim/policy.py').read_bytes(),'wrong offline policy download')
    with ZipFile(BytesIO(b64decode(data['bundle'],validate=True))) as archive:
        check(set(archive.namelist())=={PREFIX+x for x in MEMBERS},'wrong bundle layout')
        for name,path in MEMBERS.items():
            check(archive.read(PREFIX+name)==(ROOT/path).read_bytes(),'stale offline file '+path)
    check(report==data['summary'],'replay statistics are stale')
    check((data['sha256'],data['policy_bytes'])==(report['policy_sha256'],report['policy_bytes']),'different release')
    check(data['meshes']==json.loads((ROOT/'viewer/meshes.json').read_text()),'different meshes')
    check(len(data['clips'])==12,'missing recording')
    misses=[r for r in report['release_failures'] if r['mode']=='double_reverse']
    first={'bothmiss':next(r['seed'] for r in misses if r['original']!='pass'),
           'regression':next(r['seed'] for r in misses if r['original']=='pass')}
    seen=0
    for code,clips in data['clips'].items():
        for idx,c in enumerate(clips):
            score=c['score']
            seed=score['seed']
            check(len(b64decode(c['frames'],validate=True))==c['bodies']*14*c['count'],'bad frame size')
            check(0<=score['seconds']-(c['count']-1)/data['rate']<=1/data['rate']+.002001,'recording has the wrong duration')
            if len(clips)==1:
                check(c['shift']==5 and seed==plan['group_seeds'][code][0],'wrong start for '+code)
                ref=rows['shift5',code,'release',seed]
                check(ref['offset_mm']==score['shifts_mm'],'wrong shift vector')
                check(all(score[k]==v for k,v in ref.items() if k not in ('mode','task','policy','offset_mm')),
                      'different outcome for '+code)
            else:
                version=('original','release')[idx]
                check(c['force']==2,'wrong force scale')
                if code in first:
                    check(c['reverse'] and seed==first[code],'wrong failure case')
                    ref=rows['double_reverse',PUSH,version,seed]
                    check(dict(mode='double_reverse',policy=version,task=PUSH,**score)==ref,'different failure')
                else:
                    ref=history[version,c['reverse'],int(seed)]
                    check(dict(score,seed=int(seed),policy=version,reverse=c['reverse'])==ref,'different development score')
            seen+=1
    check(seen==19,'wrong number of tracks')
    print('Offline viewer: all',seen,'tracks correspond to the archived outcomes.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--logs-only',action='store_true')
    opts=p.parse_args()
    root=ROOT/'results'
    plan=load_plan(root/'plan.json',not opts.logs_only)
    rows=records(plan,root/'trials.jsonl')
    report=summary(root/'plan.json',root/'trials.jsonl')
    check(report==json.loads((root/'summary.json').read_text()),'published summary is stale')
    print_table(report)
    history=development(root/'development.jsonl')
    replay(report,rows,history,plan)
    if opts.logs_only:
        return
    choices=dict.fromkeys(list(jobs(plan))[:14]+[key(r) for r in rows.values()
                                             if r['policy']=='release' and not r['passed']])
    for job in choices:
        result=evaluate(job)
        check(result==rows[job],f'physics replay differs for {job}. Verify versions, platform, and log.')
    print(len(choices),'simulations reproduced exactly, including all release misses.')


if __name__=='__main__':
    main()
