# JVKE · this is what winter feels like · V5.3

成片沿用 V5.2A《枝头起风》的封面花枝、风雪与歌词推镜。默认输出 `output/v5.3/JVKE - this is what winter feels like (V5.3).mp4`，规格为 1920 × 1080、30 fps、H.264 视频与立体声 AAC。`V5.3-preview.jpg` 取自成片 02:46.800，与 V5.2A 的预览在同一时刻。

## 双语高亮

英文使用 Georgia，中文使用 42 像素、500 字重的 Noto Serif SC。按 1080p 设计坐标，中文中心从 y=736 移至 y=704。当前中英文共用暖金填色与深色细描边。

`word_times.json` 保存原曲 299 个英文词的演唱时标。`typography.py` 默认提前 100 毫秒开启高亮。`zh_phrases.json` 把实际唱到的英文词组对应到原译词，覆盖 52 句正文与 6 句尾奏回声。重复句按各自的演唱时间触发。

每项键中的 `|` 是中文词组边界，值中的数字是从 1 数起的中文词组位置。例如「我｜从一开始｜就为你｜沦陷」里的 “from the jump” 对应第 2 组。译文中省略的 “yeah” 用 `null` 标记。`translation.py` 核对双语原文与映射，把同一意思的连续英文词合成一个高亮窗口，较长的停顿会熄灭高亮。

## 底部频谱

`audio.py` 在 38 Hz 至 15.5 kHz 之间分析 112 个频带，每秒更新 60 次。`garden.glsl` 把频谱画进雪地。柱身占每格的 87%，正常镜头下约宽 9.8 像素、间距 1.5 像素。1080p 下单柱最高 148 像素，频谱两端保留自然收低的轮廓。

## 重渲染

在项目根目录运行。

```powershell
uv run --python 3.12 .\src\v5.3\render.py
```

需要 OpenGL 3.3、PATH 中的 FFmpeg，以及 Windows Fonts 目录中的 `georgia.ttf` 和 `NotoSerifSC-VF.ttf`。默认探测 NVIDIA H.264 编码器，`--encoder x264` 可选用软件编码。`--start`、`--end` 和 `--output` 可单独导出片段。`--stills` 配合 `--at` 可按原曲时间输出静帧。

原音轨和两份 LRC 位于项目的 `music`、`lyric` 目录。`assets` 中的素材分自 `cover` 内的原曲封面。重新分层可运行 `uv run --python 3.12 .\src\v5.3\prepare_art.py`。
