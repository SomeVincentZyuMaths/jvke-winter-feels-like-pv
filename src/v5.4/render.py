# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2.0,<3", "Pillow>=11.2,<13"]
# ///
"""Render JVKE's winter lyric film from the adjacent music and lyric directories."""

import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

from audio import Audio
from cinema import Renderer
from PIL import Image
from typography import load_cues

ROOT = Path(__file__).resolve().parents[2]
SONG = "JVKE - this is what winter feels like"


def encoder_options(choice):
    if choice == "auto":
        probe = subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=size=640x360:rate=1",
                "-frames:v",
                "1",
                "-c:v",
                "h264_nvenc",
                "-f",
                "null",
                "-",
            ],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        choice = "nvenc" if probe.returncode == 0 else "x264"
    if choice == "nvenc":
        return [
            "-c:v",
            "h264_nvenc",
            "-preset",
            "p6",
            "-tune",
            "hq",
            "-rc",
            "vbr",
            "-cq",
            "17",
            "-b:v",
            "0",
            "-maxrate",
            "46M",
            "-bufsize",
            "64M",
            "-spatial-aq",
            "1",
            "-aq-strength",
            "8",
        ]
    return ["-c:v", "libx264", "-preset", "fast", "-crf", "16"]


def encode(renderer, audio_path, output, scratch, start, end, fps, choice, title):
    output.parent.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)
    duration = end - start
    count = math.ceil(duration * fps - 1e-7)
    options = encoder_options(choice)
    with tempfile.TemporaryDirectory(prefix="encode-", dir=scratch) as work:
        encoded = Path(work) / "winter.mp4"
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{renderer.width}x{renderer.height}",
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
            "-ss",
            f"{start:.6f}",
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-t",
            f"{duration:.6f}",
            "-vf",
            "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
            *options,
            "-profile:v",
            "high",
            "-g",
            str(fps * 2),
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_range",
            "tv",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-metadata",
            f"title={title}",
            "-metadata",
            "artist=JVKE",
            "-movflags",
            "+faststart",
            str(encoded),
        ]
        print(f"Encoding {count} frames with {options[1]} -> {output}", flush=True)
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        before = last = time.monotonic()
        try:
            for i in range(count):
                process.stdin.write(renderer.render(start + i / fps))
                now = time.monotonic()
                if now - last > 12 or i + 1 == count:
                    speed = (i + 1) / (now - before)
                    print(
                        f"{i + 1}/{count}  {100 * (i + 1) / count:5.1f}%  {speed:.1f} fps  ETA {(count - i - 1) / speed:.0f}s",
                        flush=True,
                    )
                    last = now
            process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError("FFmpeg failed during encoding")
        except BaseException:
            if process.poll() is None:
                process.kill()
            process.wait()
            raise
        if os.stat(encoded).st_dev == os.stat(output.parent).st_dev:
            os.replace(encoded, output)
        else:
            shutil.move(str(encoded), str(output))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", choices=("a", "b", "c"), default="a",
                    help="a: wind in the branches, b: beat edit, c: winter dusk")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--size", default="1920x1080", help="16:9 output dimensions")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument(
        "--lead",
        type=float,
        default=0.0,
        help="optional line lead inside silent gaps; defaults to the vocal onset",
    )
    ap.add_argument("--start", type=float, default=0.0, help="excerpt start in seconds")
    ap.add_argument("--end", type=float, help="excerpt end in seconds")
    ap.add_argument("--encoder", choices=["auto", "nvenc", "x264"], default="auto")
    ap.add_argument(
        "--stills",
        type=Path,
        help="write PNG frames to this directory instead of encoding",
    )
    ap.add_argument(
        "--at", nargs="+", type=float, default=[8.0, 23.0, 48.5, 89.0, 110.3, 186.0]
    )
    default_scratch = (
        Path("D:/temp/codex")
        if Path("D:/temp/codex").is_dir()
        else Path(tempfile.gettempdir())
    )
    ap.add_argument("--scratch", type=Path, default=default_scratch / ROOT.name)
    args = ap.parse_args()
    version = "V5.4" if args.variant == "a" else f"V5.4{args.variant}"
    title = f"{SONG} ({version})"
    output = args.output or ROOT / "output" / "v5.4" / (title + ".mp4")
    if not shutil.which("ffmpeg"):
        ap.error("ffmpeg must be on PATH")
    try:
        width, height = map(int, args.size.lower().split("x"))
    except ValueError:
        ap.error("--size must be WIDTHxHEIGHT")
    if (
        min(width, height, args.fps) <= 0
        or width % 2
        or height % 2
        or width * 9 != height * 16
    ):
        ap.error("use an even 16:9 frame size and a positive frame rate")
    source = ROOT / "music" / "winter.mp3"
    audio = Audio(source)
    end = audio.duration if args.end is None else min(audio.duration, args.end)
    if not 0 <= args.start < end:
        ap.error("requested excerpt falls outside the audio")
    if not math.isfinite(args.lead) or args.lead < 0:
        ap.error("--lead must be a finite, nonnegative value")
    engine = Renderer(
        width, height, audio, load_cues(ROOT / "lyric", audio.duration, args.lead), args.variant
    )
    if args.stills is not None:
        if any(t < 0 or t >= audio.duration for t in args.at):
            ap.error("a still time falls outside the audio")
        args.stills.mkdir(parents=True, exist_ok=True)
        for t in args.at:
            image = Image.frombytes("RGB", (width, height), engine.render(t))
            path = args.stills / f"{version.lower()}-{t:08.3f}.png"
            image.save(path)
            print(path, flush=True)
    else:
        encode(
            engine,
            source,
            output.resolve(),
            args.scratch.resolve(),
            args.start,
            end,
            args.fps,
            args.encoder,
            title,
        )


if __name__ == "__main__":
    main()
