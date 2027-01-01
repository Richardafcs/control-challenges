# 借光 · ROBOT SHIFT

末班车开走了。两只球拍还想再打一局。

[![借光。老式读数屏和一只映着两台机械臂的眼睛](media/borrowed-light.jpg)](docs/borrowed-light.md)

**[《借光》制作手记，含剧透](docs/borrowed-light.md)** · [15 秒分屏慢放](media/one-ball.mp4) · [中文字幕](media/borrowed-light.zh.srt) · [English CC](media/borrowed-light.en.srt)

公开版保留了短片对照、剧照和交互回放。《借光》和《这一拍》的完整视频不随仓库分发。

在 GitHub 点 **Code → Download ZIP**。解压后打开 [index.html](index.html) 看分屏慢放、听「片尾的回声」。有《借光》MP4 的读者可点「本地正片」载入影片并切换中英文字幕。观看和试玩无需安装开发工具。三维回放需要支持 WebGL 2 和 gzip 解压的新版浏览器。

解压后还可以翻[《双燕球社·夜场特刊》](book.html)。在制作手记中载入本地《借光》后，可以点剧照回看片段。[把第四十秒的镜头转到正面](book.html#borrowed-light--窗前那条缝)，看看球没碰到窗框，红灯为什么就亮了。翻到[第二篇](book.html#one-return)，盯着球切换前两张，看看青拍动了哪里。

## 同一阵风，两种打法

[![同一颗球在青拍上落在不同位置，点开看两种回球](media/one-ball.jpg)](media/one-ball.mp4)

**[先看这 15 秒](media/one-ball.mp4)**。风换了方向，两边的青拍都打到了球。照搬上一局的动作，打回去的球就偏了。看着球调整位置和角度，球穿过窗，红拍也就有球可接。

**[《这一拍》图解](docs/aim.md)**。打在拍心附近的球，为什么反而没过去？[换到新场地，自己救一球](media/one-more.html)。

[《余光》原速一局](media/twelve.mp4)　上面是球桌，下面是球手收到的两路图像。最后一拍前，大橙点去哪儿了？[停下来切换三张照片](book.html#last-hit)。

English subtitles for [One Return](media/one-shot.en.srt) and the [15-second comparison](media/one-ball.en.srt).

[球到了，照片还在路上](media/delay.html)　青拍已经打到了球，照片里的球却还在往下落。慢放同一球，试试从定好目标以后就不再看新画面。[存下这一刻](media/delay.png)。

[风起后，给它看几眼？](media/one-look.html)　风把球吹偏了。青拍只靠风前拍的图也能打中。按「看五眼」，试试回球离窗框有多远。

[自己试一拍](media/one-return.html)　把「转拍面」关掉，只让它挪到球底下。打到拍心了，球能过窗吗？

[换一批场景看看](media/eight.html)　在压力组按一次「下一拍」。每盏灯代表一局，熄灭表示这一局没有接到选中的拍数。试着在第二拍切到常规组，或者在第八拍切到变频组。

### 机械臂会什么？

**手写的、基于物理模型的视觉反馈控制策略。** 两幅相机图告诉它球和窗在哪里。它根据最近几帧估计球会落到哪里，再倒推该怎么挥拍，才能让回球遇上移动的窗口。随着新图像到来，它会改计划，接近触球时锁定目标。找球、预测、算出挥拍角度的几种算法合起来，就是它遇到不同情况时的打法。

电影用的是第一版 `Player`。后来改过发球和侧倾的 `Follow` 在另抽的 1,024 个变频布局里，有 1,014 个能在**两个风向下都连续接回 64 次**。这说明它适应了这批新局面。剩下十个布局里有七个连第一球也没送过去，风都还没起。全部结果来自仿真，控制器用的是简化相机画面。片中的雨夜、球馆和人物表演由电影制作另行完成。

[单球拆解](docs/one-return.md) · [闭眼实验](docs/look.md) · [横移和侧倾](docs/aim.md) · [看相机原图和三维球路](media/window-rally.html) · [最后一批新布局](docs/holdout.md) · [影片复现](cinema/README.md)

## 四项任务

| 任务 | 两局之间偷偷改什么 | 机器人能测到什么 | 怎样得分 |
| --- | --- | --- | --- |
| **01 盲盒称重** | 把两个外观相同的箱子互换重量 | 左右夹爪的竖直载荷 | 同时举起，重箱送进绿框，轻箱回原处。两个落点都要在 9 mm 以内 |
| **02 弹簧闸门** | 改变按钮推动闸门的传动比 | 闸顶相对桌面的高度 | 一臂持续按住按钮，一臂推箱过闸。压浅了会撞闸，压深了会超程。之后要松手复位 |
| **03 跷跷板稳球** | 在同一时刻把球向相反方向推 | 有延迟的球心位置 | 只能压两端。先稳住球，受推后再追回。最后半秒须持续留在目标带内，速度也要足够低 |
| **04 双拍穿窗** | 球每次过窗后，把三轴短促扰动全部反向 | 正面和俯视两路延迟图像、拍面位姿和伺服参考状态（本片策略只读图、时钟与伺服参考状态） | 整颗球越过移动窗口，对面还要接住并回击。连续完成 8 次，需要 9 次有效击球 |

两台 AgileX PiPER 在 MuJoCo 中以 500 Hz 仿真，控制器以 100 Hz 输出指令。前三项控制夹爪位置和半开度，第四项控制拍面三轴平移与两轴倾转。均使用手写反馈控制，无需训练或 GPU。统计单位是一对相同布局，隐藏条件相反的两局都成功才算过关。

[88 秒四项演示](media/robot-shift.mp4) · [演示镜头说明](docs/film.md) · [前三项 3D 回放](media/replay.html) · [挑战说明](docs/play.md)

在[双拍穿窗](media/window-rally.html)中点「分屏复盘」，再点「图像首次不同」。此处对比两个风向下的实时控制。选择「复播对照 B」后，两边都受到同一阵风，只有一边按新画面改动作。

<details>
<summary>查看两项动态任务的成绩、改进过程与失败案例</summary>

## 球路真要一直看吗

在[双拍穿窗的 9,472 局测试](docs/rally.md)中，实时估计球路和窗口节奏，8 次目标在常规、压力、变频三组分别通过 **256 / 256、255 / 256、233 / 256 对**。在另一种风向下照搬参考策略录下的动作，常规、压力和变频组各自的 512 个单局都没能连过 8 次。变频组固定使用标称频率，只通过 60 / 256 对。

[另抽的 64 次长回合](docs/endurance.md)从一次发球开始，中途不复位。压力组 128 对全部过了第 8 次，到第 64 次还剩 121 对。变频组同时增大了相机干扰，在第 8 次有 112 / 128 对通过，到第 64 次只有 76 / 128 对。见[分段统计](results/endurance/summary.json)。

[穿窗剖面](media/clearance.html)可以逐球检查两种风向。把最低余量设为 5 mm，64 次压力组剩 **109 / 128 对**，变频组剩 **42 / 128 对**。点变频组下的“逐球看穿窗剖面”，可以检查第 119 对 B 局的第 31 次尝试，间隙下界只剩 0.084 mm。这是对原记录的[事后分析](docs/clearance.md)，没有改变过关判定。

## 第 38 次穿窗，谁能接着打？

[34 秒竖屏版和交互读数](media/point38.html) · [下载 MP4](media/point38.mp4) · [同风向分屏](media/late-roll.html#clip=3&t=0.550&diff=1) · [四种策略逐球对照](media/follow.html#mode=shift&vs=roll&pair=5&step=38)

同一阵风，原策略在第 38 次过窗时停下，间隙下界为 −0.124 mm。另一边在接球前用刚收到的图像调整拍面侧倾，第 38 次留下 25.219 mm，最终打满 64 次。两边在第一次接球前就发出了不同指令。打开分屏，点“指令首次不同”，可以对照两侧使用的相机图像。

换一批变频布局，在同样的 128 对上比较[四种策略](docs/follow.md)。原策略通过 **64 对**，只改发球通过 72 对，只改接球侧倾通过 121 对，两项合用通过 **128 对**。这里重新测量了原策略，与早先的 76 / 128 分属两批。

随后锁定合并策略，[再抽 1,024 对](docs/holdout.md)。**1,014 / 1,024 对**在两个风向下都连续完成了 64 次回击。按布局计的通过率为 **99.02%**，Wilson 95% 区间为 98.21%–99.47%。其中 **993 对**每次都至少留下 5 mm。10 个失败布局里有 7 个在第一阵风出现前就没过窗。[看第 23 对相隔 2 毫秒的回击](media/limit.html#clip=3&t=0.650)。

## 七次撞挡都救回来了吗

[第二轮的七次失败](docs/guard.md)在同一施力方向下全部通过，分段防护版最小余量为 4.10 至 9.01 mm。打开[并排回放](media/guard.html)，点数字选原局，点曲线查看球面离端挡多远。

冻结控制器后再抽 7,168 对。普通压力条件下通过 **4,095 / 4,096 对**。单独挑近端强推过 968 / 1,024 对，再叠加更慢、更嘈杂的测量和变化的推球时机，降至 **262 / 512 对**。[逐组结果和失误分析](docs/guard.md)保留了全部反例，也记录了[多留 0.6 mm 的代价](docs/reserve.md)。

## 回看最早的急刹动作

球在 2.56 秒被向右推。原版直到撞上端挡也没来得及减速。第二轮急刹版在目标带内多留了 7 mm，在测到突然滚动后加大反向倾角，救回同一局。左边在触发碰撞时停帧，右边继续到判定结束。

![原版撞到右端挡，急刹版在相同推力下回到目标带](media/rescue.gif)

首轮每项抽 256 对，原版在常规条件下三项各通过 **256/256 对**。增大干扰后，称重和闸门仍各通过 **256/256 对**，稳球降到 **227/256 对**。用反例调整后，独立另抽 512 对稳球布局。压力条件下，原版通过 **459/512 对**，急刹版通过 **505/512 对**。剩下 7 局全部撞到更近的端挡。

最早两轮共记录 16,384 局，包含对照组和输入倒序组。见[初版报告](docs/results.md)、[最早三项的 26 秒演示](media/demo.mp4)和[评分规则](docs/protocol.md)。

</details>

## 本地运行

下面的命令从本项目根目录开始，使用 Python 3.12。macOS 和 Linux 可直接在终端操作。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python run.py weigh 1931296754
python run.py weigh 1931296754 --flip
python run.py gate 678298013 --stress --masked
python run.py beam 1338953140 --stress --flip
python braking.py 1338953140 --stress --flip
python adaptive.py 4074399360 --stress --flip
python -m rally.run 8300406382957 --mode stress --goal 24
python -m rally.replay 8300406382957 --mode stress --transfer --out work/pair.html
python -m rally.duel --example --check
python -m rally.challenge --mode shift --goal 64 --pairs 4 --seed 42 --policy rally.follow:Follow
~~~

想改前三项的策略可以从 [starter.py](starter.py) 开始。这个模板已经能跑三项，在闸门任务中加了一个简单的读数滤波器。将下面一组布局跑完后，查看生成的回放。

~~~bash
python challenge.py --policy starter:Entry --pairs 4 --seed 42 --check-order
python replay_case.py gate 678298013 --stress --policy starter:Entry --out work/my-gate.html
~~~

用浏览器打开 `work/my-gate.html`。更多例子见[参赛与回放说明](docs/play.md)。双拍穿窗有[单独的策略和接口说明](docs/rally.md)，接受自定义的 Python 类。自己的测试独立于归档结果。

## 复核与来源

九份计划共含 **15,360 个不重复的布局种子、108,288 条单局记录**。一对中两个方向分别计为一条记录，旧场景、简化控制器和复播对照均保留。另有[闭眼实验](docs/look.md)和[横移与侧倾对照](docs/aim.md)，各用独立的 256 个新布局，分别保存 5,632 和 2,560 条记录。见[各轮分母及复测说明](docs/review.md)。

~~~bash
python verify_release.py --inventory
python verify_release.py
~~~

第一条只用标准库。第二条核对九项实验、两次补充检验、逐球剖面、四种策略的球路对照、最后的复测页面、逐拍灯板和放映页。可选的 `--video` 会解码影片并比对声音片段。它需要 FFmpeg、ffprobe 以及本地的 `media/borrowed-light.mp4` 和 `media/one-shot.mp4`。若只想检查一个实验，也可以选用下列命令。

~~~bash
python study.py verify
python confirm.py verify
python validate_guard.py verify
python validate_adaptive.py verify
python reserve.py verify
python -m rally.study verify
python -m rally.endurance verify
python -m rally.follow_study verify
python -m rally.holdout verify
~~~

上述命令检查方案、摘要、逐局顺序和汇总。加上 `--all --jobs 4` 可逐局重跑物理仿真。详见[第一轮预定方案](docs/protocol.md)、[第二轮预定方案](docs/confirmation.md)、[试验数据与复核步骤](docs/results.md)和[回放构建说明](viewer/README.md)。

四个任务为独立设计。仿真和可视化复用了 Copula Lab 的双臂设置、MuJoCo Menagerie 的 PiPER 模型以及 Three.js。见[来源说明](NOTICE.md)、[项目许可](LICENSE)和[模型许可](assets/LICENSE)。所有数据均来自本地仿真。前三项采用简化手爪接触，第四项用受控合成相机和无自旋球的法向冲量模型。未进行实机或第三方盲测，仿真指令不适用于直接驱动实体设备。
