# 借光 · ROBOT SHIFT

末班车开走了。两只球拍还想再打一局。

[![借光。读数屏和镜头玻璃里的青燕与赤燕](robot-shift/media/borrowed-light.jpg)](robot-shift/docs/borrowed-light.md)

**[《借光》制作手记，含剧透](robot-shift/docs/borrowed-light.md)** · [15 秒分屏慢放](robot-shift/media/one-ball.mp4) · [中文字幕](robot-shift/media/borrowed-light.zh.srt) · [English CC](robot-shift/media/borrowed-light.en.srt)

公开版保留了短片对照、剧照和交互回放。《借光》和《这一拍》的完整视频不随仓库分发。

在 GitHub 点 **Code → Download ZIP**。解压后打开 [index.html](index.html) 看分屏慢放，或在 [lab.html](lab.html) 选择任务。观看和试玩无需安装开发工具。三维回放需要支持 WebGL 2 和 gzip 解压的新版浏览器。

解压后还可以翻[《双燕球社·夜场特刊》](robot-shift/book.html)。在制作手记中载入本地《借光》后，可以点剧照回看片段。翻到[第二篇](robot-shift/book.html#one-return)，盯着球切换前两张，看看青拍动了哪里。

## 球到底接住了吗？

[看 15 秒慢放](robot-shift/media/one-ball.mp4)。两边都接住了。可接到还不够，回球要穿过一扇会动的小窗，另一边才能继续打。左边照搬上局的动作，右边看着球调整拍子。它们接下来打出了两条不同的球路。

**[《这一拍》图解](robot-shift/docs/aim.md)**。拍心和拍边，哪一颗能过窗？看完再[救一颗快要碰上窗沿的球](robot-shift/media/one-more.html)。

[《余光》原速一局](robot-shift/media/twelve.mp4)　上面是球桌，下面是球手收到的两路图像。最后一拍前，大橙点去哪儿了？[停下来切换三张照片](robot-shift/book.html#last-hit)。

English subtitles for [One Return](robot-shift/media/one-shot.en.srt) and the [15-second comparison](robot-shift/media/one-ball.en.srt).

[球到了，照片还在路上](robot-shift/media/delay.html)。拖到「一升一降」，看看球场上的球和照片里的球各往哪儿去。[单张对照图](robot-shift/media/delay.png)。

[风起后，给它看几眼？](robot-shift/media/one-look.html) · [两个开关，自己试一拍](robot-shift/media/one-return.html) · [换一批场景看能连打几拍](robot-shift/media/eight.html) · [读懂这套控制策略](robot-shift/docs/one-return.md)

这套手写控制策略利用图像和物理模型预测下一拍。比赛里的球路来自 MuJoCo 仿真。片中的球馆、交易和角色表演属于虚构。控制器从两路简化相机图里找球和窗口，没看过成片里的雨、招牌和灯光。

## Control Challenges · 任务目录

[打开实验室](lab.html)。88 秒的四项演示有一个随镜头变化的绿色按钮。在第 41 秒暂停，点「找出 68 个像素」，就能看到那一刻控制器收到的图像。

| 项目 | 可以直接看的内容 | 复测入口 |
| --- | --- | --- |
| [双拍穿窗](robot-shift/docs/rally.md) | [88 秒短片](robot-shift/media/robot-shift.mp4) · [24 次与 64 次完整球路](robot-shift/media/window-rally.html) · [穿窗余量](robot-shift/media/clearance.html) | [视觉输入和动作时序](robot-shift/results/rally/vision.json) · [长回合对照](robot-shift/docs/endurance.md) |
| [风后再看几眼](robot-shift/docs/look.md) | [猜一颗球的落点](robot-shift/media/one-look.html) · [横移和转拍的两个开关](robot-shift/media/one-return.html) | [追加试验方案](robot-shift/docs/look-plan.md) · [新布局逐局记录](robot-shift/results/look/trials.jsonl) |
| [横移和侧倾](robot-shift/docs/aim.md) | [讲解片制作笔记](robot-shift/breakdown/README.md) · [再救一球](robot-shift/media/one-more.html) | [预定试验方案](robot-shift/docs/aim-plan.md) · [首拍结果](robot-shift/results/aim/summary.json) |
| [片后实验](robot-shift/docs/follow.md) | [同风向分屏](robot-shift/media/late-roll.html) · [逐球比较四种策略](robot-shift/media/follow.html) | [预定方案](robot-shift/docs/follow-plan.md) · [2,048 局新对照](robot-shift/results/follow/summary.json) |
| [第 38 次穿窗](robot-shift/docs/holdout.md) | [34 秒竖屏短片与逐球读数](robot-shift/media/point38.html) · [3D 复盘](robot-shift/media/limit.html#clip=3) | [复测方案](robot-shift/docs/holdout-plan.md) · [新 1,024 对成绩](robot-shift/results/holdout/summary.json) |
| [七次撞挡复盘](robot-shift/docs/guard.md) | [看分屏动作与真实间隙](robot-shift/media/guard.html) | [新布局复测](robot-shift/results/adaptive/summary.json) · [再留 0.6 mm](robot-shift/docs/reserve.md) |
| [Robot Shift 双臂实验室](robot-shift/README.md) | [前三项演示](robot-shift/media/demo.mp4) · [离线 3D 回放](robot-shift/media/replay.html) | [初版实测](robot-shift/docs/results.md) · [写自己的控制器](robot-shift/docs/play.md) |
| [JEPA 4+1](jepa-4plus1/README.md) | [35 秒演示](jepa-4plus1/media/demo.mp4) · [离线 3D 回放](jepa-4plus1/media/replay.html) | [五项任务与压力测试](jepa-4plus1/docs/results.md) · [逐局数据](jepa-4plus1/results/trials.jsonl) |
| [双生冰壶](twin-ice/README.md) | [离线试玩](twin-ice/index.html) · [22 秒演示](twin-ice/media/twin-ice.mp4) | [挑战规则](twin-ice/RULES.md) · [写自己的策略](twin-ice/starter.js) |
| [双生冰壶泛化检验](twin-ice/audit/REPORT.md) | [八个交互反例](twin-ice/audit/compare.html) | [预先记录的检验方案](twin-ice/audit/PLAN.md) · [逐关数据与置信区间](twin-ice/audit/rates.csv) |

<details>
<summary>展开各项实验，查看对照、反例和复测成绩</summary>

## 球过窗后，风向反了

双拍穿窗要求两台机械臂把球轮流打过一扇移动的窗。球完整过窗、受到短促扰动、被另一拍有效打回，才计一次。控制器看正面和俯视两路延迟 RGB 图，还能读取自己的伺服状态。打开[回放](robot-shift/media/window-rally.html)，点“分屏复盘”，在“图像首次不同”处打开“高亮差异”。再看“复播对照 B”，两边第一次都接住了，第二次过窗才分出胜负。[短片逐镜核对](robot-shift/docs/film.md)提供时间点和[英文字幕](robot-shift/media/robot-shift.en.srt)。

8 次目标下，实时读图的策略在压力组过了 255 / 256 对，变频组过了 233 / 256 对。直接照搬另一个风向下的指令，两个组都没通过一对。另抽 128 对压力布局连续打到 64 次，121 对两局都成功。叠加变频与更强相机干扰的另一组只有 76 / 128 对打满 64 次。

打开[穿窗剖面](robot-shift/media/clearance.html)，可以把门槛从 0 mm 调到 5 mm。压力组 121 对里有 109 对仍然通过，变频组 76 对里只剩 42 对。点“逐球看穿窗剖面”可以找到哪一次最接近窗边。该门槛只用于[事后读数](robot-shift/docs/clearance.md)。

## 第 38 次穿窗，谁能接着打？

[34 秒竖屏版和交互读数](robot-shift/media/point38.html) · [下载 MP4](robot-shift/media/point38.mp4) · [同风向分屏](robot-shift/media/late-roll.html#clip=3&t=0.550&diff=1) · [四种策略逐球对照](robot-shift/media/follow.html#mode=shift&vs=roll&pair=5&step=38)

同一阵风，原策略在第 38 次过窗时停下，间隙下界为 −0.124 mm。另一边在接球前用刚收到的图像调整拍面侧倾，第 38 次留下 25.219 mm，最终打满 64 次。两边在第一次接球前就发出了不同指令。打开分屏，点“指令首次不同”，可以对照两侧使用的相机图像。

换一批变频布局，在同样的 128 对上比较[四种策略](robot-shift/docs/follow.md)。原策略通过 **64 对**，只改发球通过 72 对，只改接球侧倾通过 121 对，两项合用通过 **128 对**。这里重新测量了原策略，与早先的 76 / 128 分属两批。

随后锁定合并策略，[再抽 1,024 对](robot-shift/docs/holdout.md)。**1,014 / 1,024 对**在两个风向下都连续完成了 64 次回击。按布局计的通过率为 **99.02%**，Wilson 95% 区间为 98.21%–99.47%。其中 **993 对**每次都至少留下 5 mm。10 个失败布局里有 7 个在第一阵风出现前就没过窗。[看第 23 对相隔 2 毫秒的回击](robot-shift/media/limit.html#clip=3&t=0.650)。

## 离端挡还剩几毫米

双臂实验室的前三关是盲盒称重、弹簧闸门和跷跷板稳球。稳球任务只能压板两端，禁止直接碰球。原先七次撞挡在相同场景重测都救回，最险一局还剩 4.10 mm。

分段防护版在新压力组通过 4,095 / 4,096 对。近端强推、施力时间变化和传感器变差同时出现时，只通过 262 / 512 对。打开[复盘](robot-shift/media/guard.html)能看到成功、撞挡和提前漂移。以上结果均按两局同时成功才算一对。

## 双生冰壶的反例

两只壶在不同冰面上共用一次试推，停点不会复位。根据粗略读数分别决定第二推。两只壶都进圈才得分。游戏包含直推、绕礁、借边反弹和一局可以自己接手的失误。

原程序在初次抽取的 3,000 个局面里通过 2,999 局。在另一批 60,000 个原分布局面里通过 59,968 局。第三关只改变冰礁的输入次序，通过率就从 **99.96% 降至 65.27%**。原程序用列表第一块冰礁判断出手方向，默认它靠近场边。

![同一个局面，原序试推向下，双壶进圈。列表倒序后试推向上，两壶均撞礁](twin-ice/audit/order-example.png)

另抽 20,000 个第三关局面，改成按位置选择靠边冰礁的对照程序，在两种顺序下都通过 19,996 局。原版没有被替换。传感器误差、布局与冰况变化的影响见[完整报告](twin-ice/audit/REPORT.md)。

## JEPA 4+1 的恢复动作

双臂 PiPER 在 MuJoCo 中执行字母排列、受扰复位、双笔入杯、单耳机入盒和魔方右层转面。4,897 字节的策略在常规开局和额外平移 5 mm 的十个条件下合计完成 10,000 / 10,000 局。另有 4,000 局双倍推力配对测试，保留了新版退步的开局。

![双倍推力把 J 推到桌边，原策略超时，改动后先拨近再夹取](jepa-4plus1/media/comparison.jpg)

</details>

## 从仓库根目录复核

**Robot Shift** 使用 Python 3.12，仿真不需要 GPU。在 macOS 或 Linux 的终端运行以下命令。九份抽样方案有 15,360 个互不重复的种子，配对、回归和对照共 108,288 条记录。两次补充实验另有 512 个新布局、8,192 条记录。下方先检查全部记录，再抽查物理回合。完整复跑用 `python verify_release.py --all --jobs 4`。详见[布局数、分母和复核命令](robot-shift/docs/review.md)。

~~~bash
cd robot-shift
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python verify_release.py
python -m cinema.capture
python -m viewer.switches --check
python study.py verify --sample 4 --jobs 4
python confirm.py verify --sample 4 --jobs 4
python -m rally.replay 8300406382957 --mode stress --transfer --out work/demo.html
python -m rally.duel --example --check
python -m viewer.postscript --check --replay
python challenge.py --seed 42 --pairs 4 --check-order
deactivate
cd ..
~~~

**双生冰壶** 使用 Node.js 18 或更新版本。下面的检查只用内置模块，包括重算全部配对测试。

~~~bash
cd twin-ice
node tests/engine.cjs
node tests/check.cjs
node bench.js --verify
node audit/run.cjs
node audit/order-check.cjs
cd ..
~~~

**JEPA 4+1** 使用 Python 3.12 和固定版本的 MuJoCo、NumPy。以下命令适用于 macOS 和 Linux。完整的仿真步骤、环境差异和独立评分方法见[复测说明](jepa-4plus1/docs/reproduce.md)。

~~~bash
cd jepa-4plus1
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify.py --logs-only
python verify.py
python crosscheck.py
cd ..
~~~

`SHA256SUMS` 记录本次合集中文件的 SHA-256。首次解压后可在根目录运行 `shasum -a 256 -c SHA256SUMS`。修改代码或重新生成报告后，摘要可能变化。合集是整理后的源码快照，文档中引用的原开发提交号属于各自的本地历史。常规仿真复测不需要两部原片。

## 来源与适用范围

[摄影、声音、时间轴和影片重建](robot-shift/cinema/README.md) · [《借光》与实验的关系](robot-shift/docs/borrowed-light.md) · [双拍穿窗原始实验方案](robot-shift/docs/rally-plan.md)

- Robot Shift 为独立设计的四项仿真挑战，沿用双臂 PiPER 基础设置与可视化网格。前三项使用已知工位坐标和有噪读数，双拍穿窗使用延迟图像和伺服反馈。见[来源说明](robot-shift/NOTICE.md)、[项目许可](robot-shift/LICENSE)和[模型许可](robot-shift/assets/LICENSE)。
- JEPA 项目源于[翁家翌的邀请](https://x.com/Trinkle23897/status/2137792253796175998)。复用的环境和策略来自 Copula Lab，仿真工作台和回放涉及 AgileX PiPER 与 Three.js。见[来源说明](jepa-4plus1/NOTICE.md)、[项目许可](jepa-4plus1/LICENSE)和[模型许可](jepa-4plus1/assets/agilex_piper/LICENSE)。
- 双生冰壶是独立设计的二维控制任务。该任务与上述 JEPA 邀请没有官方关联。上述各项结果均来自本地仿真，可用于检查具体的动作与假设。没有实体机器人或独立第三方实测结果。
