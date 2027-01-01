# 重建回放和演示

仅运行仿真、打开现有页面或用 `replay_case.py` 录制自己的局面，都不需要重新构建前端。预生成的独立文件放在 [media](../media) 目录。

## 《借光》与散场后的互动页

[正片的三维拍摄与声音](../cinema/README.md)和[《这一拍》的制作与复核](../breakdown/README.md)有单独的说明。下面的页面从项目根目录运行生成命令。`--check` 只比较现有页面，去掉它会重建对应文件。若同时维护三套合集的总入口，另给 `viewer.screen` 传 `--bundle ..`，单项目不用这个参数。

~~~bash
python -m viewer.screen --check
python -m viewer.book --check
python -m viewer.turn --check
python -m viewer.knock --check
python -m viewer.subtitles --check
python -m viewer.switches --check
python -m viewer.survival --check
python -m viewer.look --check
python -m viewer.delay --check
python -m breakdown.lamp --check
~~~

- [放映页](../index.html)把两种声音字幕和两组灯光时刻放进页面。请保留同目录下的 `media` 文件夹。默认可看 15 秒分屏和体验片尾互动。要播放《借光》，点「本地正片」选择自己的 MP4 文件。文件仅在当前页面读取。在屏幕下方显示声音字幕，避免盖住店里的价牌和球拍。打开中英文字幕，用页面内播放器看正片，末段会有两行跟着节拍出现的字。青色的高音字排在上方，橙色的低音字排在下方。每个字在当次击球或按键时出现，横向间距按实际时间差排。拖动进度条、减速或暂停都会跟着影片时钟走。原生全屏、画中画或支持字幕的独立播放器显示文字说明。
- [明早见](../media/after-hours.html)是片尾的虚构互动。在放映页听完两段声音后也会出现。用鼠标或手指敲门，键盘可聚焦画面后按空格或回车。下一轮会清掉上一轮的节奏。每次触发相隔至少 60 毫秒，避免一次按键重复触发。关掉页面不会保留节奏。没有录音和联网功能。
- [试一拍](../media/one-return.html)比较四种速度指令组合和完整策略。[开关的实际含义](../docs/one-return.md)。
- [逐拍灯板](../media/eight.html)按单局看三个分布，灯的位置在同一组的两个板上对齐。
- [球到了，照片还在路上](../media/delay.html)可以停在触球前后，比较此刻和最后收到的照片，还能试试定好目标以后不再看球。用浏览器的打印功能可以留下一张横版的单球对照图。
- [风起后看几眼](../media/one-look.html)的灯按一对场地计。每一档都重放片中的 B 风向，核对经过窗口的每一个截面。相机原图使用 PNG 无损存储。下方的预测图来自 [guess.py](guess.py)，展示相同传感器输入下的两种落点估计。[实验方案与结果](../docs/look.md)。
- [这球低了，怎么救？](../media/one-more.html)显示一处没过窗的场地。另用三种动作做[逐项复盘](../docs/aim.md)，每次从同一记发球重新仿真。

除放映页外，上列六个 HTML 都可以单独分发。要看[《这一拍》](../media/one-shot.en.srt)和[十五秒对照](../media/one-ball.en.srt)的英文字幕，可在本地播放器中加载对应的 SRT。两份英文字幕按片中文字和解说意思翻译，保持原片的镜头时刻。

测试用已安装的 Chromium 与 `viewer/package-lock.json` 锁定的 Node.js 依赖。断网状态下检验操作、相机像素、灯和不同尺寸窗口中的排版。`check-screen.cjs` 和 `check-book.cjs` 可另加 `--rush /path/to/borrowed-light.mp4` 检查本地正片的字幕与片段。

~~~bash
npm --prefix viewer ci
node viewer/check-screen.cjs
node viewer/check-book.cjs
node viewer/check-turn.cjs
node viewer/check-knock.cjs
node viewer/check-switches.cjs
node viewer/check-eight.cjs
node viewer/check-look.cjs
node viewer/check-delay.cjs
node viewer/check-lamp.cjs
~~~

## 《双燕球社·夜场特刊》

解压后打开[夜场特刊](../book.html)。在[制作手记](../book.html#borrowed-light)中，点「载入本地正片」选择《借光》MP4，再点图回看相应片段。在播放器的进度条上用左右箭头逐帧走，右侧显示正片的分、秒和帧。图注只标出整秒，进度条使用每秒 24 帧的时间轴。四段都直接读取正片，自带中文字幕。打开目录可以按标题或正文搜索。读文章不用联网，点外部资料才会离开本地。

[一球实验记录](../book.html#one-return)把三次挥拍放在相同的机位，快门中心对准仿真第 0.596 秒。前两张是同一种风的不同打法。切到第三张会看到照搬的动作来自哪一局。画面来自电影的调色序列。像素受曝光时长、焦点、光线和景深影响。要检查接触请读[实验原文与原始数值](../docs/one-return.md)。

核对时，`--check` 只用 Python 标准库，重算文件内的正文指纹和来源指纹。重排版使用 Pandoc 3.1.11.1 读取 GFM、基础仿真环境中的时间轴与现有的插图。Markdown 是正文来源。单独修改排版请编辑 [book.in](book.in) 和 [book.py](book.py)。最后两条命令可选。重制插图需要 FFmpeg 和[影片的绘制环境](../cinema/README.md)。传入完成三维绘制、合成之前的 PNG 目录，由电影的合成程序为这七张图做同样的光学处理。

~~~bash
python -m viewer.book
python -m viewer.book --fresh
python -m viewer.book --stills work/cut
python -m viewer.book --portraits work/twelve
~~~

[《余光》最后一拍](../book.html#last-hit)的三张照片来自[单镜头的竖版画面](../cinema/README.md#余光)。切换「瞄好」「看丢」「打回」依次显示从零起算的第 596、599、600 帧。三张都是完整画幅，后两张下方保留的是同一次相机输入。用 `--portraits` 重做这三张时需要 FFmpeg。

### 窗前那条缝

[把《借光》第四十秒的镜头转到正面](../book.html#borrowed-light--窗前那条缝)。拖动照片或下面的刻度，按「转到正面」也可以。用键盘聚焦刻度后，左右键每次走一格。转到正面后再切换打法。照片全拍在同一个仿真时刻。滑动时只有机位变化，换打法时才会切到另一局。

[摄影程序](../cinema/turn.py)从片中窗边镜头起步，沿用原来的横向视场，把画幅加高到 3:2。61 张照片围着照搬动作的最后一个姿态拍。第 62 张是边看边调的同一时刻，沿用第 61 张的镜头。两张对照片在布景里共用灯光，仅改变窗灯的颜色。第一张与正片的曝光、颗粒和分辨率略有不同。转动期间不做二维变形。

[复核脚本](turn.py)核对两种策略的记录、风扰和入球速度，从第一次回击后重新积分到判停时刻，再计算球与窗的相对位置。要另存一份单页，运行第一行。余下几行用于重拍，需要[电影环境与动作文件](../cinema/README.md)。平时重新排版会保留特刊里的 WebP 照片。

~~~bash
python -m viewer.turn --check --out work/window.html
python -m cinema.turn work/turn
python -m viewer.book --turn work/turn
python -m viewer.turn --plates work/turn --check --captures work/night
~~~

## 球到了，照片还在路上

[对照图](../media/delay.png)是这张互动页停在触球处的打印版。两个时钟分别表示当前仿真时刻和最近送达那组图的曝光时刻。左右的三维照片用[同一台固定摄影机](stills.py)，每张只用一个物理步边界的姿态，两个画面共用同一套照片。照片序列的时间分辨率为 2 毫秒。相机每 10 毫秒采样，传输延迟 20 毫秒，右侧每隔五格才换一次。在时间轴或选中的时刻按钮上按左右方向键，每次走一格。逐格操作可以看到所有采样，自动慢放会受设备刷新与解码速度影响。

[复测程序](delay.py)分别运行原版和定好目标后停看的对照。它检查相机、指令、目标在何时改变，重算球心高度差，核对按键能跳到的各个事件。下面的球路图由相同物理时刻的球心、球拍中心、拍面法向和窗高绘制，计分仍取三维模拟结果。击球声取自十五秒短片，也是[敲门互动](knock.py)中用到的那个声音。详见[单球对照](../docs/one-return.md)。

`--check` 只需要基础仿真环境。它会重跑两局，检查网页文字、控制器原图、三维照片的文件校验值、两条投影轨迹和拟音。还可以用 `--captures` 对照电影拍摄用的运动文件。浏览器复核会逐一检查显示时刻、画布像素、相机原图，以及两颗球的 459 个投影位置。浏览器用图形处理器或 CPU 解码有损 WebP 时会有舍入差异，每张图都要求全部像素与其中一条完整解码路径吻合。照片校验不能代替重拍，若需在本地重拍，请先装好[电影的绘制环境](../cinema/README.md)，然后在机器人项目根目录操作。

~~~bash
python -m cinema.capture
python -m viewer.stills work/night/stills
python -m viewer.delay --plates work/night/stills --captures work/night --page work/delay.html
python -m viewer.delay --check --page work/delay.html
~~~

## 关门以后的镜头

[小巷里的镜头](lantern.py)把机械臂停在片尾的姿势，锁定摄影机，拍四次。第一张只剩街光。第二张照亮卷闸门。第三、四张各照亮里面的一只球拍。网页把这几次曝光按敲击时刻叠亮。若开启了系统的「减少动态效果」，只变更画面外的五盏小灯。

[声音](knock.py)从十五秒慢放的混音取出一次碰撞，从片尾听辨段的混音取出五次按键。门外的一声减速播放，门里的五声沿用片尾的左右顺序。按键的间隔来自敲门声在浏览器音频时钟上的间隔。浏览器不支持网页音频时，用页面时钟控制灯光。

已有的 HTML 内含四张照片和声音。前面的 `--check` 用这些素材检查模板，用 `--audio` 还可调用 FFmpeg 与两个音轨重新比较。要从三维场景重拍，先按[拍摄说明](../cinema/README.md)编译并生成动作。下面第一条命令需使用新目录。完成后再更新放映页。

~~~bash
python -m viewer.lantern work/locked
python -m viewer.knock --plates work/locked
python -m viewer.screen
~~~

## 重新导出 40 段轨迹

以下命令都从 `robot-shift` 根目录执行。先安装[仿真依赖](../README.md)。构建时使用 Node.js 24、npm 和 Chromium。`CHROMIUM` 环境变量可指定浏览器可执行文件，默认路径为 `/usr/bin/chromium`。

~~~bash
python viewer/export.py
npm --prefix viewer ci
npm --prefix viewer run build
npm --prefix viewer run check
~~~

- `export.py` 从首轮清单选出三项任务的首个布局，分别录制常规、压力条件下两种隐藏状态和两种控制器。稳球增加原版首次失败和开发中仍失败的两个布局，并增加急刹版。共 8 段称重、8 段闸门、24 段稳球。首轮参考与对照的回放按归档记录逐字段核对，开发后的急刹版与不带录制的重跑核对。
- 每个时刻记录所有刚体的世界位置、四元数、读数与相关物理量。位姿乘以 32,000 后量化为小端 16 位有符号整数。播放时位置线性插值，姿态做球面插值。渲染模型包含装饰材质、手爪和滑道标记，不参加计分。几何体、弹簧显示和可视化阴影只用于观察。
- `build.cjs` 使用 esbuild，将轨迹、网格、两轮统计、代码和许可合并为独立 HTML。`check.cjs` 在离线浏览器上下文中读取该文件，并验证按钮、两种结局、进度条、切换读数和 6 种显示宽度。它不向外发出请求。可以额外给出个人回放文件路径，相对路径以本目录为基准。

~~~bash
python replay_case.py beam 1338953140 --stress --policy braking:BrakingPolicy --out work/braking.html
node viewer/check.cjs ../work/braking.html
~~~

## 重做前三项的 26 秒演示与原预览图

以下命令还需要 FFmpeg 及 libx264。视频从上述真实记录生成。分镜有慢放及终局停帧，底部数字是实际仿真时间。没有音轨。`--proof` 仅渲染九张分镜检查图，保存至 `work`。完整渲染写入 `media/demo.mp4`。

~~~bash
node viewer/render.cjs --proof
node viewer/render.cjs
ffmpeg -v error -i media/demo.mp4 -vf "select='eq(n\,76)+eq(n\,184)+eq(n\,411)+eq(n\,622)',scale=830:-2,tile=2x2:padding=5:color=white" -frames:v 1 -q:v 2 -y media/preview.jpg
ffmpeg -v error -i media/demo.mp4 -filter_complex "[0:v]trim=start_frame=482,setpts=PTS-STARTPTS,fps=12,scale=880:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" -loop 0 -gifflags +transdiff -y media/rescue.gif
~~~

浏览器、渲染后端和编码器版本变化时，像素与文件摘要可能改变。计分使用独立的无图形 MuJoCo 路径。

## 重建双拍和稳球的离线回放

从项目根目录运行。模拟和构建分开，分数完全由 Python 的物理仿真决定。以下页面可在断网后独立打开，查看者不需要运行这些命令。

~~~bash
npm --prefix viewer ci
python viewer/guard_export.py
python viewer/rally_export.py
node viewer/check-lab.cjs
~~~

- [稳球复盘](../media/guard.html)包含第二轮的七次撞挡、第一轮的另一次、第三轮的两次、第四轮各组每种失败原因的第一个实例、针对第四轮新撞挡的事后试验，以及独立补测中两次结果改变的例子。刚体位姿以 100 Hz 记录。图中的球面间隙以 500 Hz 记录，硬接触在对应物理步判定。两侧的施力条件相同，先触碰的一侧在局末停帧。`python viewer/guard_export.py --verify` 只重新测量和比对，不写文件，也不调用 Node.js。
- [双拍穿窗](../media/window-rally.html)包含九局。长 24 次与对应的 A、B 短局，以及 B 局复播 A 指令的对照，选自首个压力组双向长局均成功的布局。之后是变频组里在线估计能过而固定节奏失败的首个 A 局，以及首次有失误的布局里的失败局。最后两局取 64 次独立压力组清单上的第一对。导出器会核对每局成绩和两局 64 次的所有回击时间。
- 每张相机图只保存相对公共底图有变化的像素。一个记录占 6 字节，依次为小端 16 位起点、连续同色像素数和原始 RGB 三通道。每帧均独立可解码，导出时逐帧核对还原后的全部像素。蓝色标记来自当时已算出的计划。橙色轨迹只使用已经经过的球位。场景位姿在相邻记录间插值，最后一个物理步和实际终局对齐。
- `check-lab.cjs` 使用断网的 Chromium，在 320、390、601、768、930 和 1340 像素宽度检查画布、切换球局、时序、逐帧和终局计数。另对每段双拍回放的三个时点，在浏览器中独立解码相机图，逐通道与画布比对。
- 只录自己的球局可以直接运行 `python -m rally.replay 14 --mode stress --transfer --out work/mine.html`。它复用现有页面中的查看器和本地网格，无需 Node.js。个人策略若不继承 `rally.player.Player`，回放不会尝试解释它私有的状态字段。

### 双拍的五组同步分屏

[分屏模式](../media/window-rally.html)复用上面九局的记录。`match.js` 按布局、条件和连续目标配对。除风向比较外，还可以在同一阵风下单独比较复播与当前指令、固定节奏与在线估计。较早结束的一局保持最后一帧。侧栏图像、预判和回合记录始终跟随选中的编号。在传感器画面上方，单独的透明层可高亮两路原图中的不同像素。原始画布和触球事件保持不变。

`check-lab.cjs` 另外验证五种比较的两侧终局计数、两块画面、手机布局和关键时刻。所选压力局在 0.450 秒的正面、俯视差异分别为 0、68 个像素。0.510 秒时分别为 77、112 个像素。测试还会核对高亮层的像素数、焦点切换、首次失误与停帧。自选球局用同一段代码匹配，不需要重新构建播放器。

## 重做 88 秒短片

[镜头与证据](../docs/film.md)列出剪辑时刻、重播方式和数据范围。画面使用 Noto Sans CJK SC、DejaVu Sans 和 Liberation Mono。需要带 libx264 和 AAC 支持的 FFmpeg 及 ffprobe。软件 WebGL 逐帧渲染可能较慢。从项目根目录运行。若已经生成 `work/clips.json`、`work/guard-data.json` 和 `work/rally-data.json`，保留这三个文件即可省去前三次仿真。

~~~bash
npm --prefix viewer ci
python viewer/export.py
python viewer/guard_export.py
python viewer/rally_export.py
node viewer/feature.cjs --proof
node viewer/feature.cjs --cover
node viewer/feature.cjs --still
node viewer/feature.cjs
python viewer/assemble.py
python viewer/assemble.py --check work/robot-shift.mp4
~~~

- `feature.cjs` 对照冻结记录，检查起风、首次图像与指令变化、击球和过窗时刻、失败判定、七次间隙及各组分母。`--data` 只提取 `work/feature-events.json`。`--proof` 或 `--at 14.75,38.5,47.7,69` 将抽帧放入 `work/proofs`。`--cover` 生成 `work/cover.jpg`，`--still` 输出合集播放器静帧 `work/rally-still.jpg`。
- 默认以 30 fps 生成 2,640 帧到 `work/features`。`--start 36 --end 44` 只渲染这个时间段，包含起点、不包含终点。可中断后继续。默认跳过已有帧，改了代码后加 `--force` 重画相应区间。分屏只共享相机与时钟，不共享控制指令。
- `assemble.py` 默认从随附的 `media/robot-shift.mp4` 复用成片 AAC 音轨并保留原文件。输出是 `work/robot-shift.mp4`，内含章节和可选英文字幕。`--check` 检查视频流、音频流、时长、章节、字幕逐字回读与完整解码。不同设备上的 WebGL、字体和编码器可能产生像素差异。
- 新音轨可用 `python viewer/assemble.py --audio my-mix.wav`。输入为 88 秒、48 kHz、双声道。`mix.py` 保留这部影片的逐事件音效剪辑过程，依赖创作时单独保存的三条原始 WAV。发布包只包含混合后的音轨。若在本地有三条对应的 `score.wav`、`foley.wav` 和 `sweep.wav`，依次运行 `python viewer/mix.py path/to/stems`、`python viewer/assemble.py --master` 和 `python viewer/assemble.py --audio work/master.wav`。程序会核对原速长镜头中的 25 次击拍与 24 次过窗。原声制作见[来源说明](../NOTICE.md)。

## 从影片打开指定的时刻

合集首页按影片时钟更新回放入口。[镜头表](../docs/film.md)列出几个跳转示例。`window-rally.html` 和 `guard.html` 读取本地地址的片段，如 `#clip=10&t=0.45&diff=1`。`clip` 从 1 开始，先按菜单中的单局排列，再排同步分屏。`t` 是仿真秒数。`diff=1` 在双拍分屏中打开像素差异。越界的时间、无效的编号不参与跳转。`check-lab.cjs` 会逐项核对双拍的 11 个定位和稳球的 2 个定位，包含 0.45 秒处的原始像素差异。

## 穿窗余量和截面

[离线剖面](../media/clearance.html)的[读图说明](../docs/clearance.md)记录了样本来源、筛选方法、数据结构与适用范围。`margins.py` 只用 Python 标准库就可以从两个评测日志和 `crossings.jsonl` 生成页面。`--check` 不写文件。浏览器测试独立读取原始记录，核对 0 至 20 mm 的 41 个门槛，包含分组、成功率、每一格的状态、键盘操作与页面宽度。

~~~bash
python viewer/margins.py --check
python viewer/margins.py
node viewer/check-margins.cjs
~~~

下列两条命令任选其一。第一条按行比对现有的全部截面，第二条向新文件写出结果。完整重跑需要安装仿真依赖，耗时明显长于上面的核对。`--out` 拒绝覆盖已存在的文件。

~~~bash
python -m viewer.crossings --jobs 4
python -m viewer.crossings --jobs 4 --out checked-crossings.jsonl
~~~

## 同风向与八条球路

[片后实验](../docs/follow.md)使用另一份固定的 256 个布局。原版、只改发球、只改回击侧倾、两者都改，每种控制都试 A、B 两个风向。新页面由 Python 生成，不需要运行 Node.js。下方最后两条浏览器测试需要安装本目录的开发依赖。

~~~bash
python -m viewer.follow_report --check
python -m viewer.follow_report
python -m rally.duel --example --check
python -m rally.duel --example --out work/example.html
node viewer/check-follow.cjs
node viewer/check-duel.cjs
~~~

- `follow_report.py` 核对归档后，把每局的回击时刻和余量分别转成整毫秒和整微米，直接嵌进[球路对照](../media/follow.html)。`--check` 与重新生成的结果逐字节比较，不写入该页面。两组、三种余量要求、四种控制器和八条球路均可离线切换。链接中 `#mode=shift&mm=5&pair=1&step=8` 表示变频组，要求至少 5 mm，查看清单第一对、第八次回击。
- 在[同风向分屏](../media/late-roll.html)中，`rally.duel` 重跑两个控制器，逐帧记录两路相机的实际输入和击球计划，找出输出指令的首个分歧时刻，检查截至该帧的输入图像完全相等。显示值为当时计划的侧倾角或抬拍速度。录像中的仿真结束时间可以不同，先结束的一侧会保持最后一帧。该页中 `clip=3` 表示分屏，球路对照上的分屏示例可以直接跳到选中的回击。
- `--example --check` 在临时目录重跑示例两局，核对原试验记录和发布版回放的所有数据，包括相机、位姿和播放程序。`--example` 的布局选择规则见[说明](../docs/follow.md)。自选时给出布局种子，可加 `--mode stress`、`--flip` 以及 `--before player --after roll` 等选项。已经有同名文件时，需指定新的 `--out` 路径。若想核对已有文件，用相同的命令再加 `--check`。

链接还可以指定比较对象。例如[第 28 对的第 63 次](../media/follow.html#mode=shift&vs=serve&pair=28&step=63)使用 `vs=serve`，与原策略比较的只有发球调整。`vs=roll` 和 `vs=follow` 分别选择侧倾版和合并版。

## 重做《第 38 次穿窗》

[竖屏页](../media/point38.html)同时使用 34 秒成片、[同风向分屏](../media/late-roll.html)和[独立复测](../docs/holdout.md)的 1,024 对记录。页面可以断网运行，请保留 `media` 目录内相邻的文件。浏览器如果不解码 MP4，可用播放器直接打开 [point38.mp4](../media/point38.mp4)。影片旁的按钮按播放时刻切换链接，结果图和逐球读数始终可用。

从项目根目录运行，依赖与横版相同。前两条命令分别核对统计页和模拟轨迹。第三条在新位置导出页面和双向回放。副本的影片与跳转默认指向 `../media/` 下已发布的文件。

~~~bash
python -m viewer.postscript --check
python -m viewer.postscript --check --replay
python -m viewer.postscript --replay --out work/point38.html --movie work/limit.html
node viewer/point38.cjs --verify
node viewer/point38.cjs --proof
node viewer/point38.cjs
python viewer/assemble.py --point38
python viewer/assemble.py --point38 --check media/point38.mp4
python viewer/check_tiles.py
node viewer/check-postscript.cjs
~~~

- `point38.cjs` 从第 5 对 A 局重建同风向的两个版本。程序核对初次指令分歧前的 RGB 输入、目标角度和回击时刻，再从两批原始记录生成片尾色块。`--verify` 只核对输入。`--proof` 和 `--at 2.1,9.86,17.63,31.25` 在 `work/point38-proof` 输出半尺寸检查图。全片在 `work/point38` 生成 1,020 张 1080 × 1920 图像，按 0 开始编号。封面取第 50 号画面。可以用 `--start 14.2 --end 19.2 --force` 重做指定区间。
- `assemble.py --point38` 复用发布版中混合好的 AAC 音轨，输出到 `work/point38.mp4`。若有前文的三条原始素材，可用 `python viewer/mix38.py path/to/stems`、`python viewer/assemble.py --point38 --master` 和 `python viewer/assemble.py --point38 --audio work/point38-master.wav` 重做声音。生成的 `work/point38-cues.json` 记录音效的时间点和来源。
- `check_tiles.py` 从已编码成片中解码第 27 秒和第 32 秒。在 512 个比较格和 1,024 个复测格的中心读取颜色后，用逐局原始记录独立核对每一格的位置和分类。
- `postscript.py` 按预先声明的规则选出[双向回放](../media/limit.html)。`--replay` 会重跑两局并逐项核对时刻和余量。加上 `--check` 后，临时重建的相机、位姿、事件和播放器应与发布文件相同。允许压缩算法版本造成的字节差异。省略 `--replay` 时直接读取已发布的双向回放。
- [竖屏页第 42 对第 9 次](../media/point38.html#pair=42&step=9)展示了用链接指定布局和球数的写法。`check-postscript.cjs` 在离线 Chromium 中逐条核对 2,048 局，验证 11 种宽度、矩阵和键盘操作、5 个跳转按钮、12 个影片时刻、选配英文字幕以及示例回放。加 `--screens` 可在 `work` 下保存检查图。需要支持 H.264 的 Chromium。
