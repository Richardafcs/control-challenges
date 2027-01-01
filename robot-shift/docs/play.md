# 写自己的控制器

目标是让同一份代码在一对外观相同的场景里都成功。前三项共用一套接口，双拍穿窗提供独立的视觉控制接口。所有命令从 `robot-shift` 目录执行。需要 [README](../README.md) 中的 Python 环境。查看或生成个人回放不用 Node.js。

## 双拍穿窗

先用内置策略跑一组变频场景。第二条命令会录制同一个布局的 A、B 两局，以及把每局指令搬到另一局的两段对照。用新版浏览器打开 `work/rally.html`，点击“分屏复盘”或从球局菜单选择复播对照。

~~~bash
python -m rally.challenge --mode shift --seed 42 --pairs 4
python -m rally.replay 8300406382957 --mode stress --transfer --out work/rally.html
~~~

[策略示例、观测与控制量](rally.md) · [连续回击到 64 次](endurance.md) · [短片中的几个关键帧](film.md)

## 前三项先跑一对

~~~bash
python run.py gate 678298013 --stress
python run.py gate 678298013 --stress --flip
python run.py gate 678298013 --stress --masked
python run.py gate 678298013 --stress --flip --masked
~~~

同一个种子确定同一个布局。加 `--flip` 切到 B 局。`--stress` 增大干扰。`--masked` 是一个特定的对照，在闸门任务中固定下压指令。`--permuted` 将工位和带标签的载荷列表倒序，物理场景不变。

这对压力局用原版可以完成。固定行程时，A 局货物撞闸，B 局压过头。看输出里的 `reason`、`events`、`gate_min_mm`、`held_ms` 和 `crossing_ms`，就能分辨是哪一步出了问题。

## 改代码，批量比较

~~~bash
cp starter.py my_policy.py
python challenge.py --policy my_policy:Entry --task gate --level stress --pairs 12 --seed 42 --check-order --save work/gate-42.json
python challenge.py --policy policy:Policy --task gate --level stress --pairs 12 --seed 42 --check-order
~~~

两次命令用同一个批次种子、任务选择和布局数量，因此题目相同。`--seed` 是抽一批题的种子。逐局记录中的 `seed` 是单一布局的种子，给 `run.py` 或 `replay_case.py` 使用。省略 `--seed` 会随机生成并打印批次种子。`--task all --level both` 可测三项的两种难度。`--jobs` 指定并行进程数。

- `pairs` 看两局同时成功，`trials` 看单局通过数。`faults` 记录失败分类。控制器完全不看载荷也能猜对一半重箱，但猜不对整对。
- `--check-order` 额外执行一次倒序输入。`order_differences` 比较评分记录中的全部字段，含诊断量。相同记录不能证明中间动作逐位相同。
- `--save` 只写新文件。已有文件会保留。策略通过本机 Python 导入，只运行信任的本地代码。评测器和策略在同一 Python 进程中，没有防作弊隔离。

## 接口

新建类 `Entry(layout, home, masked=False)`，为每个新局面创建独立对象。每 10 ms 调用 `step(t, reading)`。可以直接实现这个方法，也可以像 [starter.py](../starter.py) 那样按任务转给相应方法。`masked` 是官方固定对照开关，自己的正常评测始终为假。

| 输入 | 含义 |
| --- | --- |
| `layout.task` | `weigh`、`gate` 或 `beam` |
| `layout.stations` | 无序的 `(kind, x, y)` 元组。称重有两个 `box`，闸门有 `button`、`parcel` 和 `gate`，稳球有两个 `pad` 和一个 `ball`。坐标是初始值 |
| `layout.target` | 世界坐标系中的目标 `(x, y)` |
| `home` | 左右臂初始指令。每一侧都是 `(x, y, z, half_gap)` |
| `t` | 当前秒数，从 0 开始 |
| `reading` | 称重传入两条 `("L", force)` 和 `("R", force)`，单位 N，按标签取值。闸门传入闸顶相对桌面的高度，单位 m。稳球传入有噪、延迟的球心世界 x 坐标，单位 m |

输出按 **左臂、右臂** 排列。每个元素为 `(x, y, z, half_gap)`。四项单位都是米。`z` 是竖直腕部沿末端方向 214 mm 处的控制点高度，指垫底部约低 12 mm。`z` 允许 0.012 至 0.230，半开度允许 0 至 0.035。桌面 `z=0`，从左向右 x 增大，从前向后 y 增大。指令由逆运动学变成带限位的关节目标。不要假设请求位置一定能到达。

闸门滑道面高 20 mm，按钮初始顶面高 121 mm。跷跷板上表面初始高 98 mm，接触垫中心在 x 为 ±251 mm 的位置。质量、传动比、推力、真实速度和仿真状态均不属于控制器接口。评分器可以查看这些量。完整参数及成功判据见[规则](protocol.md)。

## 自己的并排回放

~~~bash
python replay_case.py gate 678298013 --stress --policy my_policy:Entry --out work/gate-comparison.html
python replay_case.py beam 1338953140 --stress --policy braking:BrakingPolicy --out work/saved.html
python replay_case.py beam 2788790333 --stress --policy braking:BrakingPolicy --out work/missed.html
~~~

脚本重跑 A、B 两局，分别记录原版和指定策略。优先展示结果不同的一局。新生成的 HTML 已带两种方向、原来的示例、模型和界面。点击画面标签选择要检查的读数。在别的任务里切换后，可以回到相应任务，在场景下拉菜单选“我的测试”对应选项。原示例与正式成绩不会变化。

录制时会再独立运行一次并逐字段比对，控制器应当确定可复现。若想标注阶段，可在控制器中维护 `self.phase`。界面支持的阶段见 [stage.js](../viewer/stage.js)，没有标注时显示“运行中”。

## 三个可以继续研究的问题

1. **称重**。保留相同的抓取轨迹，只用抬稳后的前 50 ms 载荷做决策。质量差很小时，缩短观察会损失多少对？
2. **闸门**。控制器能否在按钮刚接触时先估计传动比，减少试压时间，同时保证两种传动比都不超程？
3. **稳球**。保持位置和速度要求不变，试着减少靠外目标的撞挡率。先用上面的 `missed.html` 看失败，再用新批次种子检验，单独报告曾经通过却被改坏的局数。

稳球的后续实测已收录在[七次撞挡复盘](guard.md)和[额外余量试验](reserve.md)。自己测试的局面与归档清单分开。
