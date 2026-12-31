"""Regenerate the readable summary and binomial uncertainty tables. Requires SciPy."""
from pathlib import Path
from scipy.stats import beta
import csv
import json
import statistics

root=Path(__file__).resolve().parent
m=json.loads((root/'metrics.json').read_text())
data=m['results']
order=json.loads((root/'order.json').read_text())
names={
 'base':'原规则，重新抽样','swapAB':'交换 A、B 身份','order':'冰礁数组倒序（仅第三关）',
 'tails':'原范围内四个变量同时取极端值','same':'两只壶同类滑度、同号偏角',
 'center':'冰礁更靠近路线（仅第二关）','grid16':'观测网格改为 16 cm',
 'gain':'滑距倍数超出范围','yaw':'绝对偏角 15.5°–17.5°',
 'nonlinear':'滑距倍数随出手距离衰减','gainFree':'滑距越界，取消估计截断','yawFree':'偏角越界，取消估计截断',
}
for k in [3,5,8,10]:
    names[f'static{k}']=f'全局固定 ±{k}%'
    names[f'after{k}']=f'试推后突变 ±{k}%'

def by(key):
    return [d for d in data if d['id']==key]

def ci(w,n,alpha=.05):
    lo=0 if not w else float(beta.ppf(alpha/2,w,n-w+1))
    hi=1 if w==n else float(beta.ppf(1-alpha/2,w+1,n-w))
    return lo,hi

def pct(v):
    return f'{v*100:.3f}%'

def summary(key):
    rows=by(key)
    n=sum(x['n'] for x in rows)
    w=sum(x['wins'] for x in rows)
    assert len(set(x['n'] for x in rows))==1
    bounds=[ci(x['wins'],x['n'],.05/len(rows)) for x in rows]
    l,h=[statistics.mean(col) for col in zip(*bounds)]
    return w,n,w/n,l,h

with (root/'rates.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    out=csv.writer(fp,lineterminator="\n")
    out.writerow(['label','condition','stage','wins','trials','rate','lo95','hi95','jointLo','jointHi',
                  'basePassToFail','baseFailToPass','witnessSameProbe','witnessOtherProbe','unresolved'])
    for k,name in names.items():
        for d in by(k):
            w,n=d['wins'],d['n']
            out.writerow([k,name,d['stage'],w,n,w/n,*ci(w,n),*ci(w,n,.05/len(by(k))),
                          d['vsBase']['lost'],d['vsBase']['gained'],*d['witness'].values()])

def line(k):
    w,n,rate,l,h=summary(k)
    stages={t['stage']:pct(t['wins']/t['n']) for t in by(k)}
    cells=[names[k]]+[stages.get(j,'—') for j in [1,2,3]]+[f'{w:,} / {n:,}',pct(rate),pct(l)+'–'+pct(h)]
    return '| '+' | '.join(cells)+' |'

def table(keys):
    return '\n'.join(['| 条件 | 开阔 | 绕礁 | 反弹 | 通过局数 | 通过率 | 95% 区间 |',
      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']+[line(k) for k in keys])

def drift(k):
    a=summary(f'static{k}')[2]
    b=summary(f'after{k}')[2]
    row=by(f'after{k}')
    flips=[sum(t['vsRef'][key] for t in row) for key in ['lost','gained']]
    return f'| ±{k}% | {pct(a)} | {pct(b)} | {(a-b)*100:.3f} | {flips[0]:,} | {flips[1]:,} |'

first=order['initial']
hold=order['holdout']
assert first['reversed']==by('order')[0]['wins']
assert first['original']==by('base')[2]['wins']
assert all(t['witness']['unknown']==0 for t in data)
body=f"""# 双生冰壶的泛化边界

**新局面能过，换输入顺序却会失手。** 固定原来的 2,327 字节策略，三关各抽 20,000 个新局面，双壶都通过的有 59,968 局。按原规则抽样时，三关通过率的 95% 联合置信下界都超过 99%。这项证据支持在原分布内稳定解题。它不足以支持任意新布局、未知运动规律或真机控制。

本报告只研究本地二维仿真。策略、引擎、生成器和本次检验均由同一方设计。下列比例是人为指定条件下的测试结果，不代表它们在真实部署中的出现频率。

## 最小反例

第三关有两块冰礁。生成器总把靠边的那块放在第一位。[原策略](../coach.js) 第 10–13 行用 `rocks[0]` 判断首推该往上还是往下。把列表颠倒后，冰面、障碍物位置、起点、目标、测量与判分都不变，却有 **{first['changedFirst']:,} / 20,000** 局反转了第一推的方向。原本成功的局面中有 {first['lost']:,} 局转为失败，其中 {first['rockLoss']:,} 局撞礁。另有 {first['gained']} 局由失败转为成功。把原来的动作原样重放到颠倒顺序的场地，所有分数均不变。

| 第三关样本 | 原版，原序 | 原版，倒序 | 按位置选，原序 | 按位置选，倒序 |
| --- | ---: | ---: | ---: | ---: |
| 先抽的 20,000 局 | {first['original']:,} | {first['reversed']:,} | {first['geoOriginal']:,} | {first['geoReversed']:,} |
| 事后另抽的 20,000 局 | {hold['original']:,} | {hold['reversed']:,} | {hold['geoOriginal']:,} | {hold['geoReversed']:,} |

[事后对照](order-check.cjs) 只让试推根据到水平中线的距离选择靠边的冰礁。两批共 40,000 个第三关局面，两种输入顺序下的动作、轨迹与结果逐局完全一致。新对照只解决了这类顺序依赖，仍利用第三关特有的布局。没有将对照成绩并入原版，没有修改游戏。

首个反例的几何种子为 74315049，冰况种子为 1079473272。原序向下 27° 试推，双壶进圈，得 86 分。倒序向上 27° 试推，两壶在终推时都撞上冰礁。[打开交互对照](compare.html)

## 原版在各类新局面中的表现

{table(['base','swapAB','tails','same','order','center','grid16','gain','yaw','nonlinear'])}

原范围的极端组合仍然表现很好，说明程序确实在利用试推读数估算滑度与偏角。效果对不同变化很不均匀。例如测量网格从 8 cm 加粗到 16 cm 时，第一关全部通过，第三关却只剩 60.75%。用三关平均数会掩盖这种差别。

第二关的新布局让冰礁中心距直线的竖直偏移从 20–42 cm 缩到 0–10 cm。静态滑距越界把慢壶倍数设为 0.70–0.73，快壶设为 1.30–1.35。偏角越界只改变绝对偏角，原上限是 13.5°。非线性组两次都使用 `g × (1 − 0.08d/1240)`。各项单独变化，详见[预先记录的方案](PLAN.md)。

## 什么时候发生变化，影响很大

每一行用相同的 60,000 个局面。A、B 各自随机选一个正负号，改变滑距倍数。两列的最终参数逐局相同。静态组从第一推前就改变，动态组在试推后才改变且不通知策略。差值同时包含测量信息和第一推改变下一步起点的影响。

| 变动幅度 | 试推前已改变 | 试推后才改变 | 下降百分点 | 通过变失败 | 失败变通过 |
| --- | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(drift(k) for k in [3,5,8,10])}

动态组没有额外反馈。对于 ±10% 的第二关，可以证明任何只允许一次试推和一次终推的策略，成功率都不可能超过 50%。慢壶初始水平距离至少为 818 − 134 = 684 cm，试推最多走 260 × 0.91 = 236.6 cm，所以剩余直线距离 D 至少为 447.4 cm。第二关不允许反弹。令 L 为终推在未变化冰况下的位移沿目标方向的投影。两种可能的投影偏差分别为 |0.9L − D| 和 |1.1L − D|。两者中较大的一个最小也有 0.1D，即至少 44.74 cm，超过半径 43 cm。随机符号在出手前无法判断，至少一种符号必败。**这条上界只适用于该突变条件**，不说明原版已经达到上界。

{table([v for k in [3,5,8,10] for v in (f'static{k}',f'after{k}')])}

## 哪些失误是可以修的

原策略第 22–23 行把估计的滑距倍数截到 [0.74, 1.29]，把估计的偏角截到 ±13.5°。按计划另跑对照，只解除这两处截断。静态偏角越界的成绩从 65.502% 升到 97.478%。这说明原先的取值范围确实限制了外推。对照仍然有失误，也没有检验其在所有场景的表现。

{table(['gainFree','yawFree'])}

每个失败局都另行寻找合法成功轨迹。本次均找到了，说明成绩下降不能归因于抽到了物理上无解的局面。寻找时可以读取真实参数和真实停点，必要时还会换一条试推。这种事后检查只能证明存在可行路径，不能证明在相同观测限制下策略能提前选中它。

## 置信区间和样本边界

- 每个样本是一对壶，须两壶都通过。三关齐全的条件按关卡等权。各条件复用相同的 60,000 个样本，不能把约 112 万次计算当成独立局面。另抽的 20,000 个第三关样本只用来核对顺序诊断。
- 单关使用双侧 Clopper–Pearson 区间。汇总区间先对同一条件内的各关进行 Bonferroni 校正，再取上下界的等权平均。原规则下，三关同时覆盖率至少 95% 的下界依次为 {'、'.join(pct(ci(d['wins'],d['n'],.05/3)[0]) for d in by('base'))}。详见[逐关区间与配对计数](rates.csv)。区间不覆盖所有压力场景的多重选择，也不包括模拟器与现实的差距。
- 用另写的线段投影和镜像反弹算法复核了所有主测试和去截断对照的判定、分数与读数。它复用输入生成器、指定的物理参数和策略动作。它属于数值复核，不能替代独立团队或真实设备的验证。
- 先有原版 `da7a2cb`，再有[方案](PLAN.md) `fffb535`、新样本 `9c377da` 和执行脚本 `1236873`。首次跑完后才定义顺序对照 `9e08578`，额外验证集随后生成。这里的版本号来自本地 Git 历史。

## 如何复算

在解压后的目录运行下列命令。前三条只需 Node.js 18 或更新版本。第四条用 Python 与 SciPy 重新生成区间和本报告。第五条重新生成离线交互页。

~~~sh
node audit/sample.cjs
node audit/run.cjs
node audit/order-check.cjs
python3 audit/report.py
node audit/compare.cjs
~~~

`fresh.csv.gz` 是每局的关卡、几何种子、冰况种子和两个独立随机符号。`outcomes.csv.gz` 按相同行号保存每种条件的结果。W 表示通过，P 表示试推碰撞，R 撞礁，E 触端线，S 碰边违规，B 缺少反弹，M 未进圈，短横线表示该关不适用。`metrics.json` 包含哈希、翻转计数、可行性记录和首个失败样本。`order-holdout.csv.gz` 与 `order.json` 属于额外顺序对照。
"""
(root/'REPORT.md').write_text(body)
