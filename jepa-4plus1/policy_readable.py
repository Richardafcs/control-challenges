# Based on Copula Lab (MIT). See LICENSE.
from math import acos, asin, atan2, cos, hypot, pi, sin

import numpy as np

norm=np.linalg.norm
array=np.array


# One unit of h is a quarter turn from a vertical wrist. The original
# solver only used vertical and horizontal poses. Intermediate pitches
# let the pads rake an object inward or press and slide it away.
def ik(base,x,y,z,yaw=0,h=False,reach=.214):
    X,Y,Z,A=base
    x-=X
    y-=Y
    a=atan2(y,x)-asin(.0014165/hypot(x,y))
    h*=pi/2
    r=hypot(x,y)*cos(a-atan2(y,x))-reach*sin(h)
    w=z-Z-.123+reach*cos(h)
    b=.285031
    c=.251714
    t=acos(min(1,(r*r+w*w-b*b-c*c)/(2*b*c)))
    u=pi-.10095-atan2(w,r)-atan2(c*sin(t),b+c*cos(t))
    v=t-pi+.27567
    roll=a-yaw
    if X<0 and A<0: roll+=pi
    roll=(roll+pi)%(2*pi)-pi
    return [(a-A+pi)%(2*pi)-pi,u,v,0,pi/2-h-u-v+.08725,yaw if h else roll]

P=array([9,9,9,10,26,26])
D=array([.22,.28,.16,.03,.10,.045])
class Policy:
    def blocked(s,p,i):
        return any(k!=i and norm(x-s.g[i][:3])<.073 for k,x in enumerate(p))

    def __init__(s,task,b,g):
        s.task=task[0]
        s.g=g
        s.b=b
        s.Q=[]
        s.n=0
        s.phase='ready'
        s.i=-1
        s.q=array([ik(m,m[0]+(-.18 if i==0 else .18),-.052,.134) if m[3]<0 else
          ik(m,m[0]+.5*(1-2*i),0,.205,0,True,.219) for i,m in enumerate(b)])
        if s.task=='a':
            s.q=array([ik(b[0],-.15,-.09,.12),ik(b[1],.18,.225,.12)])
        if s.task=='m':s.q[:]=ik(b[0],-.31,0,.12)
        s.home=s.q.copy()
        s.f=np.full(2,.035)

    def plan(s,p,M):
        def go(phase,n,q,f=.035):
            s.Q.append((phase,n,array(q),f))
        if s.task=='r':
            s.arm=slice(None)
            x,y,z=p[0]
            def pair(t=0,dx=(-.016,.021)):
                return [ik(b,x+dx[i],y,z,-t*i,True,.219) for i,b in enumerate(s.b)]
            go('align',180,pair(0,(-.1,.1)))
            go('approach',280,pair())
            go('grasp',160,pair(),0)
            # Share the error between grip stability and final placement.
            x,y,z=(p[0]+s.g[0])/2
            go('center',220,pair(),0)
            go('turn',680,pair(1.61),0)
            go('release',190,pair(1.61))
            go('retract',240,pair(1.61,(-.1,.1)))
            go('return',300,s.home)
            s.i=0
            return
        i=s.i
        if s.task=='j':
            todo=[k for k,g in enumerate(s.g)
                  if norm(p[k]-g[:3])>.005 or min(M[k,0],M[k,8])<.998]
            def rank(k):
                return s.blocked(p,k),k==s.i and s.phase!='recover',sum(norm(x-p[k])<.071 for x in p)
            i=min(todo,key=rank,default=-1)
        else: i+=1
        if i<0: return
        s.i=i
        x,y,z=s.src=p[i].copy()
        a=atan2(M[i,3],M[i,0])
        j=s.arm=int(x>0)
        b=s.b[j]
        pen=s.task=='m'
        bud=s.task=='a'
        if pen:
            x+=.025*cos(a)
            y+=.025*sin(a)
        z+=.005*pen+.007*bud
        side=pen or bud
        X,Y,Z,*A=s.g[i]
        width=.0107 if bud else .035
        if bud:A=[]
        if s.task=='j':
            # Shape-specific contact points are expressed in local metres.
            # Reflect the pickup offset when a glyph has landed face down.
            u,v,t=A
            flip=M[i,8]<0
            if flip:v=-v
            # The finger can touch farther than a vertical pinch can lift.
            # Sweep inwards, retract, then get a fresh grasp from the pose.
            if y<-.285:
                x+=min(0,u)
                for dy,ht,n in [(y-.058,.08,380),(y-.058,.007,190),(-.25,.007,550),(-.25,.086,200)]:
                    go('sweep',n,ik(b,x,dy,ht,0,.43,.226),.004)
                go('return',310,s.home[j])
                return
            x+=u*cos(a)-v*sin(a)
            y+=u*sin(a)+v*cos(a)
            # Use the long stroke to topple an edge-standing letter.
            # Open space by friction before trying to pinch a crowded stroke.
            edge=abs(M[i,8])<.5
            if edge:x,y=p[i,:2]+.012*M[i,[1,4]]
            near=edge or hypot(x-b[0],y-b[1])<.108
            jam=i>=2 and any(k!=i and norm(p[i]-o)<.075 and o[1]<p[i,1]+.021 for k,o in enumerate(p))
            if near or jam:
                if jam:x,y=p[i,:2]+M[i].reshape(3,3)[:2,:2]@([.018,.026] if i==2 else [0,.032])
                l=.079 if jam else -.064
                for dy,h,n in [(0,.065,320),(0,.010,215),(l,.010,280),(l,.070,175)]:
                    go('drag',n,ik(b,x,y+dy,h,0,-.21,.226),.003)
                go('return',310,s.home[j])
                return
            X+=u
            Y+=v
            z+=.010
            Z+=.010
            t%=pi
            if j and t:t-=pi
            a+=t
            A=[t]
            width=.011
        pick=lambda dz:ik(b,x,y,z+dz,a)
        drop=lambda dz:ik(b,X,Y,Z+dz+.025*pen,*A,h=side,reach=.214+.005*pen+.0077*bud)
        s.above=array(pick(.084))
        go('approach',350,s.above,width)
        go('lower',185,pick(0),width)
        go('grasp',225,pick(0),0)
        go('lift',235,pick(.106 if pen else .084),0)
        def finish(p):
            nonlocal X
            # Roll a face-down letter above a clear patch and let it settle.
            # This is a simulated recovery, not a hardware drop procedure.
            if s.task=='j' and flip:
                target=ik(b,(2*j-1)*.32,-.235,.47,0,1.28)
                go('flip',620,target,0)
                go('release',255,target)
                go('return',410,s.home[j])
                return
            if s.task=='j' and s.blocked(p,i):
                X+=.28*(2*j-1)-s.g[i][0]
            # Crossing between the bases on a direct arc can hit the idle arm.
            if s.task=='j' and y>.17:
                go('via',325,ik(b,0,.055,.12,a),0)
            go('transfer',580 if side else 370,drop(.134 if side else .084),0)
            if bud:go('align',210,drop(.039),0)
            go('place',225,drop(.002),0)
            go('release',215,drop(.002),width)
            go('retract',200,drop(.15 if pen else .084),width)
            go('return',310,s.home[j])
        s.finish=finish

    def step(s,q,v,p,M):
        if s.phase in ('approach','lower','grasp') and s.task=='j' and norm(p[s.i]-s.src)>.013:
            s.Q=[('recover',350,s.home[s.arm],.035)]
            if s.phase!='approach':
                s.Q.insert(0,('recover',200,s.above,.035))
            s.n=0
        if not s.Q and s.phase=='lift':
            s.finish(p)
        if not s.Q and (s.i+1<len(s.g) or s.task=='j'):
            s.plan(p,M)
        old=s.q.copy()
        if s.Q:
            phase,n,d,f=s.Q[0]
            if not s.n:
                s.start=s.q[s.arm].copy()
                s.n=n
            s.phase=phase
            s.n-=1
            r=s.n/n
            s.q[s.arm]=d+(s.start-d)*r*r*(3-2*r)
            s.f[s.arm]=f
            if not s.n: s.Q.pop(0)
        else: s.phase='done'
        a=q[:16].reshape(2,8)[:,:6]
        w=v[:16].reshape(2,8)[:,:6]
        u=(s.q-old)*500
        ctrl=s.q+P*(s.q-a)+D*(u-w)+u*[.0625,.0625,.0625,.125,.15,.15]
        return np.column_stack((ctrl,s.f)).ravel()
