"""Branch-rooted snow for cut A. All positions are in the 1920×1080 painting."""

import math

import moderngl as gl
import numpy as np
from PIL import Image
from typography import smooth


# (sung onset, release, signed strength). A swell arrives at different
# depths a fraction of a second apart and leaves a short recoil in the wood.
GUSTS = (
    (21.648, 24.527, .42), (29.983, 33.960, -.58),
    (88.371, 91.667, .86), (96.790, 100.467, .69),
    (140.547, 144.143, -.91), (148.934, 152.158, -1.06),
    (165.662, 169.068, -1.78),
)


def branch_gust(t, depth):
    delay = max(0., 1.18 - depth) * .42
    for onset, end, strength in GUSTS:
        age = t - onset - delay
        after = t - end - delay
        if -.23 < age and after < 1.65:
            swell = smooth((age+.23)/.88) * (1.-smooth(after/1.15))
            recoil = .20*math.sin(max(0.,after)*4.1)*(1.-smooth(after/1.65))
            return strength * (swell - recoil)
    return 0.


def integrated_ramp(t, width):
    if t <= 0.:
        return 0.
    if t >= width:
        return t - width*.5
    u = t/width
    return width*(u**3 - .5*u**4)


def ambient_wind(t):
    quiet = smooth((t-176.)/13.)
    clock = t - .76*integrated_ramp(t-176.,13.)
    travel = .63 * clock
    for onset, end, strength in GUSTS:
        travel += 2.5*strength*(integrated_ramp(t-onset,.8)-integrated_ramp(t-end,1.05))
    return clock, travel, .80-.44*quiet


# Each target lies on a plane of the live shot. Select actual snowy pixels
# near that point; a mirrored or zoomed plate still sheds in the right place.
# Onset, plane, target x/y, count, spread, horizontal velocity, particle scale.
RELEASES = (
    (21.648, 0, 425, 215, 120, 35, 148, .91),
    (29.983, 2, 1530, 585, 101, 40, -181, .91),
    (88.371, 0, 1395, 308, 113, 43, 120, .73),
    (88.725, 2, 365, 435, 179, 54, 215, 1.00),
    (96.790, 2, 398, 506, 141, 50, 194, .95),
    (97.150, 3, 1512, 738, 84, 35, 125, .80),
    (140.547, 0, 1480, 226, 143, 52, -173, .88),
    (140.924, 2, 1605, 828, 132, 58, -210, 1.03),
    (148.934, 0, 1518, 188, 158, 54, -213, .87),
    (149.267, 2, 1515, 763, 188, 64, -273, 1.12),
    (165.662, 1, 1560, 232, 283, 81, -338, .99),
    (165.947, 2, 1618, 656, 320, 98, -465, 1.27),
    (166.214, 1, 1730, 232, 244, 80, -520, 1.23),
    (166.596, 2, 1745, 715, 190, 73, -540, 1.31),
    (167.234, 1, 1580, 255, 163, 69, -345, 1.04),
)


class WindSnow:
    def __init__(self, ctx, program, assets, branch_at_time):
        rng = np.random.default_rng(65127)
        snowy_pixels = {}
        particles = []
        for onset, layer, x, y, count, spread, velocity, scale in RELEASES:
            name, pose = branch_at_time(onset, layer)
            if name not in snowy_pixels:
                with Image.open(assets / (name+".webp")) as im:
                    im = im.convert("RGBA")
                    im.thumbnail((560,560), Image.Resampling.LANCZOS)
                    rgba = np.asarray(im, dtype="i2")
                r,g,b,a = np.moveaxis(rgba,2,0)
                yy,xx = np.where((r>154)&(g>174)&(b>174)&(b-r<66)&(a>210))
                uv = np.column_stack(((xx+.5)/im.width,(yy+.5)/im.height))
                snowy_pixels[name] = uv[((uv>.068)&(uv<.928)).all(axis=1)]
            uv = snowy_pixels[name]
            screen = pose.project(uv)
            inside = ((screen[:,0]>45)&(screen[:,0]<1875)&
                      (screen[:,1]>48)&(screen[:,1]<1000))
            if not inside.any():
                raise ValueError(f"No on-screen snow on {name} at {onset}")
            candidates = screen[inside]
            centre = candidates[np.argmin(((candidates-(x,y))**2).sum(axis=1))]
            distance = ((candidates-centre)**2).sum(axis=1)
            patch = distance < spread**2
            weight = np.exp(-distance[patch]/(.53*spread**2))
            flakes = rng.choice(uv[inside][patch], size=count, p=weight/weight.sum(), axis=0)
            for pixel in flakes:
                birth = onset + rng.beta(1.25, 2.4)*1.04
                _, launch_pose = branch_at_time(birth, layer)
                origin = launch_pose.project(pixel[None, :])[0]
                chip = rng.random()
                radius = scale * (rng.uniform(3.2,8.5) if chip>.77 else rng.uniform(1.1,3.7))
                particles.append((*origin, velocity*rng.uniform(.48,1.33),
                                  rng.uniform(-74,5), birth, rng.uniform(1.15,2.66),
                                  radius, rng.uniform(0,math.tau), rng.uniform(37,96),
                                  rng.uniform(5,26), rng.uniform(.53,.93), chip))
        self.program = program
        self.count = len(particles)
        data = ctx.buffer(np.ascontiguousarray(particles, dtype="f4").tobytes())
        self.vao = ctx.vertex_array(program, [(data, "2f 2f 4f 4f /i",
                                    "origin", "launch", "timing", "material")])

    def draw(self, t):
        if not any(onset <= t <= end+2.7 for onset,end,_ in GUSTS):
            return
        self.program["moment"].value = t
        self.vao.render(gl.TRIANGLES, vertices=6, instances=self.count)
