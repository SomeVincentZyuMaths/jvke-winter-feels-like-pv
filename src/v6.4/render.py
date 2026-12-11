# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2,<3", "Pillow>=11.2,<13"]
# ///
"""Render the V6.4 winter score with a stereo spectrum and a silent visual metronome."""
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
PREVIOUS = HERE.parent / "v6.1"
sys.path.insert(1, str(PREVIOUS))
spec = importlib.util.spec_from_file_location("winter_v61", PREVIOUS / "render.py")
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)

import numpy as np
from PIL import Image
sys.path.append(str(HERE.parent / "v6.3"))
from instruments import InstrumentDesk

TITLE = "JVKE - this is what winter feels like (V6.4 1080p60)"
MASTER = ROOT / "output/v6.4" / (TITLE + ".mp4")
WORK = Path("D:/temp/codex") / ROOT.name / "v6.4-production"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--size", choices=["1920x1080", "1280x720", "960x540"], default="1920x1080")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--encoder", choices=["auto", "nvenc", "x264"], default="auto")
    ap.add_argument("--stills", type=Path)
    ap.add_argument("--at", nargs="+", type=float, default=[6., 21.64, 109., 149., 194.])
    ap.add_argument("--start", type=float, default=0.)
    ap.add_argument("--end", type=float)
    ap.add_argument("--scratch", type=Path, default=WORK)
    args = ap.parse_args()
    width, height = map(int, args.size.split("x"))
    source = previous.baseline.SOURCE
    with np.load(previous.V6 / "data/arrangement.npz", allow_pickle=False) as data:
        if str(data["sound_sha"]) != sha256(source.read_bytes()).hexdigest():
            ap.error("The arrangement was aligned to a different recording")
        recording = float(data["duration"])
        total = recording + previous.TAIL
        end = total if args.end is None else args.end
        if not 0 <= args.start < end <= total or not 1 <= args.fps <= 120:
            ap.error("Invalid duration or frame rate")
        if args.stills and not all(0 <= t < total for t in args.at):
            ap.error("Still outside the film")
        garden = previous.Renderer(width, height, previous.baseline.Clock(total),
                                   previous.load_cues(ROOT / "lyric", recording), "a")
        garden.type = InstrumentDesk(garden, data, source)
        garden.quads.pop(garden.finish).release()
        garden.finish.release()
        garden.finish = garden.type.program("screen.vert", "film.frag")
        garden.quads[garden.finish] = garden.ctx.vertex_array(garden.finish, [])
    if args.stills:
        args.stills.mkdir(parents=True, exist_ok=True)
        for t in args.at:
            Image.frombytes("RGB", (width, height), garden.render(t)).save(
                args.stills / f"winter-v6.4-{t:07.3f}.png")
        return

    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    full = args.start == 0. and math.isclose(end, total, abs_tol=.0001)
    standard = full and (width, height, args.fps) == (1920, 1080, 60)
    alternate = scratch / f"winter-v6.4-{width}x{height}-{args.fps}fps-{args.start:.3f}-{end:.3f}.mp4"
    output = (args.output or (MASTER if standard else alternate)).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch, prefix="master-") as name:
        temp = Path(name)
        audio = source
        if end > recording:
            audio = temp / "padded.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(source),
                            "-map", "0:a:0", "-af", f"apad=pad_dur={previous.TAIL}",
                            "-c:a", "pcm_f32le", "-map_metadata", "-1", str(audio)], check=True)
        stage = temp / output.name
        previous.baseline.encoder.encode(garden, audio, stage, temp, args.start, end,
                                         args.fps, args.encoder, TITLE)
        previous.baseline.verify(stage, end - args.start, args.fps)
        if stage.stat().st_dev == output.parent.stat().st_dev:
            os.replace(stage, output)
        else:
            shutil.move(str(stage), str(output))
    if full and os.name == "nt":
        subprocess.Popen(f'explorer.exe /select,"{output}"')
    print(output, flush=True)


if __name__ == "__main__":
    main()
