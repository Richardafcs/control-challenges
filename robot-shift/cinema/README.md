# 《借光》制作与复现

[放映厅](../index.html) · [15 秒对照](../media/one-ball.mp4) · [导演手记](../docs/borrowed-light.md) · [只查一球](../docs/one-return.md)

以下命令都在 `robot-shift` 根目录运行。**观看和复查实验不需要编译渲染器。** 整片用 CPU 拍摄，逐帧重建很慢。想看动画如何生成，可以先试十几帧。

公开版不含《借光》正片。下文的 `cinema.verify` 和复用原片音轨的命令需要本地的 `media/borrowed-light.mp4` 或自行制作的成片。仿真和三维渲染不需要原片。

## 先拿到运动

[控制器](../rally/player.py)观察两个合成视角，按照物理模型估计来球、窗口和下一拍。每隔 10 ms 生成两臂的速度请求。仿真每 2 ms 推进一步。运行下面几步只需 Python 3.12 和[基础依赖](../requirements.txt)。最后一行还需要能解码 H.264、AAC 的 FFmpeg 和 ffprobe。

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m cinema.capture --out work/night
python -m cinema.hands --out work/night
python -m cinema.echo --check work/night
python -m cinema.edit
python -m cinema.verify
~~~

- [capture.py](capture.py) 从初始条件重新运行三局，每局核对[原始记录](../results/rally/trials.jsonl)。`a` 和 `b` 是压力组同一布局下两个风向的完整控制。`tape` 是在 B 风向下重放 A 指令。检查 8 次与 24 次两种目标共用的指令前缀、两路画面和第一次不同的指令。`npz` 存位置、四元数、球心与速度、时间、窗口、RGB 视图和控制请求。`json` 存事件及场景。
- [hands.py](hands.py) 记录协商与片尾表演 `pact`、`outro`。用脚本安排机械臂目标，实际姿态由伺服仿真产生。按键行程由几何压入量确定，向腕部施加单向弹性反力。没有听觉策略。球赛不使用这些按键。
- [edit.py](edit.py) 把每一格胶片映射到相应的仿真时间。负片里的动作顺序不变。三次触拍特写在相同的分镜时刻经过冲量步的起点，仿真在该步结束时登记命中。停帧不外推球路。完整接触模型、误差和边界见[单球说明](../docs/one-return.md)。
- [echo.py](echo.py) 独立检查片尾五次按键与 B 局最后五次触球的间隔和左右次序。[verify.py](verify.py) 逐帧解码成片与短分屏，核对帧数、尺寸、时长、色彩标记和音轨，检查试听摘录同混音中相应时段的相关性，还会在解码后的声道中找出最后五次触球和对应五次按键的短促音头，检查是否错位。对含软字幕的版本还逐字、逐时刻核对两轨字幕。

## 再装摄影机

已测试 Debian 13、x86-64、Python 3.12.14、GCC 14.2、Embree 4.3.3、GLM 0.9.9.8、FFmpeg 7.1.5。需要有 Python 开发头文件、OpenMP、libx264 和 AAC 编码支持。Python wheel 和系统库均由使用者安装。下面的 `sudo` 命令仅供 Debian 环境准备依赖。假定上面的 Python 3.12 环境仍在使用。

~~~bash
sudo apt-get install g++ libembree-dev libglm-dev ffmpeg fonts-noto-cjk fonts-urw-base35 fonts-dejavu-core fonts-dejavu-mono
python -m pip install -r cinema/requirements.txt
bash cinema/build.sh
python -m cinema.continuity
python -m cinema.soundedit --sheet work/cues.json
~~~

[程序](build.sh)在本机编译 `cinema/shutter*.so`。它按当前 CPU 指令集优化，别把编译结果移到另一台机器上。若头文件在额外的目录，可设置 `HDRINC`。拍摄默认用四个绘制线程，`--threads` 可调整数量。镜头内的系统字体路径在 [enamel.py](enamel.py)，随项目附带的字形见[字形许可](fonts/README.md)。

[continuity.py](continuity.py) 检查各局时钟的单调性、相邻镜头的接点、用于比较的共同摄影机轨迹、租时、末段实时速度和虹膜的几何空间。它还在原采样步和快门插值段上检查球与电影加装的导轨、窗框和布条的间隔。这些检查只适用于拍摄的场次。评分器自己对窗口做保守检验，剩余空间不能保证为正就停下。电影里额外的几何检查不改分数。

`soundedit` 的 `--sheet` 单独运行会导出剪辑清单，含 477 次放置，记录使用的片段、时间和参数。音乐、雨声、机械声等取自 Sound 制作的 14 条原始录音素材。交付文件只包含完成的混音。可以从成片无损复制 AAC 码流给新画面。单独还原各个分轨或从零混音需要原始 WAV，包里没有这些文件。

## 拍一小段

下面使用全片的第 167 到 180 帧，含首帧、不含 181。第 171 帧的曝光中心对准第一局触球的冲量步起点。短片段重新编码相应长度的声音。

~~~bash
python -m cinema.shoot --out work/try --range 167 181 --width 768 --quality 3 --spp 4 --fmt png
python -m cinema.check_grade work/try --range 167 181
python -m cinema.conform work/try work/try.mp4 --range 167 181 --fmt png --audio media/borrowed-light.mp4
~~~

[check_grade.py](check_grade.py) 在压缩前比较相机原图和灯光处理后的画面。对所有发生过变化的像素，检查其视线会不会经过球体。每段曝光连同首尾取 25 个时刻，按光圈、焦距和像素大小放宽球的半径。若有可疑像素，会报出帧号并以非零状态退出。可以加 `--steps 65` 进行更密的抽查。这个检查只针对额外的灯管柔光和渐变减光，范围不包括三维绘制、去噪、镜头光晕、片名与视频压缩。

也可以拍海报。海报使用同一套眼睛和球局布景，另换构图和屏幕字样。分屏的角度、光线与左右的观看时钟一致，使用单独的音效混音。制作分屏需要额外时间和磁盘空间。

~~~bash
python -m cinema.one_sheet work/poster.jpg
python -m cinema.paired work/one-ball.mp4 --audio media/one-ball.mp4 --copy-audio
~~~

## 重建全片

整片有 2,530 帧，24 fps，2048 × 858。前 2,397 帧需要三维绘制，最后 133 帧署名由合成阶段生成。给本地工作文件留出至少 10 GB。以下顺序让触球和窗边特写优先使用更多光线样本。已完成的帧会被跳过。更改配置后请另用空目录，避免混入旧图。输出电影、提示清单等请指定未占用的路径。

~~~bash
python -m cinema.shoot --out work/cut --width 2048 --quality 3 --fmt png --spp 16 --shots middle edge adapt slit
python -m cinema.shoot --out work/cut --width 2048 --quality 3 --fmt png --spp 8 --shots room
python -m cinema.shoot --out work/cut --width 2048 --quality 3 --fmt png --spp 8 --shots meter eye road pupil
python -m cinema.conform work/cut work/borrowed-light.mp4 --fmt png --crf 13.5 --preset slow --audio media/borrowed-light.mp4 --copy-audio --captions
python -m cinema.verify --feature work/borrowed-light.mp4
~~~

[conform.py](conform.py) 调用背景灯柔光处理，需要保留 `work/night` 的原始运动记录。经过这一步后，合成片头淡入、片名与字幕卡，输出 Rec.709、有限范围的 H.264 及立体声音轨。`--captions` 加入可选的中文和英文声音字幕，默认关闭。放映页内置中英文声音字幕，载入本地影片后可切换。不同 CPU、编译选项、字体、库版本与编码器都可能影响像素或文件校验值。

若要生成能放进普通 Git 仓库的拷贝，可在同一批原始帧上改用两遍编码。下方命令将视频的目标平均码率设为 7,250 kbit/s，复用已有的混音。打包前检查输出大小，每个文件须小于 100 MiB。只有在输入目录已做过与这里相同的背景灯处理时才加 `--graded`，以免重复调色。

~~~bash
python -m cinema.conform work/cut work/web.mp4 --fmt png --kbps 7250 --preset slow --audio media/borrowed-light.mp4 --copy-audio
~~~

## 余光

[原速看完整一局](../media/twelve.mp4)　·　[定格看最后一拍](../book.html#last-hit)　·　[拍摄](twelve.py)　·　[声音](twelve_sound.py)　·　[核对](verify_twelve.py)

两盏拍灯一冷一暖，中间十二格灯，每秒熄一格。灯和监视器是为这段短片造的布景。镜头不动，三块画面共用一次仿真。上半部是正片付费局 B 的动作，发球后两只拍轮流接回，一共 24 次。每次球过窗后的短促推力由仿真施加。送气声、窗边的小布条、按秒付费、玻璃上的反光都属于美术和声音设计。靠近镜头的喷口刚打开时，白雾会遮住球。我把这一侧雾滴最初几十毫秒的亮度压低，让球从窗边露出来。控制器收到的两幅图不含这些光效。

两块屏幕直接用每次决策收到的相机阵列作纹理。仿真每秒给出 100 对图像，影片每秒取其中 50 对，保留原有的延迟、抖动、干扰和偶发的球像丢失。屏幕经过镜头、发光材质和视频压缩。要读原始像素，请用 `work/night/b.npz` 的 `eyes`，`clocks` 两列依次为决策时间和曝光时间。

全片 13 秒。柜台计费的 12 秒包括 0.93 秒开机和 11.07 秒比赛。以零为第一帧，46 到 599 的标称曝光中心对应仿真 0 到 11.06 秒、从零起算的偶数号决策。相机用 10 毫秒快门，开始时截到记录边界，遇到击球冲量就分开曝光再按时长合成。最后一秒停在仿真末帧 11.07 秒，让灯光和回声消退。下方显示最后收到的那一对图像，没再补一段球路。

[最后一拍的三联照](../media/folio/last-touch.jpg)来自 B 局的最后三个物理采样，时刻依次为 11.066、11.068 和 11.070 秒。[固定机位](last_touch.py)贴近红拍，快门宽度为零。相邻照片间隔 2 毫秒，竖屏视频的相邻画面间隔 20 毫秒。这三张是从动作记录另拍的。

[判定触拍](../rally/plant.py)用的是离散时间步。中图取应用冲量的那一步起点，球面到拍面沿法向的带符号间隙约为 −0.23 毫米。这个数反映时间步的精度，不能用来估算球的形变。右图是这一步结束时的记录，球面已经离拍面约 4.22 毫米，竖直速度从向下变成向上。仿真就在这一步结束。没有继续计算下一次过窗。

在前面生成 `b.npz`、编译摄影机之后，另留约 2 GB 存图。前三条命令分别用于重绘、使用成片的混音合成、导出拟音清单。单独核验只需要基础仿真环境和 FFmpeg。

~~~bash
python -m cinema.twelve work/twelve
python -m cinema.twelve work/twelve --conform work/twelve.mp4 --audio media/twelve.mp4
python -m cinema.twelve_sound >work/twelve-cues.json
python -m cinema.verify_twelve work/twelve.mp4
python -m cinema.last_touch work/last-touch.jpg
~~~

核验会重跑原局，比对成绩和最后一次定下击球目标的时刻，再读视频。逐帧检查球附近的橙色区域、两路屏上橙点与原始输入的重叠、灯格倒数，以及 25 声击球的时间。屏幕检查包括干扰点。它能检出明显的错位或错时，不能证明隔着一层玻璃拍下的图像与相机字节完全相同。

## 画面从哪里来

| 制作问题 | 主要文件与方法 |
| --- | --- |
| 球拍、运动和取景 | [players.py](players.py)、[booth.py](booth.py)、[optics.py](optics.py)。从刚体轨迹放置模型，计算三维机位、镜头位移、景深和拉焦。相机与演员都可以在曝光中移动。 |
| 如何在近处看见两种触球 | [shoot.py](shoot.py) 在曝光跨过冲量步起点时拆开快门区间，线性光空间合并各段，再加镜头光晕和颗粒。球的仿真没有自旋。 |
| 高架、店面、闸门和雨 | [district.py](district.py)、[elevated.py](elevated.py)、[weather.py](weather.py)、[shingle.py](shingle.py)。体积雾按视线采样遮挡，雨滴与积水有单独的高光、扰动及反射。 |
| 漆面、磨损、湿地和透光 | [material.cpp](material.cpp)、[studio.py](studio.py)。在零件坐标中产生噪声和磨痕，扰动法线与粗糙度。用 Embree 追踪光线、软阴影、近场遮蔽和有限次反射。球壳透光使用近似模型，另为牌面水珠计算折射和反射。 |
| 相机里的相机 | [iris.py](iris.py)、[scope.py](scope.py)、[telltales.py](telltales.py)。布条辅助读出风向。小屏幕按图像时钟选择两张合成图。镜面倒影与虹膜叶片存在于三维布景中。 |
| 一枚代币 | [token.py](token.py)、[meter.py](meter.py)。斜面直段按均质圆盘的无滑滚动算，接上抛落和缓冲段。此处没有运行打球策略。 |
| 原始采样和后期 | [制作级采样器](material.cpp)对镜头、像面和时间使用扰乱的 [Sobol 序列](https://www.pbr-book.org/4ed/Sampling_and_Reconstruction/Sobol_Samplers)。先取四个样本，再依据相邻像素的估计选择基础、两倍或四倍预算。[去噪](finish.py) 使用 Open Image Denoise，之后做高光压缩、色彩调整、光晕与颗粒。去噪网络没有进入控制循环。 |
| 背景灯随镜头移动 | [optical.py](optical.py) 把摄影机光线投回布景，给部分侧墙灯管和背板加柔光。开场跟拍、横移和三次触球特写还做了渐变减光。原速长镜头横过灯墙时，略微压暗和柔化画面两侧，退入光圈时逐渐撤掉这层处理。保护区域覆盖球体在快门内扫过的投影。只处理当帧已有的颜色。 |
| 音效和节奏 | [soundedit.py](soundedit.py) 把击球、按键、送气、投币和乐句接到各自的片中时钟。可听到的接触声是拟音，仿真只提供事件时刻。 |

### 球的保护范围怎么算

摄影机和球在同一段曝光内一起运动。绘制器按这段首尾的三维位置对球心作线性插值，换成运动中的镜头坐标，投影可能走弧线。只保护起点和终点会漏掉中间，虚焦也会把球的边缘摊开。

`optical.swept_region` 把每段曝光再分八段。设 `B` 是镜头到世界的基向量矩阵，`P` 是两端镜头坐标下球心的线性插值。`B` 也在变化，因此 `BP` 与世界坐标中的相对位移相差一个二次项。它的长度至多是 `||ΔB ΔP|| / 4`。把这项加到球半径上，再用这段里 `B` 的最小奇异值下界换算到镜头坐标。随后加上散焦范围，用球面切线投影围住整段，再为像素内的随机取样和栅格化留边。`check_grade` 另从实际变色的像素出发反查视线，不调用这个投影函数来划定检查区。离散抽查依然可能漏过两个采样时刻之间的情况。

[模型](piper.npz) 已经转换好，直接编译拍摄即可。要核查来源，可以另装 `trimesh==5.2.6`，取 [Menagerie 该提交的 agilex_piper/assets](https://github.com/google-deepmind/mujoco_menagerie/tree/3b78155ed197a4dd19a744dafb7a1144631165bf/agilex_piper/assets)，运行 `python -m cinema.mesh path/to/assets work/repacked.npz`。这个包只含可视化网格。物理计算仍从 [piper.xml](../assets/piper.xml) 提取模型参数。
