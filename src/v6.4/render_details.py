# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["moderngl==5.12.0", "numpy>=2,<3", "Pillow>=11.2,<13"]
# ///
"""Render documentation details directly from the V6.4 scene at double resolution."""
from hashlib import sha256
import sys

sys.dont_write_bytecode = True
from render import InstrumentDesk, ROOT, previous
import numpy as np
from PIL import Image

OUTPUT = ROOT / "docs/preview"
SCALE = 2


def main():
    source = previous.baseline.SOURCE
    with np.load(previous.V6 / "data/arrangement.npz", allow_pickle=False) as data:
        if str(data["sound_sha"]) != sha256(source.read_bytes()).hexdigest():
            raise ValueError("Recording and aligned score differ")
        duration = float(data["duration"])
        scene = previous.Renderer(1920 * SCALE, 1080 * SCALE,
                                  previous.baseline.Clock(duration + previous.TAIL),
                                  previous.load_cues(ROOT / "lyric", duration), "a")
        scene.type = InstrumentDesk(scene, data, source)
        scene.quads.pop(scene.finish).release()
        scene.finish.release()
        scene.finish = scene.type.program("screen.vert", "film.frag")
        scene.quads[scene.finish] = scene.ctx.vertex_array(scene.finish, [])

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for t in (108., 149.15):
        layout = scene.type.arrangement.at(t)
        frame = Image.frombytes("RGB", (scene.width, scene.height), scene.render(t))

        def detail(name, box):
            pixels = tuple(round(v * SCALE) for v in box)
            frame.crop(pixels).save(OUTPUT / (name + ".webp"), quality=94, method=6)

        if t == 108.:
            detail("vocal-words", (580, layout.tops[0], 910, layout.tops[1]))
            detail("bilingual-lyrics", (360, 5, 1560, layout.tops[0] - 66))
        else:
            detail("piano-roll", (62, layout.tops[1], 990, layout.tops[3]))
            detail("keyboard", (1394, 1019, 1836, 1065))
            detail("mix-spectrum", (59, 799, 1840, 1004))
            detail("metronome", (310, layout.tops[0]-90, 650, layout.tops[0]-2))


if __name__ == "__main__":
    main()
