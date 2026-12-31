"""Typeset and encode the scientific animation from the 3-D frame cache."""
import argparse
import json
import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from story import W,H,FPS,ROOT,WORK,STORY

HEIGHT=810
TOP=66
END=TOP+H
POST=150
COUNT=len(STORY)+POST
INK='#112528'
PAPER='#f5f6ef'
GRAY='#516564'
WHITE='#f6faf6'
DULL='#afc9c3'
LIME='#c5f972'
MINT='#07836a'
ORANGE='#ff9b73'
CYAN='#8de6ff'
FONTS=Path(os.environ.get('FONT_DIR','/usr/share/fonts'))
CJK=FONTS/'opentype/noto'
SANS=FONTS/'truetype/open-sans'
MONO=FONTS/'truetype/dejavu'

@lru_cache(None)
def font(size,style):
    if style in ('zh','zhb'):
        weight='Regular' if style=='zh' else 'Bold'
        return ImageFont.truetype(str(CJK/f'NotoSansCJK-{weight}.ttc'),size,index=2)
    if style=='mono':
        return ImageFont.truetype(str(MONO/'DejaVuSansMono.ttf'),size)
    weight={'bold':'Bold','heavy':'ExtraBold','reg':'Regular','medium':'Semibold'}[style]
    return ImageFont.truetype(str(SANS/f'OpenSans-{weight}.ttf'),size)


def put(d,x,y,s,n=24,c=INK,f='zh',align='l'):
    # Use a stable baseline across digits and CJK glyphs.
    face=font(n,f)
    d.text((x,y+round(n*.36)),s,fill=c,font=face,anchor=align+'s')
    return d.textlength(s,font=face)


def panel(d,x,y,w,h,c,r=10):
    d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=c)


def mark(d,x,y,color):
    for i,h in enumerate([15,29,22]):
        l=x+i*11
        d.polygon([(l,y),(l+7,y),(l+7+h*.24,y-h),(l+h*.24,y-h)],fill=color)


def header(d,chapter):
    d.rectangle((0,0,W,TOP-1),fill=INK)
    mark(d,36,47,LIME)
    put(d,86,32,'JEPA  4+1',28,WHITE,'heavy')
    d.line((265,19,265,46),fill='#446361',width=2)
    put(d,290,32,chapter,22,DULL,'zh')
    put(d,W-36,32,'MuJoCo 4.2   /   双臂仿真   /   位姿输入',21,DULL,'zh','r')


def tag(d,x,y,txt,accent=WHITE):
    n=23
    size=round(d.textlength(txt,font=font(n,'zhb')))+59
    panel(d,x,y,size,47,INK,9)
    d.rounded_rectangle((x+17,y+18,x+28,y+29),radius=3,fill=accent)
    put(d,x+40,y+22,txt,n,WHITE,'zhb')


def clock(d,frame):
    t=frame['t']
    txt='%.2f s    %g×'%(t,frame['speed']) if frame['speed'] else '%.2f s'%t
    wide=round(d.textlength(txt,font=font(21,'mono')))+34
    panel(d,W-29-wide,TOP+23,wide,45,INK,8)
    put(d,W-46,TOP+45,txt,21,WHITE,'mono','r')


def captions(d,title,desc,value,unit):
    d.rectangle((0,END,W,HEIGHT),fill=PAPER)
    tw=put(d,36,END+36,title,36,INK,'zhb')
    sw=put(d,38,END+84,desc,22,GRAY,'zh')
    vw=put(d,W-36,END+36,value,33,MINT,'bold','r')
    uw=put(d,W-36,END+84,unit,21,GRAY,'zh','r')
    if max(tw+vw,sw+uw)>W-120:
        raise ValueError('captions collide for '+title)


def progress(d,n):
    d.rectangle((0,HEIGHT-6,W,HEIGHT),fill='#395553')
    d.rectangle((0,HEIGHT-6,round(W*(n+1)/COUNT),HEIGHT),fill=LIME)


def pos(frame):
    return json.loads((WORK/(frame['name']+'.json')).read_text())[0]


def distance(d,frame):
    start=next(f for f in STORY if f['label']=='slow')
    x0,y0=pos(start);x,y=pos(frame)
    y+=TOP;y0+=TOP
    norm=math.hypot(x-x0,y-y0)
    if norm<96:return
    ux,uy=(x-x0)/norm,(y-y0)/norm
    for step in range(0,round(norm)-55,17):
        d.line((x0+step*ux,y0+step*uy,x0+(step+7)*ux,y0+(step+7)*uy),fill=CYAN,width=4)
    d.ellipse((x0-7,y0-7,x0+7,y0+7),fill=CYAN)
    if frame['t']>=5.17:
        for a in (10,100,190,280):
            d.arc((x-60,y-60,x+60,y+60),a,a+55,fill=CYAN,width=4)
        panel(d,int(x+41),int((y+y0)/2)-22,168,44,INK,7)
        put(d,int(x+125),int((y+y0)/2)-1,'252.49 mm',23,CYAN,'bold','m')


def scene(index):
    f=STORY[index];label=f['label']
    canvas=Image.new('RGB',(W,HEIGHT),INK)
    with Image.open(WORK/(f['name']+'.jpg')) as bg:
        assert bg.size==(W,H)
        canvas.paste(bg,(0,TOP))
    d=ImageDraw.Draw(canvas)
    main=label in ('letters','markers','bud','cube','perturb')
    if main:
        chapter='五项留出测试   /   额外偏移 5 mm   /   各取第一局'
    elif label in ('jam','loss'):
        chapter='失败复盘   /   双倍推力反转 Y   /   留出样本'
    else:
        chapter='双倍推力对照   /   开发样本   /   种子 20007'
    header(d,chapter)
    if f['paired']:
        d.rectangle((W//2-2,TOP,W//2+1,END),fill=PAPER)
        if label=='win':
            left,right='原版    超时  38.80 s','改进版    通过  26.76 s'
        elif label=='loss':
            left,right='原版    通过  24.44 s','改进版    超时  38.80 s'
        else:
            left,right='Copula 原版    5,081 B','改进版    4,897 B'
        tag(d,27,TOP+22,left,ORANGE)
        tag(d,W//2+27,TOP+22,right,LIME)
    elif label in ('kick','slow'):
        tag(d,27,TOP+22,'两版的开局相同',CYAN)
    else:
        tag(d,27,TOP+22,'改进版    4,897 B',LIME)
    if label not in ('win','loss'):
        clock(d,f)
    if label=='slow':
        distance(d,f)
    if label in ('slow','kick'):
        captions(d,'J 被推到桌边，还能把它放回去吗？','字母刚刚摆好。第 4.81 秒，仿真器向 J 施加一次外力。','2×','标准推力的两倍')
    elif label=='side':
        captions(d,'原版直接抓，新版先把 J 拨近','两边同步。看右侧夹爪倾斜伸到 J 后方，再把它往回带。','252.49 mm','受推后测得的位移')
    elif label=='pick':
        captions(d,'重新测量位置和朝向，再下爪','拨回后，机械臂先处理 P，再回来抓 J。轨迹来自实际仿真记录。','17.15 s','开始重新接近 J')
    elif label=='win':
        captions(d,'相同的推力，两种结局','各自停在最后一帧。原版未能在时限内把 J 放回目标。','1.074 mm','新版四个字母的最大位置误差')
    elif label=='letters':
        captions(d,'把最后一个字母送到位','夹住笔画、举升，再按测得的方向转正。四个字母都要通过姿态检查。','01 / 05','JEPA 排列')
    elif label=='markers':
        captions(d,'两支笔，依次插进同一个杯子','两只手臂各负责一支笔，两支笔都要立直并触底。','02 / 05','双笔入杯')
    elif label=='bud':
        captions(d,'让单只耳机的柄落到槽底','夹住耳机，转为竖直，沿窄槽下降。夹爪碰到盒壁就会失败。','03 / 05','耳机入盒')
    elif label=='cube':
        captions(d,'左手稳住魔方，右手转动一层','这个模型只有右层可动。转回约 90°，最终角度误差要在 1° 以内。','04 / 05','魔方转面')
    elif label=='perturb':
        captions(d,'再看一次标准推力下的 J','这一局 J 被推开 30.79 毫米。它之前的夹持和举升记录会被清零。','05 / 05','受扰复位')
    elif label=='jam':
        captions(d,'恢复动作也会带来麻烦','反向双倍推力让 P 挤进 J 和 E 之间。右侧试图拨开 P，却把它翻到了背面。','2×   /   −Y','首个原版通过、新版失败的开局')
    elif label=='loss':
        captions(d,'这次，原版成功了','新版两次尝试翻转 P，没来得及重新放好。超时计入失败。','38.80 s','两版共用的时限')
    else:
        raise ValueError(label)
    progress(d,index)
    return canvas


def report_frame(n,s):
    canvas=Image.new('RGB',(W,HEIGHT),INK)
    d=ImageDraw.Draw(canvas)
    header(d,'完整留出结果   /   控制器先冻结，后抽取开局')
    d.line((38,72,W-38,72),fill='#45605e',width=2)
    put(d,49,132,'一份策略，五项仿真',43,WHITE,'zhb')
    put(d,W-50,134,'4,897 B   /   无神经网络   /   无示范数据',26,DULL,'zh','r')
    panel(d,46,188,W-92,153,'#203d3c',15)
    total=f"{s['primary_passed']:,} / {s['primary_n']:,}"
    tw=put(d,78,258,total,58,LIME,'heavy')
    put(d,100+tw,260,'局通过',24,WHITE,'zhb')
    put(d,780,237,'常规开局与额外偏移 5 mm',30,WHITE,'zhb')
    put(d,780,286,'五项任务，每项每种条件各 1,000 局',23,DULL,'zh')
    put(d,50,397,'加难实验',32,WHITE,'zhb')
    put(d,210,400,'只测 JEPA 受扰复位，每个方向共用 1,000 个开局',23,DULL,'zh')
    for k,c,x in [('原版',ORANGE,1102),('改进版',LIME,1242)]:
        panel(d,x,389,17,17,c,3);put(d,x+29,397,k,22,WHITE,'zhb')
    for i,key in enumerate(['double','double_reverse']):
        r=s['stress'][key];y=486+i*121
        put(d,52,y,'双倍推力' if not i else '双倍且反转 Y',27,WHITE,'zhb')
        put(d,52,y+38,f"提高 {r['difference_pp']:.1f} 个百分点",20,DULL,'zh')
        for j,(k,c) in enumerate([('original',ORANGE),('release',LIME)]):
            v=r[k];by=y-5+41*j
            panel(d,315,by-11,805,24,'#304948',6)
            u=max(0,min(1,(n-3-3*i)/19))
            amount=round(805*v['rate']*(1-(1-u)**3))
            if amount>3:
                panel(d,315,by-11,amount,24,c,6)
            put(d,1385,by,f"{v['passed']:,} / {v['n']:,}",28,c,'bold','r')
    d.line((46,705,W-46,705),fill='#45605e',width=2)
    put(d,48,749,'基于 Copula Lab 社区仿真与策略    ·    加力对照参考 xbsheng    ·    仅仿真验证',22,DULL,'zh')
    put(d,W-50,749,'@Trinkle23897',22,WHITE,'bold','r')
    progress(d,len(STORY)+n)
    return canvas


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--frames',type=int,nargs='+',help='preview selected indices')
    opts=ap.parse_args()
    if opts.frames:
        for idx in opts.frames:
            scene(idx).save(WORK/f'sample{idx:04d}.png')
        return
    s=json.loads((ROOT/'results/summary.json').read_text())
    assert s['primary_n']==10000 and s['runs']==14000
    assert all((WORK/(f['name']+'.jpg')).exists() for f in STORY)
    media=ROOT/'media';media.mkdir(exist_ok=True)
    scene(132).save(media/'comparison.jpg',quality=95,subsampling=0)
    target=media/'demo.mp4'
    cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W}x{HEIGHT}','-r',str(FPS),'-i','-','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
         '-vcodec','libx264','-profile:v','high','-level:v','4.0','-crf','17','-preset','medium',
         '-threads','3','-g','50','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-movflags','+faststart',str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as child:
        try:
            for i in range(COUNT):
                frame=scene(i) if i<len(STORY) else report_frame(i-len(STORY),s)
                child.stdin.write(frame.tobytes())
        finally:
            child.stdin.close()
    if child.returncode:
        raise SystemExit(child.returncode)
    print(target,COUNT,'frames,',COUNT/FPS,'seconds,',target.stat().st_size,'bytes')


if __name__=='__main__':
    main()
