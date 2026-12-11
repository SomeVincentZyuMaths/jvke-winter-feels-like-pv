# JVKE · this is what winter feels like

<table>
  <tr>
    <td width="78%"><a href="https://www.bilibili.com/video/BV1CrC4z3E53/"><img src="docs/bilibili-preview.png" alt="B 站播放画面：雪枝下的冬日编曲谱、节拍器与混音频谱"></a></td>
    <td align="center"><a href="https://www.bilibili.com/video/BV1CrC4z3E53/"><img src="https://img.shields.io/badge/%E5%93%94%E5%93%A9%E5%93%94%E5%93%A9-%E6%92%AD%E6%94%BE%E8%A7%86%E9%A2%91-B74168?style=flat&amp;logo=bilibili&amp;logoColor=white" alt="在哔哩哔哩播放视频"></a></td>
  </tr>
</table>

[![Python 3.12](https://img.shields.io/badge/Python-3.12-326A91?logo=python&logoColor=white)](src/v6.3/render.py)
[![uv](https://img.shields.io/badge/uv-56366E?logo=uv&logoColor=white)](src/v6.3/render.py)
[![NumPy](https://img.shields.io/badge/NumPy-315B75?logo=numpy&logoColor=white)](src/v6.3/spectrum.py)
[![OpenGL · ModernGL / GLSL](https://img.shields.io/badge/OpenGL-ModernGL%20%2F%20GLSL-365966?logo=opengl&logoColor=white)](src/v6.3/instruments.glsl)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-306942?logo=ffmpeg&logoColor=white)](src/v5.6/render.py)

这支 PV 用 Python 逐帧生成，uv 管理脚本依赖。NumPy 把立体声混音分析成 192 个频带，Pillow 将中英文歌词绘成字形纹理。ModernGL 调用 OpenGL，由 GLSL 着色器绘制谱面、频谱柱和歌词穿镜动画。最后由 FFmpeg 编码画面并合入原曲音轨。

## B 站投稿简介

```text
把 JVKE 的《this is what winter feels like》做成了一张会动的冬日编曲谱。第一句「I’m cold」响起时，可以留意歌词下方的贝斯和鼓点。192 根频谱柱跟着音乐起伏，英中双语歌词在句尾从镜头中央穿过。

原曲 / 演唱：JVKE《this is what winter feels like》
中文译词：她曾踏月而去
钢琴扒谱：采用 PianoBlox Sheets 发布的 Hard 版逐音文件，五段共 1,007 个音符与录音对齐。
扒谱文件：https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json
GitHub 项目仓库：https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv

原曲、录音、译词、封面美术和钢琴改编谱的版权归各自原作者或权利人所有。
```

JVKE《this is what winter feels like》冬日编曲谱。V6.3 为 1920 × 1080、30 fps、03:17.28 的双语歌词 PV，含折叠音轨、逐词高亮、192 频带和视觉节拍器。

[下载 V6.3 成片、渲染素材和三款封面](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/tag/v6.3)

## B 站上传字幕

[简体中文 SRT](subtitles/winter.zh-CN.srt) · [English SRT](subtitles/winter.en.srt)

两份字幕共用逐句人声时间轴，每句从首词起音显示到末词唱完，含尾奏回声。下载对应语言的原始文件即可单独上传。恢复项目素材后，在仓库根目录执行 `uv run --python 3.12 src/v6.4/export_subtitles.py` 可重新生成。[导出脚本](src/v6.4/export_subtitles.py)

## 投稿封面候选

| 雪枝花 | 冬日编曲谱 | 唱片内页 |
| :---: | :---: | :---: |
| [![雪枝花封面预览](docs/covers/01-winter-bloom.jpg)](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/download/covers-v6.3/01-winter-bloom.jpg) | [![冬日编曲谱封面预览](docs/covers/02-arrangement.jpg)](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/download/covers-v6.3/02-arrangement.jpg) | [![唱片内页封面预览](docs/covers/03-record-sleeve.jpg)](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/download/covers-v6.3/03-record-sleeve.jpg) |

点击预览可打开 1920 × 1080 原图。[封面 Release](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/tag/covers-v6.3)

## 公开钢琴谱如何体现在画面中

看「高音区」和「低音区」行名下的小字。显示 **钢琴缩谱** 时，两行里的音条来自 PianoBlox Sheets 的 Hard 版钢琴改编谱。音条起点经过金色播放线时，相应琴键在右下角的小键盘上亮起；音条末端经过时，琴键松开。显示 **录音谐波** 时，这两行改为呈现从录音分析得到的音高变化。人声、贝斯、其余伴奏和鼓组各行也来自录音分析，底部的 192 根频谱柱则跟随立体声混音。

### 从一个谱音到一根音条

分析脚本读取 `hard.json` 中的 `playbackTimeline.events[]`。每个事件的 `keyTimings[]` 可以包含多个琴键，每个键都有自己的起拍偏移和时值。脚本先把谱上的拍数换算成秒，再比较谱面与录音的音高分布，将选中的五段对齐到成片时间。渲染器读取对齐后的起止时间、音高和力度来绘制每个音。[解析与对齐](src/v6/analyze.py) · [音符布局](src/v6/folio.py) · [音条与琴键绘制](src/v6/score.glsl)

| JSON 字段 | 在视频里怎么看 |
| --- | --- |
| `keyTimings[].midi` | 决定琴键及音条的纵向位置。以中央 C（MIDI 60）为界，60 及以上进入高音区，低于 60 进入低音区。同一个和弦可以横跨两行。 |
| `events[].startBeat`、`keyTimings[].delayBeats`、`summary.bpm` | 事件起拍加上该键的延迟，得到这个音的起拍；曲谱速度用于换算时间。因此同一和弦里稍晚按下的键，也会稍晚抵达播放线。 |
| `keyTimings[].durationBeats` | 决定每个音持续多久。长音的横条更长，对应琴键也亮得更久。 |
| `keyTimings[].velocity` | 决定音头大小、线条粗细和不透明度。力度越大，笔画越醒目。视频中的声音来自原曲录音。 |

### 可以暂停核对的一拍

把成片停在 **02:29.15**。此时低音区同时按着 **F♯2、F♯3**（MIDI 42、54），高音区按着 **C♯4**（MIDI 61）。三音都从约 02:28.945 持续到 02:29.199。对照两行音条和右下角的小键盘，可以看到同一个和弦的三个音如何跨行显示并同时亮起。

![02:29.15，高低音区三根音条同时经过金色播放线](docs/preview/piano-roll.webp)

<img src="docs/preview/keyboard.webp" width="580" alt="同一时刻，键盘上的三个对应琴键亮起">

| 采用公开钢琴谱的成片区间 | 音符数 |
| --- | ---: |
| 00:18.72–01:18.86 | 468 |
| 01:25.72–02:23.74 | 387 |
| 02:28.72–02:33.72 | 58 |
| 02:43.74–02:48.52 | 70 |
| 02:53.72–03:08.34 | 24 |
| **合计** | **1,007** |

## 看清快唱、频谱与节拍

**01:48.00 · 同一个词在两处出现。** 上方歌词用暖色突出正在唱的 *on*。在人声谱里顺着金色播放线向右看，后面的 *the* 和 *phone* 已经出现。读快唱时可以先看两行错开的词，再看它们上方的人声音高曲线。

| 双语逐词高亮 | 人声谱上的单词与音高 |
| :---: | :---: |
| ![双语歌词中高亮的 on](docs/preview/bilingual-lyrics.webp) | ![播放线两侧提前出现的英文词](docs/preview/vocal-words.webp) |

**02:29.15 · 频率和节拍可以分开看。** 下图的 192 根柱子从左到右覆盖 20 Hz 到 20 kHz，柱高随各频带的能量变化。节拍器的四枚刻点则随拍点轮流点亮，菱形代表小节第一拍。

![02:29.15 的全频段混音频谱](docs/preview/mix-spectrum.webp)

<img src="docs/preview/metronome.webp" width="440" alt="115 BPM 摆锤、四枚拍点与 4/4 拍号">

这些局部图均从 V6.4 场景以 3840 × 2160 重新绘制，再按声部布局取景。恢复素材后，在仓库根目录运行 `uv run --python 3.12 src/v6.4/render_details.py` 即可重建六张图。[细节图渲染脚本](src/v6.4/render_details.py)

## 恢复与制作

Windows 环境需安装 uv、FFmpeg、FFprobe、GitHub CLI，配置可用的 OpenGL 上下文，以及 Georgia、Noto Serif SC 等项目字体。使用恢复脚本前先登录 GitHub CLI，然后在仓库根目录运行：

```powershell
uv run --no-project --python 3.12 src/v6.3/restore.py
uv run --python 3.12 src/v6.3/render.py
uv run --python 3.12 src/v6.3/covers.py
```

恢复脚本按 SHA-256 校验 Release 附件，再将素材还原到项目相对路径。只需下载成片时，给恢复脚本加上 `--video`。封面脚本从原始画稿和成片取材，输出至 `output/v6.3/covers`。各版渲染代码和 GLSL 着色器在 `src/`；V6.3 会调用早期版本模块。

## 素材与署名

歌曲、录音、词曲、中文译词、原始封面美术及第三方扒谱的版权归各自原作者或权利人所有。备份仅用于项目留存与恢复。

- 原唱 JVKE。随附歌词署名作词 JVKE、ZVC，作曲 ZVC、Jake Lawson，中文译词「她曾踏月而去」。

  <a href="https://www.youtube.com/watch?v=beSO_-Xn3vs"><img src="docs/platforms/youtube.svg" width="22" height="22" align="absmiddle" alt=""> YouTube 原曲</a> ·
  <a href="https://open.spotify.com/track/1TbxAY9cb9MbvTifjcvSkJ"><img src="docs/platforms/spotify.svg" width="18" height="18" align="absmiddle" alt=""> Spotify</a> ·
  <a href="https://music.apple.com/us/song/1724478152"><img src="docs/platforms/applemusic.svg" width="18" height="18" align="absmiddle" alt=""> Apple Music</a> ·
  <a href="https://music.163.com/song?id=2116728806"><img src="docs/platforms/neteasecloudmusic.svg" width="19" height="19" align="absmiddle" alt=""> 网易云音乐</a>

- 钢琴改编谱由 PianoBlox Sheets 发布，个人编谱者未署名。项目使用 Hard 版公开逐音 JSON，与录音对齐的五段采用 1,007 个谱音；其余区段展示录音分析结果。[谱面页面](https://pianoblox.com/sheets/this-is-what-winter-feels-like-jvke) · [逐音数据](https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json)
