# JVKE · this is what winter feels like · V5.1

在项目根目录运行以下命令，可从原曲、双语歌词和封面分层素材重新渲染 1920 × 1080、30 fps 的成片。默认输出为 `output/v5.1/JVKE - this is what winter feels like (V5.1).mp4`。

~~~powershell
uv run --python 3.12 .\src\v5.1\render.py
~~~

运行环境需要 Windows 的 Georgia 和微软雅黑、OpenGL 3.3，以及 PATH 中的 FFmpeg。脚本会选择本机可用的 NVIDIA H.264 编码器或 x264，音频从原始 MP3 转为 320 kb/s 立体声 AAC。

## 看逐词高亮

`word_times.json` 存放按原曲时钟计算的毫秒区间。逐词时标来自酷狗 KRC 175636090，正文和中文译文对应共享的两份 LRC。时间表包含 52 句正文的 278 个词，以及尾奏重复的六句、21 个词。原 LRC 中的 `Thats probably` 沿用本地拼法，在演唱的对应两个词上分别点亮。

整句提前 0.189 至 0.320 秒进场。上句还有词在唱时，下句会提前出现在阅读区上方，上句唱完再换到中央。暖象牙白标记当前唱词，停顿时还原墨色。最后一个词唱完后，留有空间的句子会穿过镜头。首句在 16.551 秒出现，16.871 秒点亮第一个词。48.200 秒与 48.500 秒分别可检查 `coldest` 和 `hearts`。片尾署名从 190.972 秒起出现。

~~~powershell
uv run --python 3.12 .\src\v5.1\render.py --start 46 --end 52 --output 'D:\temp\codex\20261210JVKEwinterV5\verse-v5.1.mp4'
~~~

## 雪地频谱和封面素材

`audio.py` 将左右声道的能量合并，每秒分析 60 次，按对数频率生成 88 根独立的柱。频率从左至右为 38 Hz 至 15.5 kHz。低音用较长的分析窗区分音高，高频用较短的窗响应瞬态，整首使用同一套频带标尺。`garden.glsl` 把冰蓝色柱体、浅色顶端和短倒影画在雪地上，前景花枝与飘雪会经过柱体前方。横向排列参考《愿终聚向远方》V5.4.1 的频谱。

花枝、天空和笔触来自 `cover/this is what winter feels like.jpg` 中的 1500 × 1500 网易云单曲封面。V5.1 沿用 V5 的封面分层和 11 个镜头的运镜。`typography.py` 以同一种 Georgia 正体排所有英文，`type.glsl` 在放大、倾斜和穿镜时保持字形与高亮对齐。重新从原图分层可运行以下命令。

~~~powershell
uv run --python 3.12 .\src\v5.1\prepare_art.py
~~~
