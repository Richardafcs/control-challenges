"""Build a compact, offline recording from the live pre-step MuJoCo data.

No mesh, annotation, replay time or UI control feeds back into the simulation.
Only building a NEW mesh cache needs the optional fast-simplification package.
"""
import argparse
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench import Copula, Policy, TASKS, PUSH, env, run

ASSET_REF = '3b78155ed197a4dd19a744dafb7a1144631165bf'
URL = f'https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{ASSET_REF}/agilex_piper/assets/'
CACHE = ROOT / 'work' / 'viewer'
VIZ = ROOT / 'viewer'
PIPER = VIZ / 'meshes.json'
SCALE = 32000
EVERY = 10


def raw(a, dtype='<i2'):
    return b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode('ascii')


def fetch_assets(directory):
    fingerprints = json.loads((VIZ/'asset-sha256.json').read_text())
    directory.mkdir(exist_ok=True, parents=True)

    def get(pair):
        name, expected = pair
        dest = directory/name
        if not dest.exists():
            subprocess.run(['curl','-fsSL','--max-time','120','--retry','2','-o',dest,URL+name], check=True)
        if sha256(dest.read_bytes()).hexdigest() != expected:
            raise ValueError('Asset mismatch for '+name)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, fingerprints.items()))


def export_arm(directory):
    import fast_simplification as fs
    fetch_assets(directory)
    xml = ET.parse(env.PIPER)
    xml.find('compiler').set('meshdir',str(directory.resolve()))
    model = mj.MjModel.from_xml_string(ET.tostring(xml.getroot(),encoding='unicode'))
    meshes = []
    total = 0
    for idx in range(model.ngeom):
        geom = model.geom(idx)
        if geom.group[0] != 2:
            continue
        item = geom.dataid[0]
        addr, count = model.mesh_vertadr[item], model.mesh_vertnum[item]
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, geom.quat)
        verts = model.mesh_vert[addr:addr+count].astype('float64') @ rot.reshape(3,3).T + geom.pos
        addr, count = model.mesh_faceadr[item], model.mesh_facenum[item]
        faces = model.mesh_face[addr:addr+count].copy()
        # Weld coincident seams before reducing CAD triangle density for playback.
        xyz, inv = np.unique(np.round(verts*1e6).astype('int32'),axis=0,return_inverse=True)
        verts = xyz.astype('float64')/1e6
        faces = inv.ravel()[faces].astype('int32')
        faces = faces[np.all(np.diff(np.sort(faces,axis=1),axis=1)>0,axis=1)]
        if len(faces)>180:
            verts, faces = fs.simplify(verts,faces,target_count=max(120, round(.14*len(faces))),agg=5)
        total += len(faces)
        assert np.abs(verts).max() < .54 and len(verts) < 65536
        meshes.append([int(geom.bodyid[0]),model.mat(geom.matid[0]).name,
                       raw(np.rint(verts*60000)),raw(faces,'<u2')])
    PIPER.write_text(json.dumps(meshes,separators=(',',':'))+'\n')
    print(total, 'triangles per arm', PIPER.stat().st_size, 'bytes')


def rounded(v):
    return np.round(v,7).tolist()


def geometry(m):
    out=[]
    for idx in range(m.ngeom):
        g=m.geom(idx)
        body=int(g.bodyid[0])
        if 1<=body<=18 and g.name not in ('L7','L8','R7','R8'):
            continue
        out.append(dict(body=body, name=g.name, kind=mj.mjtGeom(g.type[0]).name[7:].lower(),
                        size=rounded(g.size), pos=rounded(g.pos), quat=rounded(g.quat)))
    return out


def capture(task,seed,policy=Policy,force=1,reverse=False,shift=0):
    frames=[]
    phases=[]
    props={}
    def observe(k,m,d,a):
        if not k:
            props.update(geoms=geometry(m), goals=a.g, bodies=m.nbody-1)
        # After a MuJoCo step, the Cartesian fields are the just-scored
        # pre-integration state. Take the t=0 sample at callback 1.
        if k%EVERY==1:
            frames.append(np.column_stack((d.xpos[1:],d.xquat[1:])))
        if not phases or (a.phase,a.i)!=(phases[-1][1],phases[-1][2]):
            phases.append([k,a.phase,int(a.i)])
    score=run(task,seed,policy,force=force,reverse=reverse,observe=observe,shift=shift)
    score['seed']=str(seed)
    data=np.rint(np.array(frames)*SCALE)
    assert abs(data).max() < 32768
    props.update(frames=raw(data), count=len(frames), phases=phases,
                 task=task, score=score, force=force, reverse=reverse, shift=shift)
    return props


def export_clips():
    plan=json.loads((ROOT/'results/plan.json').read_text())
    for p,digest in plan['sha256'].items():
        if sha256((ROOT/p).read_bytes()).hexdigest()!=digest:
            raise ValueError('frozen study mismatch '+p)
    cases = [('sweep',20007,False),('via',20013,False),
             ('drag',20016,True),('flip',20092,True),('separate',20012,True)]
    clips={}
    for title,seed,rev in cases:
        versions=[capture(PUSH,seed,cls,2,rev) for cls in (Copula,Policy)]
        a,b=(v['score'] for v in versions)
        assert not a['passed'] and b['passed']
        assert all(a[k]==b[k] for k in ('force_N','push_index','push_step','push_mm'))
        clips[title]=versions
        print(title,seed,a['reason'],b['seconds'],b['moves'],flush=True)
    trialfile=ROOT/'results/trials.jsonl'
    with trialfile.open() as f:
        first=[json.loads(next(f)) for _ in range(14)]
    for task in TASKS:
        seed=plan['group_seeds'][task][0]
        version=capture(task,int(seed),shift=5)
        r=next(d for d in first if d['mode']=='shift5' and d['task']==task)
        assert seed==r['seed'] and r['offset_mm']==version['score']['shifts_mm']
        assert all(version['score'][k]==v for k,v in r.items()
                   if k not in ('mode','task','policy','offset_mm'))
        clips[task]=[version]
        print(task,seed,version['score']['passed'],flush=True)
    # These two seeds are the first shared failure and first regression
    # under the reversed push, in the order of the frozen plan.
    rare=[('bothmiss',614098493425898056),('regression',207118928615574724)]
    with trialfile.open() as f:
        scored={(r['seed'],r['policy']):r for r in map(json.loads,f)
                if r['mode']=='double_reverse' and int(r['seed']) in dict(rare).values()}
    for title,seed in rare:
        pair=[]
        for label,cls in [('original',Copula),('release',Policy)]:
            rec=capture(PUSH,seed,cls,2,True)
            assert dict(mode='double_reverse',task=PUSH,policy=label,**rec['score'])==scored[str(seed),label]
            pair.append(rec)
        assert not pair[-1]['score']['passed']
        assert pair[0]['score']['passed']==(title=='regression')
        clips[title]=pair
        print(title,seed,pair[0]['score'].get('reason','pass'),pair[1]['score']['reason'],flush=True)
    target=CACHE/'clips.json'
    target.write_text(json.dumps(dict(scale=SCALE, rate=round(1/(env.DT*EVERY)), clips=clips,
                                     policy_bytes=plan['bytes'],sha256=plan['sha256']['sim/policy.py']),
                                ensure_ascii=False,separators=(',',':')))
    print(target, target.stat().st_size)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--assets',type=Path,default=CACHE/'assets')
    p.add_argument('--rebuild-meshes',action='store_true')
    p.add_argument('--only-meshes',action='store_true')
    a=p.parse_args()
    CACHE.mkdir(parents=True,exist_ok=True)
    if a.rebuild_meshes or not PIPER.exists():
        export_arm(a.assets)
    if not a.only_meshes:
        export_clips()
