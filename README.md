# Control Challenges · 机器人与双生冰壶

一个机械臂已经够不到桌边的字母。另一张冰面上，第一推的方向决定了两只壶能不能绕过障碍。两个实验都让小型程序根据观察修正动作，并保留能让策略失手的例子。

| 项目 | 可以直接看的内容 | 复测入口 |
| --- | --- | --- |
| [JEPA 4+1](jepa-4plus1/README.md) | [35 秒演示](jepa-4plus1/media/demo.mp4) · [离线 3D 回放](jepa-4plus1/media/replay.html) | [五项任务与压力测试](jepa-4plus1/docs/results.md) · [逐局数据](jepa-4plus1/results/trials.jsonl) |
| [双生冰壶](twin-ice/README.md) | [离线试玩](twin-ice/index.html) · [22 秒演示](twin-ice/media/twin-ice.mp4) | [挑战规则](twin-ice/RULES.md) · [写自己的策略](twin-ice/starter.js) |
| [双生冰壶泛化检验](twin-ice/audit/REPORT.md) | [八个交互反例](twin-ice/audit/compare.html) | [预先记录的检验方案](twin-ice/audit/PLAN.md) · [逐关数据与置信区间](twin-ice/audit/rates.csv) |

在 GitHub 上可通过 **Code → Download ZIP** 下载。解压后用浏览器打开上面的 HTML 文件，三个页面都能离线运行。3D 回放需要支持 WebGL 2 的浏览器。只看网页和视频无需安装开发工具。

## 双生冰壶的反例

两只壶在不同冰面上共用一次试推，停点不会复位。根据粗略读数分别决定第二推。两只壶都进圈才得分。游戏包含直推、绕礁、借边反弹和一局可以自己接手的失误。

原程序在初次抽取的 3,000 个局面里通过 2,999 局。在另一批 60,000 个原分布局面里通过 59,968 局。第三关只改变冰礁的输入次序，通过率就从 **99.96% 降至 65.27%**。原程序用列表第一块冰礁判断出手方向，默认它靠近场边。

![同一个局面，原序试推向下，双壶进圈。列表倒序后试推向上，两壶均撞礁](twin-ice/audit/order-example.png)

另抽 20,000 个第三关局面，改成按位置选择靠边冰礁的对照程序，在两种顺序下都通过 19,996 局。原版没有被替换。传感器误差、布局与冰况变化的影响见[完整报告](twin-ice/audit/REPORT.md)。

## JEPA 4+1 的恢复动作

双臂 PiPER 在 MuJoCo 中执行字母排列、受扰复位、双笔入杯、单耳机入盒和魔方右层转面。4,897 字节的策略在常规开局和额外平移 5 mm 的十个条件下合计完成 10,000 / 10,000 局。另有 4,000 局双倍推力配对测试，保留了新版退步的开局。

![双倍推力把 J 推到桌边，原策略超时，改动后先拨近再夹取](jepa-4plus1/media/comparison.jpg)

## 从仓库根目录复核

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

`SHA256SUMS` 记录本次合集中文件的 SHA-256。首次解压后可在根目录运行 `shasum -a 256 -c SHA256SUMS`。修改代码或重新生成报告后，摘要可能变化。合集是整理后的源码快照，文档中引用的原开发提交号属于各自的本地历史。复测只依赖这里的文件。

## 来源与适用范围

- JEPA 项目源于[翁家翌的邀请](https://x.com/Trinkle23897/status/2137792253796175998)。复用的环境和策略来自 Copula Lab，仿真工作台和回放涉及 AgileX PiPER 与 Three.js。见[来源说明](jepa-4plus1/NOTICE.md)、[项目许可](jepa-4plus1/LICENSE)和[模型许可](jepa-4plus1/assets/agilex_piper/LICENSE)。
- 双生冰壶是独立设计的二维控制任务。该任务与上述 JEPA 邀请没有官方关联。两组结果均来自本地仿真，可用于检查具体的动作与假设。没有实体机器人或独立第三方实测结果。
