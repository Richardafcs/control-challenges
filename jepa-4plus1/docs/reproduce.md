# JEPA 4+1 双臂仿真复测

对照来自 [Copula Lab 的固定版本](https://github.com/copula-lab/intact-zero-hl/tree/220c9d79ebeed0d71e7586128f36a83a58465a45)。以一个 4,897 字节的策略完成五项任务，再用比常规更强的外力检验拼字恢复能力。实验在 CPU 上运行。需要仿真物体位姿、任务、目标和字母抓取参数，没有训练或加载神经网络。视频、可视化和 CAD 网格均不参与评判。这个版本仅适用于仿真，尤其请勿将翻面时的高处松夹动作用于真机。

## 环境

在解压后的项目根目录操作。测试平台为 Linux x86-64、Python 3.12.14、MuJoCo 4.2.0、NumPy 2.5.5。依赖已锁定。不需要 GPU 或显示器。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest discover -s tests -v
```

## 先看同一开局的两种结果

```bash
python case.py 20007
python case.py 207118928615574724 --reverse
python case.py 20007 --standard --json
```

第一局 J 被推开 252.49 毫米。原版超时，新版在 26.76 秒完成。第二局是反例，P 挤进其他字母之后，新版翻面时超时。第三条命令可检查标准推力。也可以传入自己的非负整数种子。默认采用双倍外力，`--reverse` 仅反转 Y 分量。每行事件依次给出仿真时间、阶段、字母、世界坐标（毫米）和字母表面法向量的 Z 分量。接近 −1 表示背面朝上。

## 核验已归档的成绩

```bash
python study.py check results/plan.json --out results/trials.jsonl
python summarize.py --check
python crosscheck.py
```

前两条命令检查代码摘要、随机开局、行序、通过数、配对关系、置信下限和完整汇总。第三条命令把原环境、评分器和单个策略复制到临时目录，仅在外力赋值处应用倍数。它用独立子进程复跑各方向每种推力目标和每种配对结果首次出现的开局，逐字段比对上游返回值。它不改动项目中的文件。

## 重新仿真

```bash
mkdir -p work
python sim/eval.py --trials 3 --jobs 2 --output work/smoke.json
python study.py run results/plan.json --out work/repeated.jsonl --jobs 4
python summarize.py --log work/repeated.jsonl --out work/repeated.json
```

第一条仿真命令快速试跑五项。后面两条完整重做 14,000 局并汇总，建议预留几十分钟。中断后使用相同命令可接着已写完的记录运行。原始试验逐行保存在 `results/trials.jsonl`，配套的 `.plan` 文件是清单的 SHA-256。不同 CPU 或数值库可能导致边界接触轨迹不同，请以实际复算结果为准。

需要另外抽题时，给新文件取独立的名字。下面抽取每组 20 个新种子，合计 280 局。开发阶段的 600 局另有独立重放命令，其输出文件需要是新路径。

```bash
python study.py freeze work/fresh.json --n 20
python study.py run work/fresh.json --out work/fresh.jsonl --jobs 4
python summarize.py --plan work/fresh.json --log work/fresh.jsonl --out work/fresh-summary.json
python history/replay.py --out work/replayed-dev.jsonl --jobs 4
```

## 文件说明

- `sim/policy.py` 直接交给评分器运行。只导入 math 和 NumPy。策略在 500 Hz 的仿真步中输出关节和夹爪命令。每个动作阶段的名字也会被评分器用于触发推力、检查转动或判定结束。
- `policy_readable.py` 为含注释的等价源码。`python pack.py` 去注释和多余缩进，校验 Python 语法树相同后重建提交文件。请在副本中修改，正式清单会检查原文件摘要。
- `baseline/copula.py` 是 5,081 字节的上游策略。`history/` 保留增加拨回和避碰后的两版开发代码。
- `docs/protocol.md` 记录测试设计和成功条件。`results/summary.json` 内的 `release_failures` 列出每次新版失手的种子。正式清单中的种子按十进制字符串保存，请勿经过浮点数转换。
- `results/development.jsonl` 只用于展示代码迭代。原版、拨回版、中间点版、提交版在原方向各做 100 局，另有原版和提交版在反向各 100 局。
- `LICENSE`、`NOTICE.md` 与 `assets/agilex_piper/LICENSE` 保留上游许可和贡献说明。

实验缘起见[翁家翌的邀请](https://x.com/Trinkle23897/status/2137792253796175998)和[复测说明](https://x.com/Trinkle23897/status/2138156935421755597)。本地社区环境的分数仅对应本包规定的开局、动力学、输入和评分准则。
