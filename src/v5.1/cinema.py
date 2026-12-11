"""A painted winter garden composed from separately animated album-art layers."""

import math
from bisect import bisect_right
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image
from typography import Typography, smooth

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"

# A plane has an image, anchor in 1920x1080 space, width, image pivot, angle,
# opacity and depth. Negative width mirrors a plane around its pivot.
GARDENS = {
    "orchard": [
        ("spray", 1630, 290, -1080, 0.12, 0.89, 14, 0.66, 0.26),
        ("canopy", 2020, -76, 904, 0.90, 0.11, 8, 0.98, 0.68),
        ("branches", -218, 1145, -1315, 0.91, 0.96, -9, 1.0, 0.91),
        ("blossoms", 1862, 1173, -700, 0.88, 0.93, -13, 0.96, 1.16),
    ],
    "bough": [
        ("canopy", -55, -100, -960, 0.93, 0.08, -10, 0.79, 0.34),
        ("spray", -160, 905, 975, 0.02, 0.85, 10, 0.89, 0.59),
        ("branches", 2220, 1330, 1555, 0.94, 0.93, 10, 1.0, 1.02),
    ],
    "meadow": [
        ("spray", 1988, 270, -860, 0.07, 0.77, 12, 0.61, 0.27),
        ("branches", -278, 1232, -1320, 0.89, 0.98, -18, 0.98, 0.86),
        ("canopy", 2030, -96, 810, 0.90, 0.04, 13, 0.98, 1.14),
    ],
    "canopy": [
        ("spray", -168, 292, 980, 0.06, 0.71, -11, 0.77, 0.34),
        ("canopy", 2013, -135, 1280, 0.89, 0.04, 14, 1.0, 0.83),
        ("blossoms", 1961, 1170, 1115, 0.95, 0.98, 11, 0.99, 1.08),
        ("spray", -207, 1118, 930, 0.02, 0.80, -15, 0.94, 0.91),
    ],
    "close": [
        ("canopy", 1940, -103, 895, 0.91, 0.05, 8, 0.74, 0.44),
        ("branches", -281, 1280, -1570, 0.94, 0.95, -7, 0.99, 0.88),
        ("blossoms", 2111, 1110, 930, 0.83, 0.92, 11, 0.98, 1.15),
    ],
}

# Start, arrangement, starting/ending magnification, dolly in design pixels,
# snowfield opacity, skylight and wind. Hard cuts fall on musical phrases.
SHOTS = [
    (0.0, "orchard", 0.95, 1.03, 60, -24, 0.42, 0.015, 0.78),
    (17.18, "bough", 0.98, 1.08, -65, 18, 0.34, 0.0, 0.71),
    (42.14, "meadow", 1.03, 0.97, 49, -20, 0.97, 0.077, 0.88),
    (56.86, "canopy", 0.95, 1.035, -72, 22, 0.25, 0.025, 0.62),
    (81.86, "close", 1.08, 1.015, 48, 13, 0.31, 0.013, 1.00),
    (87.74, "orchard", 1.035, 1.115, 72, -31, 0.64, 0.019, 0.97),
    (107.91, "bough", 1.08, 1.0, -106, 23, 0.22, 0.0, 1.27),
    (125.89, "meadow", 0.96, 1.045, -73, 12, 0.96, 0.076, 0.72),
    (140.08, "close", 0.965, 1.07, 76, -26, 0.60, 0.025, 0.94),
    (152.86, "canopy", 1.05, 0.975, -53, 27, 0.45, 0.049, 0.78),
    (173.52, "orchard", 1.045, 0.945, -67, 26, 0.62, 0.037, 0.61),
]
CUTS = [s[0] for s in SHOTS]


def sections(path):
    result = {}
    name = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("// -- "):
            name = line[6:].strip()
            result[name] = []
        elif name:
            result[name].append(line)
    return {key: "\n".join(lines) for key, lines in result.items()}


def set_uniforms(program, **values):
    for key, value in values.items():
        if key in program:
            program[key].value = value


class Renderer:
    def __init__(self, width, height, audio, cues):
        self.width, self.height, self.audio = width, height, audio
        self.ctx = ctx = gl.create_standalone_context(require=330)
        print("OpenGL:", ctx.info["GL_RENDERER"], flush=True)
        sources = sections(HERE / "garden.glsl") | sections(HERE / "type.glsl")

        def program(vert, frag):
            return ctx.program(
                vertex_shader="#version 330 core\n" + sources[vert],
                fragment_shader="#version 330 core\n" + sources[frag],
            )

        self.paper = program("screen.vert", "paper.frag")
        self.branch = program("branch.vert", "branch.frag")
        self.snow = program("snow.vert", "snow.frag")
        self.finish = program("screen.vert", "finish.frag")
        self.quads = {
            p: ctx.vertex_array(p, [])
            for p in (self.paper, self.branch, self.snow, self.finish)
        }
        self.type = Typography(ctx, program("type.vert", "type.frag"), cues)

        def texture(path, alpha=False, repeat=False):
            with Image.open(path) as image:
                im = image.convert("RGBa" if alpha else "RGB")
                tex = ctx.texture(im.size, 4 if alpha else 3, im.tobytes(), alignment=1)
            tex.build_mipmaps()
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            tex.repeat_x = tex.repeat_y = repeat
            return tex

        self.sky = texture(ASSETS / "sky.jpg", repeat=True)
        self.brush = texture(ASSETS / "brush.png", repeat=True)
        self.spectrum = ctx.texture((audio.BANDS, 1), 1, dtype="f4")
        self.spectrum.filter = (gl.NEAREST, gl.NEAREST)
        names = {row[0] for scene in GARDENS.values() for row in scene}
        self.plates = {key: texture(ASSETS / (key + ".webp"), True) for key in names}
        noise = np.random.default_rng(217).integers(0, 256, (256, 256), dtype="u1")
        self.grain = ctx.texture((256, 256), 1, noise.tobytes())
        self.grain.filter = (gl.NEAREST, gl.NEAREST)
        self.art = ctx.texture((width, height), 4)
        self.art.filter = (gl.LINEAR, gl.LINEAR)
        self.art_fbo = ctx.framebuffer(self.art)
        self.out = ctx.simple_framebuffer((width, height), components=4)
        print(
            f"{len(cues)} bilingual cues | {audio.duration:.3f}s | {width}x{height}",
            flush=True,
        )

    def render(self, t):
        i = bisect_right(CUTS, t) - 1
        start, scene, z0, z1, dx, dy, ground, light, wind = SHOTS[i]
        stop = CUTS[i + 1] if i + 1 < len(CUTS) else self.audio.duration
        u = max(0.0, min(1.0, (t - start) / (stop - start)))
        glide = u * 0.6 + smooth(u) * 0.4
        zoom = z0 + (z1 - z0) * glide
        px = dx * (glide - 0.5) + 4.0 * math.sin(t * 0.095)
        py = dy * (glide - 0.5) + 2.7 * math.sin(t * 0.13 + 0.55)
        pan = (px / 1920.0, py / 1080.0)
        ctx = self.ctx
        ctx.disable(gl.BLEND)
        self.art_fbo.use()
        self.sky.use(0)
        self.brush.use(1)
        bars, pulse = self.audio.sample(t)
        self.spectrum.write(bars.tobytes())
        self.spectrum.use(4)
        set_uniforms(
            self.paper,
            sky=0,
            brush=1,
            spectrum=4,
            pan=pan,
            moment=t,
            zoom=zoom,
            ground=ground,
            lightness=light,
            paperLight=0.14 + 0.12 * math.sin(t * 0.046),
        )
        self.quads[self.paper].render(vertices=3)
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
        for k, (key, x, y, width, rx, ry, angle, weight, depth) in enumerate(
            GARDENS[scene]
        ):
            plate = self.plates[key]
            plate.use(2)
            focal = zoom ** (0.57 + 0.50 * depth)
            anchor = (
                960 + (x - 960) * focal + px * depth,
                540 + (y - 540) * focal + py * depth,
            )
            breeze = math.sin(t * 0.31 + 0.83 * k + 0.7 * i) + 0.34 * math.sin(
                t * 0.56 + 0.52 * k
            )
            set_uniforms(
                self.branch,
                plate=2,
                anchor=anchor,
                extent=(width * focal, abs(width) * focal * plate.height / plate.width),
                root=(rx, ry),
                angle=math.radians(angle + breeze * wind * 0.43),
                bend=breeze * wind * 6.0,
                sway=breeze * wind * 10.0,
                weight=weight,
                distant=max(0.0, 0.85 - depth),
                blurMip=max(0.0, 0.84 - depth) * 2.3,
                spaceX=0.50,
                spaceY=0.487,
                clearing=0.90 if depth < 0.60 else 0.88,
            )
            self.quads[self.branch].render(gl.TRIANGLE_STRIP, vertices=4)
        set_uniforms(
            self.snow,
            moment=t,
            size=(self.width, self.height),
            pan=pan,
            wind=wind,
            pulse=pulse,
        )
        self.quads[self.snow].render(vertices=6, instances=350)
        self.type.render(t, self.audio.duration)
        ctx.disable(gl.BLEND)
        self.out.use()
        self.art.use(1)
        self.grain.use(2)
        fade = smooth((t + 0.045) / 1.25) * smooth(
            (self.audio.duration - t - 0.08) / 0.96
        )
        set_uniforms(self.finish, frame=1, grain=2, moment=t, fade=fade)
        self.quads[self.finish].render(vertices=3)
        return self.out.read(components=3, alignment=1)
