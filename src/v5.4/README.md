# JVKE · this is what winter feels like · V5.4

成片沿用 V5.3 的封面花枝、风雪与双语排版。默认输出 `output/v5.4/JVKE - this is what winter feels like (V5.4).mp4`，规格为 1920 × 1080、30 fps、H.264 视频与立体声 AAC。同目录的 `V5.4-preview.mp4` 截取 02:47.200 至 02:54.800，包含一次长音退场和接下来的连唱。`V5.4-preview.jpg` 取自 02:46.800，可与 V5.3 的静帧对照。

## 双语高亮

英文使用 Georgia，中文使用 42 像素、500 字重的 Noto Serif SC，阅读位置为 y=704。当前中英文共用暖金填色与深色细描边。

`word_times.json` 保存原曲 299 个英文词的演唱时标。每句在首词开唱时一次进场，任何时刻只显示当前句。句内后续英文词的高亮提前 100 毫秒。`zh_phrases.json` 把实际唱到的英文词组对应到原译词，覆盖 52 句正文与 6 句尾奏回声。重复句按各自的演唱时间触发。

每项键中的 `|` 是中文词组边界，值中的数字是从 1 数起的中文词组位置。例如「我｜从一开始｜就为你｜沦陷」里的 “from the jump” 对应第 2 组。译文中省略的 “yeah” 用 `null` 标记。`translation.py` 核对双语原文与映射，把同一意思的连续英文词合成一个高亮窗口，较长的停顿会熄灭高亮。

## 底部频谱

`audio.py` 在 38 Hz 至 15.5 kHz 之间分析 112 个频带，每秒更新 60 次。`garden.glsl` 在雪地画出圆角柱身，正常镜头下柱宽约 11.3 像素，间距约 0.85 像素。柱身最高 148 像素。每个频带有固定的积雪厚度、偏向一侧的雪峰和下垂的雪沿，随柱高一起移动。

## 句尾运镜

`typography.py` 按末词的时长决定起步时刻，在唱完前约 0.3 至 0.58 秒开始加速。英文与中文先靠近，再一起从画面左侧擦过镜头。两行都留有足够的横向距离，让最宽的字面也能完整通过相机。末词在画面右侧时会多留几帧。`type.glsl` 做透视投影与近裁剪，最后一块字面在相机后方结束。

## 重渲染

在项目根目录运行。

```powershell
uv run --python 3.12 .\src\v5.4\render.py
```

需要 OpenGL 3.3、PATH 中的 FFmpeg，以及 Windows Fonts 目录中的 `georgia.ttf` 和 `NotoSerifSC-VF.ttf`。默认探测 NVIDIA H.264 编码器，`--encoder x264` 可选用软件编码。`--start`、`--end` 和 `--output` 可单独导出片段。`--stills` 配合 `--at` 可按原曲时间输出静帧。

原音轨和两份 LRC 位于项目的 `music`、`lyric` 目录。`assets` 中的素材分自 `cover` 内的原曲封面。重新分层可运行 `uv run --python 3.12 .\src\v5.4\prepare_art.py`。
