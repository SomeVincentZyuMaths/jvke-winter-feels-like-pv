"""The film's source card. Keep these addresses in sync with the release README."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from folio import BRASS, INK, MUTED, SECOND, face, lettering


PLATFORMS = (
    ("YouTube", "https://www.youtube.com/watch?v=beSO_-Xn3vs"),
    ("Spotify", "https://open.spotify.com/track/1TbxAY9cb9MbvTifjcvSkJ"),
    ("Apple Music", "https://music.apple.com/us/song/1724478152"),
    ("网易云音乐", "https://music.163.com/song?id=2116728806"),
)
SHEET = "https://pianoblox.com/sheets/this-is-what-winter-feels-like-jvke"
FILE = "https://pianoblox.com/generated/songs/this-is-what-winter-feels-like-jvke/hard.json"


def source_card():
    width, height = 1920, 1080
    # The deckled paper carries the same scanned grain as the orchard.
    brush = Path(__file__).resolve().parents[1] / "v5.6/assets/brush.png"
    with Image.open(brush) as original:
        grain = np.asarray(original.convert("L").resize((560, 560)), dtype="f4") / 255. - .5
    y, x = np.ogrid[:height, :width]
    tooth = grain[y % 560, x % 560]
    edge = np.minimum(np.minimum(x - 52., width - 53. - x),
                      np.minimum(y - 37., height - 38. - y))
    chip = tooth * 8. + 1.8 * np.sin(.026 * x + .019 * y)
    opacity = np.clip((edge + chip + 2.) / 5., 0., 1.) * .982
    warmth = .6 - .35 * x / width + .18 * y / height
    rgba = np.empty((height, width, 4), "u1")
    for k, (cold, warm) in enumerate(zip((221, 234, 233), (245, 239, 221))):
        rgba[:, :, k] = (cold + (warm - cold) * warmth + tooth * 10.).clip(0, 255)
    rgba[:, :, 3] = np.rint(opacity * 255)
    paper = Image.fromarray(rgba)
    d = ImageDraw.Draw(paper)
    l, r = 143, 1775

    def rule(ypos):
        d.line((l, ypos, r, ypos), fill=(108, 134, 132, 255), width=2)
        d.line((l, ypos, l + 77, ypos), fill=BRASS, width=3)

    def address(xpos, ypos, url, space, maximum=30):
        size = maximum
        while face(size, False).getlength(url) > space:
            size -= 1
        lettering(d, (xpos, ypos), url, size, SECOND, False)

    lettering(d, (l, 116), "JVKE", 36, BRASS, False)
    lettering(d, (r, 117), "原曲与曲谱", 36, INK, True, "rm")
    lettering(d, (l - 2, 205), "this is what winter feels like", 72, INK, False)
    rule(281)

    for i, (name, url) in enumerate(PLATFORMS):
        x0 = l if i % 2 == 0 else 1004
        y0 = 354 if i < 2 else 495
        lettering(d, (x0, y0), name, 38, INK, name == "网易云音乐")
        address(x0, y0 + 52, url, (942 if i % 2 == 0 else r) - x0)
    rule(622)

    lettering(d, (l, 680), "公开钢琴改编谱", 28, BRASS)
    lettering(d, (l - 1, 743), "PianoBlox Sheets  ·  Hard", 49, INK, False)
    lettering(d, (r, 746), "个人编谱者　原页未署名", 30, INK, True, "rm")
    for ypos, label, url in [(821, "谱面页面", SHEET), (881, "逐音文件", FILE)]:
        lettering(d, (l, ypos), label, 26, MUTED)
        address(l + 155, ypos, url, r - l - 155, 31)
    d.line((l, 933, r, 933), fill=(145, 162, 156, 255), width=1)
    lettering(d, (l, 978), "原曲演唱　JVKE", 25, SECOND)
    lettering(d, (r, 978), "中文译词　她曾踏月而去", 25, SECOND, True, "rm")
    return paper
