"""Bilingual timing, art-directed line breaks and perspective type animation."""

import math
import os
import re
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import moderngl as gl
from PIL import Image, ImageDraw, ImageFont

INK = (0.102, 0.168, 0.207)
SOFT_INK = (0.145, 0.222, 0.256)
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
FONTS = {"en": "georgia.ttf", "zh": "msyh.ttc"}
STAMP = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
# Authored points of emphasis for this recording, in words from the supplied LRC.
BREAKS = {
    "i hope you leave and": 4,
    "cold like": 3,
    "after the season": 3,
    "baby i'm stuck": 3,
    "they say the coldest": 5,
    "thats probably": 3,
    "with no emotion": 4,
    "it's better": 2,
    "too numb": 2,
    "i stare at": 5,
    "you watched me freeze": 4,
    "you watched me": 3,
    "i hope you leave": 2,
    "and don't come": 2,
    "call me on": 5,
    "when i'm all": 5,
    "and i know": 5,
    "show your friends": 5,
    "i was down": 4,
    "thought you": 2,
    "now i gotta": 3,
    "matter fact": 2,
    "left me": 2,
    "got me outta": 4,
    "so don't hit": 2,
    "don't waste": 2,
    "i'm too far": 2,
}


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def read_lrc(path):
    lines = {}
    offset = 0.0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        meta = re.fullmatch(r"\[offset:([+-]?\d+)\]", line.strip(), re.IGNORECASE)
        if meta:
            offset = int(meta[1]) / 1000
        matches = list(STAMP.finditer(line))
        if matches:
            words = line[matches[-1].end() :].strip()
            for tag in matches:
                lines[round(60 * int(tag[1]) + float(tag[2]), 3)] = words
    return {round(t - offset, 3): s for t, s in lines.items() if s}


@dataclass
class Cue:
    start: float
    end: float
    en: str
    zh: str


def load_cues(folder, length, lead=0.32):
    en = read_lrc(folder / "winter.en.lrc")
    zh = read_lrc(folder / "winter.zh.lrc")
    if not en or set(en) != set(zh):
        raise ValueError(
            "English and Chinese LRC files must contain matching timed lines"
        )
    times = sorted(en)
    starts = []
    for i, t in enumerate(times):
        previous = t - times[i - 1] if i else float("inf")
        following = times[i + 1] - t if i + 1 < len(times) else length - t
        advance = min(lead, 0.18 * min(previous, following))
        starts.append(max(0.0, t - advance))
    return [
        Cue(
            starts[i],
            starts[i + 1] if i + 1 < len(starts) else min(length, t + 8.8),
            en[t].replace("'", "’"),
            zh[t],
        )
        for i, t in enumerate(times)
    ]


@lru_cache(maxsize=160)
def font(face, px):
    return ImageFont.truetype(str(FONT_DIR / FONTS[face]), px)


@dataclass
class Layer:
    tex: object
    w: float
    h: float
    x: float = 960.0
    y: float = 540.0
    ink: tuple = INK


class Typography:
    def __init__(self, ctx, program, cues):
        self.ctx, self.program, self.cues = ctx, program, cues
        self.starts = [c.start for c in cues]
        self.vao = ctx.vertex_array(program, [])
        self.cache = {}
        self.layouts = [self.layout(i, c) for i, c in enumerate(cues)]
        self.opening = self.title_card()
        self.credits = self.end_card()

    def upload(self, image, density):
        tex = self.ctx.texture(image.size, 1, image.tobytes())
        tex.build_mipmaps()
        tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        tex.repeat_x = tex.repeat_y = False
        return tex, image.width / density, image.height / density

    def text(self, value, face, size, tracking=0, limit=1600, ink=INK):
        key = (value, face, size, tracking)
        if key not in self.cache:
            density = 1.65
            f = font(face, round(size * density))
            pad = math.ceil(11 * density)
            if tracking == 0:
                x0, y0, x1, y1 = f.getbbox(value)
                image = Image.new("L", (x1 - x0 + pad * 2, y1 - y0 + pad * 2))
                ImageDraw.Draw(image).text((pad - x0, pad - y0), value, 255, font=f)
            else:
                offset = 0.0
                positions = []
                boxes = []
                for letter in value:
                    positions.append(offset)
                    bounds = f.getbbox(letter)
                    boxes.append(
                        (offset + bounds[0], bounds[1], offset + bounds[2], bounds[3])
                    )
                    offset += f.getlength(letter) + tracking * density
                x0 = math.floor(min(b[0] for b in boxes))
                y0 = min(b[1] for b in boxes)
                x1 = math.ceil(max(b[2] for b in boxes))
                y1 = max(b[3] for b in boxes)
                image = Image.new("L", (x1 - x0 + pad * 2, y1 - y0 + pad * 2))
                pen = ImageDraw.Draw(image)
                for x, letter in zip(positions, value):
                    pen.text((pad - x0 + x, pad - y0), letter, 255, font=f)
            self.cache[key] = self.upload(image, density)
        tex, w, h = self.cache[key]
        scale = min(1.0, limit / w)
        return Layer(tex, w * scale, h * scale, ink=ink)

    def title_card(self):
        artist = self.text("JVKE", "en", 37, 4, ink=SOFT_INK)
        title = self.text("this is what", "en", 115)
        winter = self.text("winter feels like", "en", 126, limit=1310)
        for layer, y in zip((artist, title, winter), (337, 481, 610)):
            layer.y = y
        return [artist, title, winter]

    def end_card(self):
        title = self.text("this is what winter feels like", "en", 77, limit=1290)
        artist = self.text("JVKE", "en", 36, 3)
        lyrics = self.text("Lyrics by JVKE & ZVC", "en", 33)
        music = self.text("Composed by ZVC & Jake Lawson", "en", 33)
        credit = self.text("中文歌词　她曾踏月而去", "zh", 23, 0.7, ink=SOFT_INK)
        for layer, y in zip(
            (artist, title, lyrics, music, credit), (338, 474, 599, 649, 716)
        ):
            layer.y = y
        return [artist, title, lyrics, music, credit]

    def layout(self, i, cue):
        canonical = cue.en.lower().replace("’", "'")
        words = cue.en.split()
        anchor = 960 + (-22 if i % 2 else 22)
        cy = 497
        if canonical.endswith("cold"):
            prefix = self.text(" ".join(words[:-1]), "en", 77, ink=SOFT_INK)
            word = self.text(words[-1], "en", 271, limit=1110)
            group, gap = [prefix, word], -12
        elif len(words) <= 4 and len(cue.en) <= 21:
            group = [self.text(cue.en, "en", 139, limit=1330)]
            gap = 0
        else:
            split = next(
                (n for prefix, n in BREAKS.items() if canonical.startswith(prefix)),
                max(1, (len(words) + 1) // 2),
            )
            # Equal face, size and tracking across both lines; shrink them together
            # so that a longer second line does not change the apparent weight.
            rows = (" ".join(words[:split]), " ".join(words[split:]))
            size = 99 if len(cue.en) > 42 else 110
            group = [self.text(row, "en", size, limit=3000) for row in rows if row]
            scale = min(1.0, 1320 / max(layer.w for layer in group))
            for layer in group:
                layer.w *= scale
                layer.h *= scale
            gap = -6
        height = sum(layer.h for layer in group) + gap * (len(group) - 1)
        cursor = cy - height * 0.5
        for layer in group:
            layer.x, layer.y = anchor, cursor + layer.h * 0.5
            cursor += layer.h + gap
        chinese = self.text(cue.zh, "zh", 38, 1.1, limit=1460, ink=INK)
        chinese.y = max(721.0, min(767.0, cursor + 67.0))
        spread = max(layer.w for layer in group)
        pivot = (anchor + (-1 if i % 2 else 1) * min(152, spread * 0.18), cy + 24)
        return group, chinese, pivot

    def draw(
        self,
        l,
        pivot,
        depth=1.0,
        tilt=0.0,
        roll=0.0,
        alpha=1.0,
        speed=0.0,
        dy=0.0,
        dx=0.0,
    ):
        if alpha <= 0.002 or depth < -0.24:
            return
        p = self.program
        settings = {
            "center": (l.x + dx, l.y + dy),
            "extent": (l.w, l.h),
            "pivot": pivot,
            "depth": depth,
            "tilt": tilt,
            "roll": roll,
            "opacity": alpha,
            "speed": speed,
            "ink": l.ink,
            "texel": (1 / l.tex.width, 1 / l.tex.height),
            "mask": 3,
        }
        for key, val in settings.items():
            p[key].value = val
        l.tex.use(3)
        self.vao.render(gl.TRIANGLE_STRIP, vertices=4)

    def render(self, t, length):
        if 2.1 <= t < 15.65:
            entry = smooth((t - 2.1) / 2.5)
            leave = smooth((t - 13.25) / 2.40)
            depth = (
                1.26
                - 0.26 * entry
                - 0.09 * max(0.0, (t - 4.6) / 11.0)
                - 1.14 * leave**2
            )
            for i, l in enumerate(self.opening):
                self.draw(
                    l,
                    (825, 505),
                    depth,
                    0.10 * (1 - entry) - 0.09 * leave,
                    0.014 * leave,
                    smooth((t - 2.1 - i * 0.12) / 1.6)
                    * (1 - smooth((0.52 - depth) / 0.48)),
                    leave * 0.78,
                )
        i = bisect_right(self.starts, t) - 1
        if i >= 0:
            cue = self.cues[i]
            if t < cue.end:
                group, sub, pivot = self.layouts[i]
                dur = cue.end - cue.start
                age = t - cue.start
                entry_time = min(0.32, dur * 0.155)
                exit_time = min(1.15, dur * 0.245)
                entered = smooth(age / entry_time)
                flight = max(0.0, 1.0 - (dur - age) / exit_time)
                held = smooth(
                    (age - entry_time) / max(0.05, dur - entry_time - exit_time)
                )
                sign = 1 if i % 2 else -1
                for k, l in enumerate(group):
                    lag = 0.026 * k * min(1.0, dur / 2.0)
                    approach = smooth((age - lag) / entry_time)
                    z = (
                        1.035
                        + 0.37 * (1.0 - approach)
                        - 0.116 * held
                        - 1.25 * flight**2.25
                    )
                    opacity = (0.72 + 0.28 * approach) * (
                        1.0 - smooth((0.49 - z) / 0.46)
                    )
                    self.draw(
                        l,
                        pivot,
                        z,
                        sign * (0.11 * (1.0 - approach) - 0.19 * flight**1.6),
                        sign * (0.014 * (1.0 - approach) - 0.054 * flight**2),
                        opacity,
                        flight**1.3,
                        -8 * (1.0 - approach) + 5 * flight,
                        sign * 22 * (1.0 - approach),
                    )
                self.draw(
                    sub,
                    (960, sub.y),
                    alpha=(0.78 + 0.22 * entered)
                    * (1.0 - smooth((flight - 0.74) / 0.26)),
                    dy=5 * (1.0 - entered),
                )
        end_angle = length - 11.8
        if end_angle <= t < length - 2.7:
            a = smooth((t - end_angle) / 1.45) * (
                1.0 - smooth((t - (length - 4.8)) / 2.1)
            )
            for l in self.credits:
                self.draw(
                    l,
                    (960, 504),
                    1.048 - 0.055 * smooth((t - end_angle) / 8.0),
                    alpha=a,
                )
