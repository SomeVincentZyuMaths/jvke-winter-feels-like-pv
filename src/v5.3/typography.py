"""Bilingual timing, art-directed line breaks and perspective type animation."""

import json
import math
import os
import re
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import moderngl as gl
from PIL import Image, ImageDraw, ImageFont
from translation import align_line, read_phrases

INK = (0.102, 0.168, 0.207)
SOFT_INK = (0.145, 0.222, 0.256)
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
FONTS = {"en": "georgia.ttf", "zh": "NotoSerifSC-VF.ttf"}
WORD_LEAD_MS = 100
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
    preview: float
    start: float
    end: float
    en: str
    zh: str
    spans: tuple
    highlights: tuple = ()
    zh_cuts: tuple = ()
    zh_highlights: tuple = ()

    def singing(self, t):
        for i, (begin, end) in enumerate(self.highlights):
            if begin <= t < end:
                return i, (t - begin) / (end - begin)
        return -1, 0.0

    def singing_zh(self, t):
        for begin, end, group in self.zh_highlights:
            if begin <= t < end:
                return group, (t - begin) / (end - begin)
        return -1, 0.0


def load_cues(folder, length, lead=0.32):
    en = read_lrc(folder / "winter.en.lrc")
    zh = read_lrc(folder / "winter.zh.lrc")
    if not en or set(en) != set(zh):
        raise ValueError(
            "English and Chinese LRC files must contain matching timed lines"
        )
    table = json.loads(Path(__file__).with_name("word_times.json").read_text(encoding="utf-8"))
    originals = [row["lrc_ms"] / 1000 for row in table if not row.get("echo")]
    if originals != sorted(en):
        raise ValueError("Word timing table and LRC line order disagree")
    phrase_map = read_phrases()
    cues = []
    last_end = 0.0
    for row in table:
        key = row["lrc_ms"] / 1000
        line = en[key].replace("'", "’")
        spans = tuple((a / 1000, b / 1000) for a, b in row["spans_ms"])
        if line != row["text"].replace("'", "’") or len(line.split()) != len(spans):
            raise ValueError(f"Word timing text differs at LRC {key}")
        for a, b in spans:
            if not last_end <= a < b <= length:
                raise ValueError(f"Overlapping or invalid word timing at {a}")
            last_end = b
        translation = zh[key]
        if row.get("echo") and line.lower() == "cuz i’m":
            translation = "因为我……"
        cues.append(Cue(0, 0, 0, line, translation, spans))
    # Work backwards across line breaks. Only an incoming highlight may cut
    # off its predecessor; a sustained word before a rest keeps its sung end.
    next_light = length
    for cue in reversed(cues):
        windows = []
        for begin, end in reversed(cue.spans):
            onset = max(0, round(begin * 1000) - WORD_LEAD_MS) / 1000
            windows.append((onset, min(end, next_light)))
            next_light = onset
        cue.highlights = tuple(reversed(windows))
        cue.zh_cuts, cue.zh_highlights = align_line(phrase_map, cue.en, cue.zh, cue.highlights)
    for i, cue in enumerate(cues):
        first = cue.spans[0][0]
        previous = cues[i - 1] if i else None
        next_onset = cues[i + 1].spans[0][0] if i + 1 < len(cues) else length
        spacing = min(next_onset - first, first - previous.spans[0][0] if previous else length)
        cue.preview = max(0.0, min(cue.highlights[0][0], first - min(lead, 0.18 * spacing)))
        cue.start = max(cue.preview, previous.highlights[-1][1] if previous else 0.0)
    for i, cue in enumerate(cues):
        if i + 1 < len(cues):
            cue.end = min(cues[i + 1].start, cue.spans[-1][1] + 1.55)
        else:
            cue.end = min(length, cue.spans[-1][1] + 0.38)
    return cues


@lru_cache(maxsize=160)
def font(face, px):
    result = ImageFont.truetype(str(FONT_DIR / FONTS[face]), px)
    if face == "zh":
        result.set_variation_by_axes([500])
    return result


@dataclass
class Layer:
    tex: object
    w: float
    h: float
    x: float = 960.0
    y: float = 540.0
    ink: tuple = INK
    word_edges: tuple = ()
    first_word: int = 0


class Typography:
    def __init__(self, ctx, program, cues, edit_anchors=None):
        self.ctx, self.program, self.cues = ctx, program, cues
        self.edit_anchors = edit_anchors
        self.starts = [c.start for c in cues]
        self.previews = [c.preview for c in cues]
        self.vao = ctx.vertex_array(program, [])
        self.cache = {}
        self.layouts = [self.layout(i, c) for i, c in enumerate(cues)]
        self.opening = self.title_card()
        self.credits = self.end_card()

    def upload(self, image, density):
        tex = self.ctx.texture(image.size, len(image.getbands()), image.tobytes(), alignment=1)
        tex.build_mipmaps()
        tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        tex.repeat_x = tex.repeat_y = False
        return tex, image.width / density, image.height / density

    def text(self, value, face, size, tracking=0, limit=1600, ink=INK, sung=False, split_chars=()):
        key = (value, face, size, tracking, sung, split_chars)
        if key not in self.cache:
            density = 1.65
            f = font(face, round(size * density))
            pad = math.ceil(11 * density)
            edges = ()
            if tracking == 0:
                x0, y0, x1, y1 = f.getbbox(value)
                image = Image.new("L", (x1 - x0 + pad * 2, y1 - y0 + pad * 2))
                origin = (pad - x0, pad - y0)
                ImageDraw.Draw(image).text(origin, value, 255, font=f)
                if sung:
                    # Divide the intact, kerned line at the middle of each space.
                    cuts = [(origin[0] + (f.getlength(value[:m.start()]) +
                             f.getlength(value[:m.end()])) / 2) / image.width
                            for m in re.finditer(r"\s+", value)]
                    edges = (0.0, *cuts, 1.0)
                    outline = Image.new("L", image.size)
                    stroke = round(min(3.7, max(1.85, size * 0.022)) * density)
                    ImageDraw.Draw(outline).text(origin, value, 255, font=f,
                                                 stroke_width=stroke, stroke_fill=255)
                    image = Image.merge("LA", (image, outline))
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
                if sung:
                    outline = Image.new("L", image.size)
                    outline_pen = ImageDraw.Draw(outline)
                    stroke = round(1.45 * density)
                for x, letter in zip(positions, value):
                    origin = (pad - x0 + x, pad - y0)
                    pen.text(origin, letter, 255, font=f)
                    if sung:
                        outline_pen.text(origin, letter, 255, font=f,
                                         stroke_width=stroke, stroke_fill=255)
                if sung:
                    cuts = [(pad - x0 + (boxes[i-1][2] + boxes[i][0]) / 2) / image.width
                            for i in split_chars]
                    edges = (0.0, *cuts, 1.0)
                    image = Image.merge("LA", (image, outline))
            self.cache[key] = (*self.upload(image, density), edges)
        tex, w, h, edges = self.cache[key]
        scale = min(1.0, limit / w)
        return Layer(tex, w * scale, h * scale, ink=ink, word_edges=edges)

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
        credit = self.text("中文歌词　她曾踏月而去", "zh", 25, 0.8, ink=SOFT_INK)
        for layer, y in zip(
            (artist, title, lyrics, music, credit), (338, 474, 599, 649, 716)
        ):
            layer.y = y
        return [artist, title, lyrics, music, credit]

    def layout(self, i, cue):
        canonical = cue.en.lower().replace("’", "'")
        words = cue.en.split()
        anchor = self.edit_anchors[i] if self.edit_anchors else 960 + (-22 if i % 2 else 22)
        cy = 497
        if canonical.endswith("cold"):
            prefix = self.text(" ".join(words[:-1]), "en", 77, ink=SOFT_INK, sung=True)
            word = self.text(words[-1], "en", 271, limit=1110, sung=True)
            group, gap = [prefix, word], -12
        elif len(words) <= 4 and len(cue.en) <= 21:
            group = [self.text(cue.en, "en", 139, limit=1330, sung=True)]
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
            group = [self.text(row, "en", size, limit=3000, sung=True) for row in rows if row]
            scale = min(1.0, 1320 / max(layer.w for layer in group))
            for layer in group:
                layer.w *= scale
                layer.h *= scale
            gap = -6
        height = sum(layer.h for layer in group) + gap * (len(group) - 1)
        cursor = cy - height * 0.5
        word_index = 0
        for layer in group:
            layer.first_word = word_index
            word_index += len(layer.word_edges) - 1
            layer.x, layer.y = anchor, cursor + layer.h * 0.5
            cursor += layer.h + gap
        if word_index != len(cue.spans):
            raise ValueError(f"Word layout is incomplete: {cue.en}")
        chinese = self.text(cue.zh, "zh", 42, 1.4, limit=1460, ink=INK,
                            sung=True, split_chars=cue.zh_cuts)
        chinese.y = 704.0
        spread = max(layer.w for layer in group)
        pivot = (anchor + (-1 if i % 2 else 1) * min(152, spread * 0.18), cy + 24)
        preview = None
        if cue.preview < cue.start:
            preview = self.text(cue.en, "en", 39, limit=1260, ink=SOFT_INK)
            preview.y = 245
        return group, chinese, pivot, preview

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
        singing=(-1, 0.0),
    ):
        if alpha <= 0.002 or depth < -0.24:
            return
        p = self.program
        index = singing[0] - l.first_word
        active = 0 <= index < len(l.word_edges) - 1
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
            "wordRange": l.word_edges[index:index + 2] if active else (0.0, 0.0),
            "wordPhase": singing[1] if active else -1.0,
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
                group, sub, pivot, _ = self.layouts[i]
                dur = cue.end - cue.start
                age = t - cue.start
                entry_age = t - cue.preview
                entry_time = min(0.30, dur * 0.155)
                tail = max(0.0, cue.end - cue.highlights[-1][1])
                exit_time = min(0.80, tail)
                entered = smooth(entry_age / entry_time)
                flight = max(0.0, 1.0 - (dur - age) / exit_time) if exit_time else 0.0
                pass_camera = smooth((tail - 0.16) / 0.27)
                singing = cue.singing(t)
                fast_edit = self.edit_anchors is not None and 107.6 <= cue.spans[0][0] < 125.48
                held = smooth(
                    (age - entry_time) / max(0.05, dur - entry_time - exit_time)
                )
                sign = 1 if i % 2 else -1
                for k, l in enumerate(group):
                    lag = 0.026 * k * min(1.0, dur / 2.0)
                    approach = smooth((entry_age - lag) / entry_time)
                    z = (
                        1.035
                        + (0.12 if fast_edit else 0.37) * (1.0 - approach)
                        - (0.042 if fast_edit else 0.116) * held
                        - 1.25 * flight**2.25 * pass_camera
                    )
                    opacity = (0.72 + 0.28 * approach) * (
                        1.0 - smooth((0.49 - z) / 0.46)
                    ) * (1.0 - (1.0 - pass_camera) * smooth(flight))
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
                        singing,
                    )
                self.draw(
                    sub,
                    (960, sub.y),
                    alpha=(0.78 + 0.22 * entered)
                    * (1.0 - smooth((flight - 0.74) / 0.26)),
                    dy=0.0 if self.edit_anchors else 5 * (1.0 - entered),
                    singing=cue.singing_zh(t),
                )
        # When two phrases touch, place the incoming line above the reading
        # area until the previous singer's final word has finished.
        upcoming = bisect_right(self.previews, t) - 1
        if upcoming >= 0:
            cue = self.cues[upcoming]
            peek = self.layouts[upcoming][3]
            if peek and cue.preview <= t < cue.start:
                approach = smooth((t - cue.preview) / 0.11)
                self.draw(peek, (960, peek.y), alpha=0.69 * approach,
                          dy=5.0 * (1.0 - approach))
        end_angle = self.cues[-1].end
        if end_angle <= t < length:
            a = smooth((t - end_angle) / 0.40)
            for l in self.credits:
                self.draw(
                    l,
                    (960, 504),
                    1.048 - 0.055 * smooth((t - end_angle) / 8.0),
                    alpha=a,
                )
