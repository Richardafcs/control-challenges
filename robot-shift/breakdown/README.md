# 《这一拍》制作与复核

[两种打法](../media/one-return.html)　·　[救一球](../media/one-more.html)　·　[对照实验](../docs/aim.md)　·　[《借光》制作手记](../docs/borrowed-light.md)

**青拍已经打到了球。赤拍还要等多久？** 片中先让两颗球在拍面上多停一会儿，给观众时间猜。等镜头转到侧面，能看出两个拍面的朝向略有不同。让球继续飞，差别就很大了。

## 可以从这里暂停

| 片中时间 | 画面里的线索 | 怎样核查 |
| --- | --- | --- |
| 00:04 | 同一颗来球，左边靠近拍心，右边靠近拍边 | 在 B 风向下，取 A 风向当时用的指令。左边只换成在 B 算出的左右平移指令，右边只换侧倾。两份指令在同一套伺服与物理模型中分别运行。[轨迹与触球检查](take.py) |
| 00:16 | 两块拍子的朝向相差四度多 | 从碰撞施加冲量那一步起点的刚体姿态算两条拍面法线的夹角。这里拍子已经在运动。差异还包括拍面速度、触球位置等，不能把球路变化全归给这个角度。[原始单球记录](../docs/one-return.json) |
| 00:27 | 左右两边都只换侧倾，各自以反向那一局为底 | 换了风向，一边过不了。放大镜里球和框之间还留着光。记录最后一刻，在侧剖面测得球面距窗角约 0.79 mm。评分器无法保证接下来 2 ms 里一直留有空隙，于是在这一步前判停。画面不补画碰撞或反弹。[剖面与放大](paper.py) |
| 00:42 | 第一盏灯 | 用事先固定的[测试清单](../results/aim/plan.json)里第一处新场地，按清单顺序从左上角点灯。每处都要在两种风向下把第一记回球送过窗。[首对重放](first_pair.py) |
| 00:53 | 两盏灯没亮 | 一处在起风前就发球失误，另一处的 B 局回球太低。后一个例子可以[改变动作再打一次](../media/one-more.html)。这是事后复盘，计分板保持原样。[八种选择](lamp.py) |
| 00:58 | 画面变得很简陋 | 现在重看开头那一球的完整视觉反馈版本。正面和俯视图来自控制器实际收到的两幅 224 × 160 图。整倍放大。金色是随后画上的辅助标记。取机器人在 0.52 秒发指令时已经算出的[预测](../docs/first-aim.json)，此时最新画面拍于 0.50 秒。[锁定计划的时刻](vision.py) |
| 01:11.67 | 恢复仿真原速 | B 局从发球起头重放，一直打到淡出。前 21 格和后 179 格共用同一局、同一机位轨迹，衔接处不跳时。最后一段共 8⅓ 秒。[逐格与快门内检查](start.py) |

影片对比的是同一控制器在不同风向下算出的几路速度指令。拼接后的试验按预先保存的指令运行，播放期间不会继续读图改指令。最后展示的完整控制器 `Player` 会读图、估计运动、预测下一次接触和过窗位置。这是人手写的控制策略，无需神经网络训练。另一版长回合控制器 `Follow` 的成绩单独记录在[新布局复测](../docs/holdout.md)。

## 只复核，不拍片

从 `robot-shift` 根目录执行，使用[基础依赖](../requirements.txt)和 Python 3.12。最后一步还用到 FFmpeg、ffprobe 和本地的 `media/one-shot.mp4`。公开版不含这部讲解片，没有原片时可跳过最后一步。无需下载电影摄影机的依赖。

~~~bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python tests/test_aim.py
python -m unittest discover -s tests -p test_cue.py
python -m breakdown.take
python -m breakdown.first_pair
python -m breakdown.vision --check
python -m breakdown.lamp --check
python -m breakdown.verify
~~~

[成片检查](verify.py)从压缩视频里读出三列共 768 个灯位，逐灯对照两个风向的测试记录。它还核对镜头内的两路传感图、辅助线、放大镜对应的几何间隙，以及原速段的 18 次击球声。复算每个布局的指令替换及完整试验，可以运行 `python -m rally.aim verify --repeat --jobs 2`。

## 从仿真轨迹重拍

先按[正片制作说明](../cinema/README.md)安装仿真环境。保留两路视图、全部姿态和记录的时间戳。

~~~bash
python -m cinema.capture --out work/night
python -m cinema.hands --out work/night
python -m breakdown.take --out work/one-shot
python -m breakdown.first_pair --out work/one-shot/pilot
python -m breakdown.vision --check --captures work/night
~~~

完成正片制作说明中的渲染依赖安装和编译后再运行下面这些命令。若已按正片说明拍完 `work/cut`，可以跳过第一条。使用 CPU，完成重拍需要较长时间。中途停止三维绘制可以在原目录继续，改变采样质量或机位时请换空目录。

~~~bash
python -m cinema.shoot --out work/cut --width 2048 --fmt png --quality 3 --spp 8 --shots gust same read dance
python -m breakdown.record --out work/one-shot/views --spp 8
python -m breakdown.arena --out work/one-shot/bridge
python -m breakdown.start --out work/one-shot/bridge
python -m breakdown.example --out work/one-shot/bridge
python -m breakdown.sound --sheet work/one-shot-sound.json
python -m breakdown.sound --split --sheet work/one-ball-sound.json
python -m breakdown.cut work/reprint.mp4 --movie work/cut --audio media/one-shot.mp4 --copy-audio
python -m breakdown.verify --path work/reprint.mp4
~~~

[摄影机](path.py)与[渲染](prism.py)以同一套参数拍对照。来球、停住环绕、出球分别取景。停在触球处的绕拍保持物理时间不动。判停的一边固定在记录的最后一刻，另一边按原来的时间继续。[剪辑表](cue.py)的计数从零开始，末端不含，24 fps，共 1,920 帧。[合成](cut.py)将字幕和标线直接放入 1920 × 1080 的画面，静音也可以看。

[声音剪辑表](sound.py)从程序输出，讲解片和 15 秒对照各有一份。讲解片的普通话旁白使用 Sound 合成的虚构声线。拟音根据动作时刻剪辑，音乐和环境声与正片共享部分素材。从成片复制混音需要本地的 `media/one-shot.mp4`。`--copy-audio` 复制其中的 AAC 音轨，不需要原始音效、声线或合成服务。
