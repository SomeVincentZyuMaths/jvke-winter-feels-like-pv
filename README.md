# JVKE · this is what winter feels like

JVKE《this is what winter feels like》冬日编曲谱。V6.3 为 1920 × 1080、30 fps、03:17.28 的双语歌词 PV，含折叠音轨、逐词高亮、192 频带和视觉节拍器。

[下载 V6.3 成片、渲染素材和三款封面](https://github.com/SomeVincentZyuMaths/jvke-winter-feels-like-pv/releases/tag/v6.3)

## 恢复与制作

Windows 环境需安装 uv、FFmpeg、FFprobe、GitHub CLI，配置可用的 OpenGL 上下文，以及 Georgia、Noto Serif SC 等项目字体。先使用有仓库权限的账户登录 gh。在仓库根目录运行：

```powershell
uv run --no-project --python 3.12 src/v6.3/restore.py
uv run --python 3.12 src/v6.3/render.py
uv run --python 3.12 src/v6.3/covers.py
```

恢复脚本按 SHA-256 校验 Release 附件，再将素材还原到项目相对路径。只需下载成片时，给恢复脚本加上 `--video`。封面脚本从原始画稿和成片取材，输出至 `output/v6.3/covers`。各版渲染代码和 GLSL 着色器在 `src/`；V6.3 会调用早期版本模块。

## 素材与署名

歌曲、录音、词曲、中文译词、原始封面美术及第三方扒谱的版权归各自原作者或权利人所有。备份仅用于项目留存与恢复。

- 原唱 JVKE。随附歌词署名作词 JVKE、ZVC，作曲 ZVC、Jake Lawson，中文译词「她曾踏月而去」。[YouTube 原曲](https://www.youtube.com/watch?v=beSO_-Xn3vs) · [Spotify](https://open.spotify.com/track/1TbxAY9cb9MbvTifjcvSkJ) · [Apple Music](https://music.apple.com/us/song/1724478152) · [网易云音乐](https://music.163.com/song?id=2116728806)
- 钢琴改编谱由 PianoBlox Sheets 发布，个人编谱者未署名。项目使用 Hard 版公开逐音 JSON，与录音对齐的五段采用 1,007 个谱音；其余区段展示录音分析结果。[谱面页面](https://pianoblox.com/sheets/this-is-what-winter-feels-like-jvke) · [逐音数据](https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json)
