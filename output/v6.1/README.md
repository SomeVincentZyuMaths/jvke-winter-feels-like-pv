# JVKE《this is what winter feels like》｜V6.1 冬日编曲谱

[播放 V6.1 成片](<./JVKE - this is what winter feels like (V6.1).mp4>) · [制作源码](../../src/v6.1/) · [V6 曲谱对齐说明](../v6/README.md)

1920 × 1080，30 fps，全长 **03:17.28**。原曲播放至 03:14.78，随后留出 2.50 秒静音。最后一句唱完后，纸面上的出处页从 **03:10.81** 渐入，保留到最后一帧。

## 编曲与歌词

金色竖线是当前演奏位置。谱面会在声部即将进入时展开，长休止时收起，让仍在演奏的声部获得更多纵向空间。行名、刻度、音符和鼓点跟随同一行移动，字标保持原来的字号。相邻乐句之间不足 5.2 秒的休止合并显示。

| 时间 | 可以跟着看的变化 |
| --- | --- |
| 00:06 | 前奏只展开高音区、贝斯和伴奏纹理。 |
| 00:16.87 | 首句中英文从透明、较远的位置一起靠近，正在唱的词和对应中文短语逐一高亮。 |
| 01:32.50–01:33.56 | 底鼓、军鼓先进入，随后镲声加入。三行分别在各自的第一击之前展开。 |
| 01:47.70 | 快唱使用较短的渐显。每句只在自己的时间段内出现，句尾沿双语字面的重心穿过镜头。 |
| 02:29.15 | 八行同时展开，可以对着同一拍读人声、和弦、贝斯和三种鼓击。 |

高低音区沿用 V6 已对齐的五段公开钢琴改编谱，共 1,007 个音符、142.56 秒。其他区段显示录音谐波。人声音高、贝斯音高、431 个鼓击和其余伴奏纹理来自对项目内发行录音的分轨估计。[谱面与对齐数据](../../src/v6/data/arrangement.npz) · [分析方法与区段表](../v6/README.md)

## 原曲与扒谱出处

原曲演唱 **JVKE**。项目所附 LRC 标注作词为 JVKE、ZVC，作曲为 ZVC、Jake Lawson，中文译词为**她曾踏月而去**。[英文 LRC](../../lyric/winter.en.lrc) · [中文 LRC](../../lyric/winter.zh.lrc)

| 来源 | 版本与署名 | 直接地址 |
| --- | --- | --- |
| YouTube | JVKE 官方频道发布的原曲歌词视频 | <https://www.youtube.com/watch?v=beSO_-Xn3vs> |
| Spotify | JVKE 原版单曲 | <https://open.spotify.com/track/1TbxAY9cb9MbvTifjcvSkJ> |
| Apple Music | JVKE 原版单曲，美国区 | <https://music.apple.com/us/song/1724478152> |
| 网易云音乐 | JVKE 原版单曲，曲目 ID 2116728806 | <https://music.163.com/song?id=2116728806> |
| 钢琴谱页面 | PianoBlox Sheets 发布，《this is what winter feels like – JVKE》，Hard 版本 | <https://pianoblox.com/sheets/this-is-what-winter-feels-like-jvke> |
| 实际采用的逐音文件 | PianoBlox Hard 播放数据，原始 MIDI 文件名为 `candidate-1-hard.mid`，个人编谱者未署名 | <https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json> |

曲谱文件将来源标为 `user-provided`，页面与文件均未列个人编谱者姓名。片尾列出谱面发布平台、版本、个人署名情况及两个完整地址。

Apple 美国区曲目记录给出的时长为 194.783 秒。制作时，本机直连该歌曲页会跳到中国区首页。[Apple 官方曲目记录](https://itunes.apple.com/lookup?id=1724478152&country=us)

## 重渲染

在项目根目录执行以下命令。渲染器读入现有 V6 对齐数据和 V5.6 的雪景、字体及逐词时间轴，输出本目录的 MP4。它会核对录音摘要与成片音画时长，再在 Windows 文件资源管理器中选中成片。

```powershell
uv run --python 3.12 .\src\v6.1\render.py
```

渲染依赖 FFmpeg、FFprobe、OpenGL 3.3 及 Windows 上的 Georgia 和 Noto Serif SC 字体。[渲染入口](../../src/v6.1/render.py) · [声部活动与折叠](../../src/v6.1/arrangement.py) · [歌词与谱面绘制](../../src/v6.1/desk.py) · [片尾出处卡](../../src/v6.1/credits.py)
