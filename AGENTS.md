# 项目约定

## 成片交付

每次为本项目渲染出完整成片，确认编码成功且最终视频已写入交付目录后，立即打开 Windows 11 文件资源管理器，用成片的绝对路径定位并选中该文件。批量渲染时，每支成片完成后都执行一次。

在 PowerShell 中，将渲染器实际输出的文件路径传给 `$outputPath`，然后运行以下命令。

```powershell
$video = Get-Item -LiteralPath $outputPath -ErrorAction Stop
Start-Process -FilePath explorer.exe -ArgumentList ('/select,"' + $video.FullName + '"') -WindowStyle Normal
```
