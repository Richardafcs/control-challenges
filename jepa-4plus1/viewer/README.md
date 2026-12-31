# 回放和视频如何生成

评分只运行 CPU 版本的 Python 仿真。这里的可视化使用另一条只读路径，把仿真轨迹变成可旋转的三维回放和无声视频。随包提供的成品无需重新渲染。

## 轨迹来源

- `export.py` 从 500 Hz 的仿真以 50 Hz 记录各刚体世界坐标和四元数。位置按 32,000 倍量化到有符号整数，单轴最大舍入误差为 0.015625 mm。播放器在相邻位置间做线性插值，在旋转间做球面插值，末帧可能比评分时刻早最多 22 ms。数字成绩来自仿真器。
- 五组开发对照有意展示不同动作。使用原方向的 20007 和 20013，以及反转 Y 的 20016、20092、20012。每组以相同开局、同一字母、同一时刻和外力运行两版策略，先结束的一边停在终态。
- 五项任务各展示额外 5 mm 偏移组的第一个开局。另选反向双倍推力组中按计划顺序出现的首个共同失败和首个原版通过、新版失败的开局。合计 12 个场景、19 条轨迹。
- 桌面标尺、物体配色、魔方贴纸和光影是说明用的渲染。物体运动由接触、重力和评分器指定的推力产生。可视化采用精简的 PiPER 外观网格，碰撞模型由原始仿真定义。耳机着色为橙色，便于与白色夹爪区分。
- 视频是剪辑过的仿真记录。角标给出当前仿真时间和播放倍率。结束对照分别停在两版各自的最后一帧。视频没有配乐或音频轨道。

## 构建离线 HTML

在项目根目录执行。先按[复测说明](../docs/reproduce.md)安装 Python 依赖。还需要 Node.js 和 npm，已在 Node.js 24 上测试。启动任何本地服务器均非必需。

```bash
npm ci --prefix viewer
python viewer/export.py
python viewer/bundle.py
node viewer/build.cjs
```

输出位于 `media/replay.html`。用支持 WebGL 2 和 DecompressionStream 的新版浏览器打开。文件含引擎、模型、轨迹、汇总、策略和可下载的独立复测包。点击外部参考链接才会访问相应网站。可在地址末尾附加 `#regression`、`#bothmiss` 或 `#rubiks_turn` 直接选中场景。

```bash
CHROMIUM=/usr/bin/chromium node viewer/check.cjs
python verify.py --logs-only
```

检查脚本将成品 HTML 加载到本地无头 Chromium 的内存页面，验证播放、切换、终态、统计表、下载内容及三种屏幕宽度。软件渲染时会花几分钟。验证脚本另行对比 19 条轨迹的分数和 ZIP 内每个文件。

## 重新生成 MP4

需要 Chromium、FFmpeg（含 libx264）、Pillow 和 Noto Sans CJK、Open Sans、DejaVu Sans Mono 字体。默认字体路径为 Linux 的 `/usr/share/fonts`，可设置 `FONT_DIR` 指向相同布局的字体目录。渲染约需几百 MB 临时空间。

```bash
python -m pip install Pillow==13.0.0
python viewer/story.py
CHROMIUM=/usr/bin/chromium node viewer/render.cjs
python viewer/compose.py
python viewer/teaser.py
```

`story.py` 指定每个镜头、各自的仿真时间和相机位置。渲染仅复用镜头参数相同的本地帧。改动模型、轨迹或光照时请使用新的工作目录，避免复用旧帧。视频为 1440 × 810、25 帧每秒的 H.264 文件。最后一条命令将前 12.2 秒另存为 README 动图。

## 可选的外观网格重建

`meshes.json` 已打包，无需联网下载网格。若需从原始模型重建，请安装 `fast-simplification==0.2.0`，然后运行 `python viewer/export.py --rebuild-meshes --only-meshes`。程序按固定提交下载 Menagerie 的 PiPER 模型并用 `asset-sha256.json` 校验。上游链接和许可见 [NOTICE.md](../NOTICE.md)。
