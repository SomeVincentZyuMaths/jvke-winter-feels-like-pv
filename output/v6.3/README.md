# JVKE《this is what winter feels like》｜V6.3 冬日编曲谱

[播放 V6.3 成片](<./JVKE - this is what winter feels like (V6.3).mp4>) · [制作源码](../../src/v6.3/) · [V6 钢琴谱对齐记录](../v6/README.md)

1920 × 1080，30 fps，全长 **03:17.28**。原曲播放至 03:14.78，最后留出 2.50 秒静音。原曲和钢琴谱的出处卡从 03:10.81 渐入，保留到最后一帧。

V6.3 降低了谱纸与频谱区底色的不透明度，深色谱记、柱身和雪帽保留对比度。双语大字穿镜时沿动态谱头逐渐淡出，标题与音轨标签叠在歌词上方。

## 跟着听

- **混音频谱**在编曲谱下方、琴键上方。192 根蓝灰色积雪柱从左至右覆盖 20 Hz 到 20 kHz，柱身最高 178 像素。较早的 V5.6 使用 112 根、38 Hz 到 15.5 kHz、最高 148 像素。00:06 可以看见相隔很远的几簇窄峰，02:29 的人声、贝斯与鼓组则同时带起大片频带。
- **视觉节拍器**紧挨 115 BPM。每拍摆锤抵达一端，四个刻点按 4/4 循环，菱形表示第一拍。以 00:21.64 第一次唱到 *cold* 的鼓击为基准，摆锤和刻点提前约 33 毫秒提示这一拍。节拍器只绘入画面，原曲音轨保持连续。
- **编曲与歌词**沿用 V6.1 的声部折叠和双语逐词高亮。声部在入音前展开，长休止时收起。01:47.70 的快唱使用较短的渐显，句尾从文字重心穿过镜头。[折叠与字幕设计](../v6.1/README.md)

## 频带与拍点

频谱取自项目中的立体声发行录音。左右声道分别做频谱分析，再平均功率。低频使用较长的分析窗来分开相邻低音，高频使用约 23 毫秒的短窗来跟踪镲声和辅音。频带从低到高逐渐变宽，每秒测量 60 次。各频带以整首录音为参照来显示动态，安静处的柱子会落回基线。[立体声频谱与拍点计算](../../src/v6.3/spectrum.py)

摆锤和四枚刻点读取同一条拍点时间轴上提前一帧的提示值，谱面格线读取当帧拍点。以第一次 *cold* 的鼓击对齐第一拍，首段跟随实测落点，后段按 115 BPM 延续，并用副歌连续鼓击的中位偏移校正相位。全曲音轨来自项目随附的 MP3。[谱面布局](../../src/v6.3/instruments.py) · [频谱与节拍器绘制](../../src/v6.3/instruments.glsl)

## 原曲与扒谱出处

原曲演唱 **JVKE**。项目所附歌词标注作词为 JVKE、ZVC，作曲为 ZVC、Jake Lawson，中文译词为**她曾踏月而去**。[英文 LRC](../../lyric/winter.en.lrc) · [中文 LRC](../../lyric/winter.zh.lrc)

| 来源 | 使用的版本 | 直接地址 |
| --- | --- | --- |
| YouTube | JVKE 官方频道原曲歌词视频 | <https://www.youtube.com/watch?v=beSO_-Xn3vs> |
| Spotify | JVKE 原版单曲 | <https://open.spotify.com/track/1TbxAY9cb9MbvTifjcvSkJ> |
| Apple Music | JVKE 原版单曲，美国区 | <https://music.apple.com/us/song/1724478152> |
| 网易云音乐 | JVKE 原版单曲 | <https://music.163.com/song?id=2116728806> |
| 钢琴谱页面 | PianoBlox Sheets 发布的 Hard 版公开钢琴改编谱 | <https://pianoblox.com/sheets/this-is-what-winter-feels-like-jvke> |
| 逐音文件 | 实际使用的 Hard 播放数据，个人编谱者未署名 | <https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json> |

该文件标注来源为 `user-provided`，原始 MIDI 文件名为 `candidate-1-hard.mid`。五段与录音对齐的区间共采用 1,007 个公开谱音符，其余区段的高低音区显示录音谐波。人声、贝斯、其余伴奏和 431 个鼓击来自对发行录音的分轨分析。[分析方法与区段表](../v6/README.md) · [片尾出处卡](../../src/v6.1/credits.py)

## 重渲染

在项目根目录执行以下命令。渲染器会重新分析本地混音，读取已对齐的谱面，校验输出音画时长，然后在 Windows 文件资源管理器选中完整成片。

```powershell
uv run --python 3.12 .\src\v6.3\render.py
```

运行环境需提供 FFmpeg、FFprobe、OpenGL 3.3、Georgia 和 Noto Serif SC。[渲染入口](../../src/v6.3/render.py)
