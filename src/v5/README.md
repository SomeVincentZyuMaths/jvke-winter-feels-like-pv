# JVKE · this is what winter feels like · V5

在 V5 项目根目录运行以下命令，可重新渲染 1920 × 1080、30 fps 的双语歌词 PV。成片位于 `output/v5/`。音乐、两份 LRC、原封面和分层素材均在本项目内。

~~~powershell
uv run --python 3.12 .\src\v5\render.py
~~~

需要 Windows 自带的 Georgia 和微软雅黑、OpenGL 3.3、PATH 中的 FFmpeg。程序默认探测 NVIDIA H.264 编码器，也可传入 `--encoder x264` 使用软件编码。

## 歌词时间

默认参数 `--lead 0.32` 让英中字幕一同提前 0.32 秒。相邻歌词密集时，提前量限为两侧较短句距的 18%。这首歌实际提前 0.189 至 0.320 秒。首句从原 LRC 的 17.18 秒移到 16.86 秒。命令行参数控制画面时间，音乐起点和输入 LRC 保留原值。

~~~powershell
uv run --python 3.12 .\src\v5\render.py --lead 0.32 --start 46 --end 52 --output 'D:\temp\codex\20261210JVKEwinterV5\verse.mp4'
~~~

## 画面与素材

- `typography.py` 负责断行、字体和阅读区。标题、所有英文歌词和英文署名使用同一个 `georgia.ttf` 正体，中文使用微软雅黑。`type.glsl` 管理推镜透视、字边和进出场。
- `cinema.py` 中的 `GARDENS` 定义花枝位置，`SHOTS` 定义 11 个镜头的运镜与雪地比例。`garden.glsl` 合成画布、景深、飘雪、浅色雪地与枝头摆动。
- `cover/this is what winter feels like.jpg` 是网易云音乐单曲封面原图，分辨率 1500 × 1500。曲目 ID 为 2116728806，专辑 ID 为 183071656。通过 lazer-plugin-netease 使用的公开搜索路径匹配曲名、歌手和音频长度，再从专辑返回的 picUrl 取得原图。[网易云专辑](https://music.163.com/album?id=183071656) · [原始图片](https://p2.music.126.net/HS1ex7mUH4RIu7dpUZiOlQ==/109951173628390994.jpg)
- `src/v5/assets` 存放从封面提取的透明花枝、蓝色天空和笔触。直接渲染时会读取这些文件。需要重新分层时，在项目根目录运行以下命令。

~~~powershell
uv run --python 3.12 .\src\v5\prepare_art.py
~~~
