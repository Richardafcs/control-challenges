# 选题依据

Jiayi Weng（翁家翌，[@Trinkle23897](https://x.com/Trinkle23897)）在两篇文章中把大模型写程序、程序实际执行、根据评测反馈改写程序的过程称为 Heuristic Learning。这次选一个可复现的失败来检验这种做法。以下日期按原文或 X 的 UTC 时间记录。

| 日期 | 一手材料 | 与本实验的关系 |
|---|---|---|
| 2026-05-07 | [Learning Beyond Gradients](https://trinkle23897.github.io/learning-beyond-gradients/#zh) | 给出用程序表达和迭代策略的出发点。 |
| 2026-12-24 | [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/#zh) · [12 月 26 日的 X 帖](https://x.com/Trinkle23897/status/2136741783677829219) | 以游戏、控制、图像分类和围棋为例讨论代码策略，延伸到机器人。 |
| 2026-12-29 | [JEPA 4+1 邀请](https://x.com/Trinkle23897/status/2137792253796175998) | 目标是一份约 5 KB 的代码、四项演示加一项抗扰、每项成功率约 99% 以上、无示范数据。作者表示发 X 时引用文章或提及他的账号即可让他看到。 |
| 2026-12-30 | [首批复测](https://x.com/Trinkle23897/status/2138156935421755597) · [补充参与者](https://x.com/Trinkle23897/status/2138187184964256041) | 作者报告了九位参与者。复测中的“扰动”还包括额外改变物体初始位置，并说明基于公开代码和视频自建环境。没有统一的隐藏测试集可供本项目声称通过。 |
| 2026-12-30 | [真机行走挑战](https://x.com/Trinkle23897/status/2138391328027443515) | 另一项征集要求真机视频、冻结策略后的随机开局连测、开源和仿真到实物的差异记录。这里没有相应的机器人实测证据。 |

## 这次补充什么

[RoboParty 的 INTACT-Zero](https://roboparty.github.io/INTACT-Zero/) 提供了演示背景。本实验沿用 [Copula Lab](https://github.com/copula-lab/intact-zero-hl/tree/220c9d79ebeed0d71e7586128f36a83a58465a45) 对五项动作的社区重建。上游原策略已经能解决常规任务，也已处理魔方初始位置变化。我们选择 [xbsheng 的推力审计](https://github.com/xbsheng/heuristic-learning-robustness-audit/tree/243c261874610b4852f094581a49aaf317eeaf3e) 揭示的薄弱点，追问字母被推到垂直夹取范围之外时，能否改变接触方式重新够到它。

两种扰动分开记录。额外平移 5 mm 采用上游的复测实现，是本地选择的幅度。双倍推力和反转 Y 是我们在拼字任务中另做的配对压力测试。原帖没有指定这些力度、5 mm 半径或统一评分程序。不同实现的状态输入、视觉输入、接触设置和任务难度都有差异，不能用这里的数字给其他参与者排名。

本项目由 Codex 在本地检查失败、修改代码并重跑仿真，保留了原策略与两次中间版本。文章和原帖提及的 Astra 属于作者及上游的工作背景。这里没有独立复现其具体模型调用或训练过程，也没有获得发起人的复测结论。
