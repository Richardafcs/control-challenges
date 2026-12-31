"""Write descriptive follow-up tables. They do not alter the prespecified metrics."""
from collections import Counter
import json
from pathlib import Path
from study import TASKS, PUSH, load_plan, records
from summarize import summary

ROOT=Path(__file__).resolve().parent
RES=ROOT/'results'
TASK_NAMES=['JEPA 排列','JEPA 受扰复位','双笔入杯','单耳机入盒','魔方右层转面']
DIRECTIONS={'double':'双倍原方向','double_reverse':'双倍且反转 Y'}
ACTIONS={'sweep':'斜向拨回','drag':'按压滑动','via':'绕行中间点','flip':'翻面尝试','recover':'撤回重试'}
EVENTS={'timeout':'超时','pass':'通过','letter pose':'姿态不合格','arm collision':'手臂相撞'}
TARGETS={'active':'正在接近','placed':'已放好'}


def doc(report,rows,plan):
    lines=[]
    say=lines.append
    say('# 看懂结果和失败样本\n')
    say('先按[预先确定的方案](protocol.md)报告通过数和配对差异。后半部分按被推物体的状态、动作和字母拆分，用于分析失败。这些分组是在看到部分记录后决定的，不能独立证明某个动作的因果贡献。\n')
    say('## 五项挑战\n')
    say('每行的误差取通过局中“每局最大物体位置误差”的第 95 百分位，按经验分布计算。用时为通过局的仿真时间中位数。置信下限为 Clopper–Pearson 单侧下限，每行使用 α = 0.005，十行同时覆盖率至少为 95%。推断只适用于相同的开局分布、接触参数、状态观测和评分规则。\n')
    say('| 任务 | 开局 | 通过 | 成功率 | 置信下限 | 误差 P95 | 用时中位数 |')
    say('|---|---|---:|---:|---:|---:|---:|')
    for task,label in zip(TASKS,TASK_NAMES,strict=True):
        for mode,m in [('stock','常规'),('shift5','额外 5 mm')]:
            v=report['primary'][task][mode]
            say(f"| {label} | {m} | {v['passed']}/{v['n']} | {100*v['rate']:.1f}% | {100*v['lower']:.3f}% | {v['pass_max_error_mm']['p95']:.3f} mm | {v['pass_seconds']['median']:.2f} s |")
    say('\n## 配对压力测试\n')
    say('配对以同一方向、同一个种子为单位。两次仿真向相同字母施加相同的力，施力时刻和扰动前位置完全一致。每个方向的四种结局之和应等于该方向的独立开局数。p 值是精确双侧 McNemar 检验的结果，用于比较两个策略的配对差异。两个方向分别报告。\n')
    say('| 方向 | 都通过 | 仅新版通过 | 仅原版通过 | 都失败 | 净增百分点 | p 值 |')
    say('|---|---:|---:|---:|---:|---:|---:|')
    for mode,label in DIRECTIONS.items():
        v=report['stress'][mode]
        say(f"| {label} | {v['both']} | {v['only_release']} | {v['only_original']} | {v['neither']} | {v['difference_pp']:+.1f} | {v['mcnemar_two_sided']:.3g} |")
    say('')
    for mode,label in DIRECTIONS.items():
        v=report['stress'][mode]
        say(f"- {label}下，{v['same_displacement']}/{v['same_input']} 对记录在施力后 0.36 秒测得的水平位移一致，比较精度为 0.01 mm。")
    say('\n## 什么情况下最容易出错\n')
    say('已放好的字母通常处在前排，正在接近的字母通常仍在后排。原方向的力会把前者推向桌沿，把后者推向底座一侧。反转 Y 后，正在接近的字母也可能撞进已经排好的字母之间。\n')
    say('| 推力 | 推了哪个物体 | 开局数 | 原版通过 | 新版通过 | 仅新版通过 | 仅原版通过 | 都失败 |')
    say('|---|---|---:|---:|---:|---:|---:|---:|')
    pairs={}
    for mode,label in DIRECTIONS.items():
        total=[(rows[mode,PUSH,'original',seed],rows[mode,PUSH,'release',seed])
               for seed in plan['group_seeds']['double']]
        pairs[mode]=total
        for key,target in TARGETS.items():
            subset=[(a,b) for a,b in total if a['push_target']==key]
            n=len(subset)
            cells=Counter((a['passed'],b['passed']) for a,b in subset)
            common=cells[True,True]
            more,less=cells[False,True],cells[True,False]
            say(f"| {label} | {target} | {n} | {common+less} | {common+more} | {more} | {less} | {cells[False,False]} |")
    say('\n## 新版用过哪些恢复动作\n')
    say('每局每种动作最多计一次，同一局可能有不同动作。分母为该方向全部开局。\n')
    say('| 动作 | 双倍原方向 | 双倍且反转 Y |')
    say('|---|---:|---:|')
    for name,label in ACTIONS.items():
        counts=[str(sum(name in b['moves'] for a,b in pairs[mode])) for mode in DIRECTIONS]
        say(f"| {label} | {' | '.join(counts)} |")
    say('\n## 新版的所有失败\n')
    say('完整记录见 [trials.jsonl](../results/trials.jsonl)。以下列出每个新版失败，位移是在施力开始后 0.36 秒测量的水平距离。原版的所有失败也保留在上述文件中。\n')
    say('| 推力 | 种子 | 受力字母 | 受力时状态 | 位移 | 原版 | 新版 | 新版动作（按首次出现排序） |')
    say('|---|---|---|---|---:|---|---|---|')
    for f in report['release_failures']:
        if f['mode'] not in DIRECTIONS:
            say(f"| {f['mode']} | `{f['seed']}` | {f['task']} | — | — | — | {f['reason']} | — |")
            continue
        act='、'.join(ACTIONS.get(x,x) for x in f['moves'])
        say(f"| {DIRECTIONS[f['mode']]} | `{f['seed']}` | {'JEPA'[f['item']]} | {TARGETS[f['push_target']]} | {f['push_mm']:.2f} mm | {EVENTS.get(f['original'],f['original'])} | {EVENTS.get(f['reason'],f['reason'])} | {act} |")
    say('\n复现一个新版退步样本可运行 `python case.py 207118928615574724 --reverse`。在这局中，P 在 14.83 秒开始被按压，17.43 秒时其表面法向量的 Z 分量已接近 −1。新版随后两次尝试翻面，在时限前未能完成。原版直接夹起字母，在 24.442 秒通过。')
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    plan=load_plan(RES/'plan.json')
    rows=records(plan,RES/'trials.jsonl')
    report=summary(RES/'plan.json',RES/'trials.jsonl')
    if report!=json.loads((RES/'summary.json').read_text()):
        raise ValueError('summary differs from archived records')
    (ROOT/'docs/results.md').write_text(doc(report,rows,plan))
