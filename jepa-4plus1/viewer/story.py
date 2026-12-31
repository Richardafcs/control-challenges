"""Deterministic shot list for the silent results video. Run after export.py."""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work/film'
FPS,W,H=25,1440,624
STORY=[]
SHOTS={}

def reel(label,clip,count,start,speed,aim,end=None,pair=False,hold=0):
    """A camera pose is center XYZ (m), azimuth, elevation (rad), vertical span (m)."""
    last=None
    for i in range(count):
        info=dict(clip=clip,t=round(start+i/FPS*speed,5),panels=[0,1] if pair else [-1],a=aim)
        if end:
            info.update(b=end,mix=round(i/max(1,count-1),7))
        code=sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()[:14]
        name=label+'-'+code
        if name not in SHOTS:
            SHOTS[name]=dict(name=name,**info)
        last=dict(label=label,i=i,n=count,name=name,t=info['t'],speed=speed,paired=pair,clip=clip)
        STORY.append(last)
    for i in range(hold):
        STORY.append(dict(last,speed=0))

# The two development policies are still moving identically until 9.26 s.
reel('kick','sweep',35,3.40,1,[0,-.130,.038,-.27,1.106,.656],[0,-.167,.036,-.135,1.187,.60])
reel('slow','sweep',39,4.80,.5,[0,-.167,.036,-.135,1.187,.60],hold=13)
reel('side','sweep',96,9.04,1,[-.12,-.265,.045,-1.39,.49,.412],[-.111,-.221,.046,-1.04,.614,.388],True)
reel('pick','sweep',74,17.55,1.25,[-.145,-.181,.062,1.0,.55,.216],[-.079,-.112,.054,.151,.865,.243])
reel('win','sweep',1,38.8,0,[-.026,-.175,.018,-.12,1.36,.637],pair=True,hold=47)
# First held-out example of each task with the 5 mm shift.
reel('letters','jepa_arrange',60,14.15,2,[0,-.077,.056,-.52,.695,.45],[0,-.111,.036,-.009,1.29,.282])
reel('markers','marker_insert',58,6.65,1.5,[.096,-.007,.09,-.36,.498,.35],[0,-.012,.097,.24,.388,.298])
reel('bud','airpods_insert',59,2.80,1,[.134,-.027,.11,1.15,.292,.248],[.146,-.033,.047,1.41,.478,.123])
reel('cube','rubiks_turn',64,1.12,1,[0,0,.17,.771,.435,.171],[0,0,.17,.34,.313,.154])
reel('perturb','jepa_perturb',58,4.22,1,[-.044,-.083,.046,-.24,1.298,.365],[-.056,-.092,.046,.085,1.291,.357])
# First held-out reversed-push regression, shown alongside the reference.
reel('jam','regression',82,14.70,1,[-.042,-.082,.048,.082,.559,.39],[-.045,-.063,.038,-.063,.771,.347],True)
reel('loss','regression',1,38.8,0,[-.084,-.110,.008,-.18,1.336,.648],pair=True,hold=49)

if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    plan=dict(width=W,height=H,frames=list(SHOTS.values()))
    (WORK/'shots.json').write_text(json.dumps(plan,separators=(',',':')))
    print(len(SHOTS),'unique frames,',len(STORY),'timeline frames before results')
