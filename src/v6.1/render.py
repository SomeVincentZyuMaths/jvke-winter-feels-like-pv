# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2,<3", "Pillow>=11.2,<13"]
# ///
"""Render Winter V6.1, including the source card and the silent end extension."""
import argparse
from hashlib import sha256
import importlib.util
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V6 = HERE.parent / "v6"
sys.path.insert(1, str(V6))
baseline_spec = importlib.util.spec_from_file_location("winter_v6", V6 / "render.py")
baseline = importlib.util.module_from_spec(baseline_spec)
baseline_spec.loader.exec_module(baseline)

import numpy as np
from PIL import Image

from cinema import Renderer
from desk import FoldingDesk
from typography import load_cues

TITLE = "JVKE - this is what winter feels like (V6.1)"
MASTER = ROOT / "output/v6.1" / (TITLE + ".mp4")
WORK = Path("D:/temp/codex") / ROOT.name / "v6.1-production"
TAIL = 2.5


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--size", choices=["1920x1080", "1280x720", "960x540"], default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--encoder", choices=["auto", "nvenc", "x264"], default="auto")
    ap.add_argument("--stills", type=Path)
    ap.add_argument("--at", nargs="+", type=float, default=[6., 17.2, 109., 149., 194.])
    ap.add_argument("--start", type=float, default=0.)
    ap.add_argument("--end", type=float)
    ap.add_argument("--scratch", type=Path, default=WORK)
    args = ap.parse_args()
    width, height = map(int, args.size.split("x"))
    with np.load(V6 / "data/arrangement.npz", allow_pickle=False) as data:
        if str(data["sound_sha"]) != sha256(baseline.SOURCE.read_bytes()).hexdigest():
            ap.error("The arrangement was aligned to a different recording")
        recording = float(data["duration"])
        total = recording + TAIL
        end = args.end if args.end is not None else total
        if not 0 <= args.start < end <= total or not 1 <= args.fps <= 120:
            ap.error("Invalid time range or frame rate")
        if args.stills and not all(0 <= t < total for t in args.at):
            ap.error("Still outside the film")
        garden = Renderer(width, height, baseline.Clock(total), load_cues(ROOT / "lyric", recording), "a")
        garden.type = FoldingDesk(garden, data)
        garden.quads.pop(garden.finish).release()
        garden.finish.release()
        garden.finish = garden.type.program("screen.vert", "film.frag")
        garden.quads[garden.finish] = garden.ctx.vertex_array(garden.finish, [])
    if args.stills:
        args.stills.mkdir(parents=True, exist_ok=True)
        for t in args.at:
            image = Image.frombytes("RGB", (width, height), garden.render(t))
            image.save(args.stills / f"winter-v6.1-{t:07.3f}.png")
        return

    full = args.start == 0. and math.isclose(end, total, abs_tol=.0001)
    standard = full and (width, height, args.fps) == (1920, 1080, 30)
    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    alternate = scratch / f"winter-v6.1-{width}x{height}-{args.fps}fps-{args.start:.3f}-{end:.3f}.mp4"
    output = (args.output or (MASTER if standard else alternate)).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch, prefix="master-") as tmp:
        temp = Path(tmp)
        audio = baseline.SOURCE
        if end > recording:
            # Decode once to lossless PCM. Keep all source samples and append
            # genuine stereo silence, including for excerpts inside the tail.
            audio = temp / "padded.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(baseline.SOURCE),
                            "-map", "0:a:0", "-af", f"apad=pad_dur={TAIL}", "-c:a", "pcm_f32le",
                            "-map_metadata", "-1", str(audio)], check=True)
        stage = temp / output.name
        baseline.encoder.encode(garden, audio, stage, temp, args.start, end, args.fps, args.encoder, TITLE)
        baseline.verify(stage, end - args.start, args.fps)
        if stage.stat().st_dev == output.parent.stat().st_dev:
            os.replace(stage, output)
        else:
            shutil.move(str(stage), str(output))
    if os.name == "nt" and full:
        subprocess.Popen(f'explorer.exe /select,"{output}"')
    print(output, flush=True)


if __name__ == "__main__":
    main()
