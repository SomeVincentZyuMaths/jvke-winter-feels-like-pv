"""A painted winter garden composed from separately animated album-art layers."""

import math
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image
from typography import Typography, smooth
from wind import WindSnow, branch_gust, ambient_wind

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
    "macro_left": [
        ("spray", 2014, 144, -750, .07, .63, 11, .57, .28),
        ("blossoms", 1938, 1169, 665, .86, .94, -10, .78, .55),
        ("branches", -237, -145, 1370, .01, .01, 9, 1.0, 1.18),
        ("blossoms", -141, 1130, 860, .10, .94, -15, .97, 1.28),
    ],
    "macro_right": [
        ("spray", -118, 218, 834, .03, .70, -8, .62, .33),
        ("canopy", -54, 1080, -650, .95, .04, 7, .68, .57),
        ("branches", 2138, -155, -1420, .01, .01, -4, 1.0, 1.19),
        ("blossoms", 2090, 1178, -860, .11, .96, 9, .96, 1.27),
    ],
    "clearing": [
        ("canopy", -128, -72, -737, .92, .06, -12, .72, .34),
        ("spray", 2060, 290, -749, .04, .77, 12, .83, .62),
        ("blossoms", -145, 1100, 851, .08, .94, -13, .98, 1.08),
        ("blossoms", 2118, 1160, -670, .10, .94, 13, .95, 1.11),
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
# Cut points are positive spectral-flux accents in the recording, rounded to
# 30 fps. The rap gets alternating large foreground plates and open paper.
BEAT_SHOTS = [
    (0, "clearing", .94, 1.035, 52, -16, .79, .037, .67),
    (16.990, "macro_left", 1.01, 1.095, 66, 16, .48, .011, .73),
    (41.915, "meadow", .99, 1.025, -67, 16, .97, .060, .82),
    (47.510, "macro_right", 1.08, .99, -56, 21, .50, .022, .74),
    (56.650, "clearing", .96, 1.08, 75, -18, .85, .042, .66),
    (81.550, "bough", 1.07, 1.015, -49, 9, .54, .014, .82),
    (87.555, "macro_left", 1.045, 1.115, 59, -16, .45, .012, .90),
    (96.685, "clearing", 1.005, .94, -53, 14, .90, .052, .75),
    (107.714, "macro_right", 1.115, 1.068, -28, 7, .48, .021, .91),
    (111.307, "macro_left", 1.005, 1.044, 26, -9, .59, .024, .88),
    (115.254, "clearing", .93, .972, -32, 7, .98, .080, .77),
    (119.657, "macro_right", 1.025, .990, -22, 6, .50, .015, .93),
    (122.341, "macro_left", 1.115, 1.072, 22, -6, .47, .026, .89),
    (125.458, "meadow", .945, 1.04, -68, 11, .96, .067, .72),
    (139.648, "macro_right", .99, 1.08, -66, 17, .54, .025, .86),
    (148.859, "clearing", .96, 1.045, -45, 8, .83, .045, .86),
    (152.771, "canopy", 1.045, .98, 43, -17, .51, .040, .69),
    (164.774, "macro_left", 1.035, 1.10, 48, 10, .54, .030, .92),
    (169.336, "clearing", .98, .94, -53, 15, .82, .052, .68),
    (177.795, "orchard", 1.025, .95, 55, -12, .67, .041, .55),
]
BEAT_SHOTS = [(round(row[0] * 30) / 30, *row[1:]) for row in BEAT_SHOTS]
READING_X = {"macro_left": 1150., "macro_right": 770.}


@dataclass
class Camera:
    index: int
    scene: str
    zoom: float
    px: float
    py: float
    ground: float
    light: float
    wind: float


@dataclass
class BranchPose:
    anchor: tuple
    extent: tuple
    root: tuple
    angle: float
    bend: float
    sway: float

    def project(self, uv):
        # The GPU bends the four vertices, then interpolates their positions.
        # Interpolate the corner flex values at the source texel as well.
        dx, dy = ((uv - self.root) * self.extent).T
        u, v = uv.T
        flex = (dx*dx + dy*dy + self.extent[0]**2*u*(1.-u)
                + self.extent[1]**2*v*(1.-v)) / 1600**2
        cs, sn = math.cos(self.angle), math.sin(self.angle)
        return np.column_stack((self.anchor[0] + cs*dx - sn*dy + self.sway*flex,
                                self.anchor[1] + sn*dx + cs*dy + self.bend*flex))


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
    def __init__(self, width, height, audio, cues, variant):
        self.width, self.height, self.audio, self.variant = width, height, audio, variant
        self.shots = BEAT_SHOTS if variant == "b" else SHOTS
        self.cuts = [row[0] for row in self.shots]
        self.ctx = ctx = gl.create_standalone_context(require=330)
        print("OpenGL:", ctx.info["GL_RENDERER"], flush=True)
        sources = sections(HERE / "garden.glsl") | sections(HERE / "type.glsl")
        if variant == "a":
            sources.update(sections(HERE / "wind.glsl"))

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
        edit_anchors = None
        if variant == "b":
            # A vocal pickup can start just before its downbeat. Give the whole
            # line the incoming composition instead of sliding it mid-word.
            edit_anchors = [READING_X.get(self.camera(c.spans[0][0]+.205).scene, 960.)
                            for c in cues]
        self.type = Typography(ctx, program("type.vert", "type.frag"), cues, edit_anchors)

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
        self.powder = None
        if variant == "a":
            self.powder = WindSnow(ctx, program("powder.vert", "powder.frag"), ASSETS,
                                   self.branch_at_time)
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

    def camera(self, t):
        i = bisect_right(self.cuts, t) - 1
        start, scene, z0, z1, dx, dy, ground, light, wind = self.shots[i]
        stop = self.cuts[i + 1] if i + 1 < len(self.cuts) else self.audio.duration
        u = max(0.0, min(1.0, (t - start) / (stop - start)))
        glide = u * 0.6 + smooth(u) * 0.4
        zoom = z0 + (z1 - z0) * glide
        px = dx * (glide - 0.5) + 4.0 * math.sin(t * 0.095)
        py = dy * (glide - 0.5) + 2.7 * math.sin(t * 0.13 + 0.55)
        if self.variant == "b" and 107.6 < start < 125.47:
            zoom *= 1.0 + .016 * (1.0-smooth((t-start)/.24))
        return Camera(i, scene, zoom, px, py, ground, light, wind)

    def branch_pose(self, t, cam, k, row):
        key, x, y, width, rx, ry, angle, _, depth = row
        plate = self.plates[key]
        focal = cam.zoom ** (.57 + .50 * depth)
        anchor = (960 + (x - 960) * focal + cam.px * depth,
                  540 + (y - 540) * focal + cam.py * depth)
        breeze = (math.sin(t*.31+.83*k+.7*cam.index)+.34*math.sin(t*.56+.52*k))*cam.wind
        gust = branch_gust(t, depth) if self.variant == "a" else 0.
        return BranchPose(anchor, (width*focal, abs(width)*focal*plate.height/plate.width),
                          (rx, ry), math.radians(angle + breeze*.43 + gust*1.25),
                          breeze*6.0 + gust*16.0, breeze*10.0 + gust*29.0)

    def branch_at_time(self, t, k):
        cam = self.camera(t)
        row = GARDENS[cam.scene][k]
        return row[0], self.branch_pose(t, cam, k, row)

    def render(self, t):
        cam = self.camera(t)
        pan = (cam.px / 1920., cam.py / 1080.)
        cloud = dusk = 0.0
        if self.variant == "c":
            cloud = .75*smooth((t-22)/63) + .25*smooth((t-86)/35)
            dusk = (.18*smooth((t-58)/40) + .43*smooth((t-101)/42)
                    + .39*smooth((t-140)/32))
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
            zoom=cam.zoom,
            ground=cam.ground,
            lightness=cam.light,
            cloud=cloud, dusk=dusk,
            paperLight=0.14 + 0.12 * math.sin(t * 0.046),
        )
        self.quads[self.paper].render(vertices=3)
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
        for k, row in enumerate(GARDENS[cam.scene]):
            key, weight, depth = row[0], row[-2], row[-1]
            plate = self.plates[key]
            plate.use(2)
            pose = self.branch_pose(t, cam, k, row)
            set_uniforms(
                self.branch,
                plate=2,
                anchor=pose.anchor, extent=pose.extent, root=pose.root,
                angle=pose.angle, bend=pose.bend, sway=pose.sway,
                weight=weight,
                distant=max(0.0, 0.85 - depth),
                blurMip=max(0.0, 0.84 - depth) * 2.3,
                cloud=cloud, dusk=dusk, editMask=float(self.variant=="b"),
                spaceX=READING_X.get(cam.scene, 960.)/1920.,
                spaceY=0.487,
                clearing=0.90 if depth < 0.60 else 0.88,
            )
            self.quads[self.branch].render(gl.TRIANGLE_STRIP, vertices=4)
        clock, travel, density = (ambient_wind(t) if self.powder
                                  else (t, t*cam.wind, 1.0))
        set_uniforms(
            self.snow,
            moment=clock,
            size=(self.width, self.height),
            pan=pan,
            windTravel=travel, density=density, dusk=dusk, pulse=pulse,
        )
        self.quads[self.snow].render(vertices=6, instances=350)
        if self.powder:
            self.powder.draw(t)
        self.type.render(t, self.audio.duration)
        ctx.disable(gl.BLEND)
        self.out.use()
        self.art.use(1)
        self.grain.use(2)
        fade = smooth((t + 0.045) / 1.25) * smooth(
            (self.audio.duration - t - 0.08) / 0.96
        )
        set_uniforms(self.finish, frame=1, grain=2, moment=t, fade=fade, dusk=dusk)
        self.quads[self.finish].render(vertices=3)
        return self.out.read(components=3, alignment=1)
