# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy>=2,<3","Pillow>=11,<13","opencv-python-headless>=4.10,<5"]
# ///
"""Build the V5 multiplane artwork from the original album jacket in cover/."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).resolve().parent / "assets"
JACKET = ROOT / "cover" / "this is what winter feels like.jpg"


def softstep(a, b, values):
    k = np.clip((values - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def extract_branches(source):
    rgb = np.asarray(source, dtype=np.float32)
    r, g, b = np.moveaxis(rgb, 2, 0)
    blue = 0.68 * (b - r) + 0.32 * (g - r)
    # Pale snow and warm umber ink occupy a different color locus from the sky.
    # Refine the boundary in a narrow band to retain individual paint marks.
    rough = np.maximum(1 - softstep(32, 67, blue), 1 - softstep(99, 151, b))
    solid = np.uint8(rough > 0.53)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(solid)
    keep = (stats[:, cv2.CC_STAT_AREA] >= 18).astype("uint8")
    keep[0] = 0
    solid = keep[labels] if count else solid
    support = cv2.dilate(solid, np.ones((5, 5), np.uint8))
    alpha = np.clip(rough * support, 0, 1)
    # Remove a small amount of reflected blue at the edge of the matte.
    sky = np.stack((b * 0.65, b * 0.86, b), axis=-1)
    mix = (alpha * (1 - alpha) * 0.65)[..., None]
    color = np.clip((rgb - mix * sky) / (1 - mix), 0, 255)
    return Image.fromarray(np.uint8(np.dstack((color, alpha * 255)))), solid


def sky_texture(source, mask):
    rgb = np.asarray(source)
    # Fill the wood/flower regions with the immediately surrounding brush color.
    small = cv2.resize(rgb, (750, 750), interpolation=cv2.INTER_AREA)
    stencil = cv2.resize(mask, (750, 750), interpolation=cv2.INTER_AREA)
    stencil = cv2.dilate(stencil, np.ones((11, 11), np.uint8)) * 255
    clean = cv2.inpaint(small, stencil, 6, cv2.INPAINT_TELEA)
    # Center-color a real open-sky crop; mirroring all four quadrants gives a
    # continuous edge on the repeating canvas without introducing foreign art.
    interior = (1 - mask).copy()
    interior[[0, -1], :] = 0
    interior[:, [0, -1]] = 0
    open_sky = cv2.distanceTransform(interior, cv2.DIST_L2, 5)
    cy, cx = np.unravel_index(int(open_sky.argmax()), open_sky.shape)
    half = min(112, int(open_sky[cy, cx] / 1.48), cx, cy, 1499 - cx, 1499 - cy)
    crop = rgb[cy - half : cy + half, cx - half : cx + half].astype("f4")
    broad = cv2.GaussianBlur(crop, (0, 0), 23)
    detail = np.clip((crop - broad) * 0.60 + 128, 0, 255).astype("uint8")
    tile = Image.fromarray(detail).resize((214, 214), Image.Resampling.LANCZOS)
    texture = Image.new("RGB", (428, 428))
    for ix in range(2):
        for iy in range(2):
            part = ImageOps.mirror(tile) if ix else tile
            texture.paste(ImageOps.flip(part) if iy else part, (ix * 214, iy * 214))
    Image.fromarray(clean).filter(ImageFilter.GaussianBlur(27)).save(
        ASSETS / "sky.jpg", quality=96
    )
    texture.save(ASSETS / "brush.png")


def sprig(plate, bounds, name, feather):
    piece = plate.crop(bounds)
    alpha = np.asarray(piece.getchannel("A"), dtype="f4").copy()
    y, x = np.indices(alpha.shape)
    left, top, right, bottom = feather
    for ramp, width in (
        (x, left),
        (y, top),
        (alpha.shape[1] - 1 - x, right),
        (alpha.shape[0] - 1 - y, bottom),
    ):
        if width:
            alpha *= softstep(0, width, ramp)
    piece.putalpha(Image.fromarray(np.uint8(alpha)))
    piece.save(ASSETS / name, lossless=True, method=6)


def main():
    ASSETS.mkdir(exist_ok=True)
    with Image.open(JACKET) as im:
        source = im.convert("RGB")
    if source.size != (1500, 1500):
        raise ValueError("This composition uses the 1500 px NetEase single cover")
    plate, mask = extract_branches(source)
    plate.save(ASSETS / "branches.webp", lossless=True, method=6)
    sky_texture(source, mask)
    sprig(plate, (0, 245, 793, 767), "spray.webp", (0, 50, 140, 85))
    sprig(plate, (774, 0, 1500, 567), "canopy.webp", (125, 0, 0, 87))
    sprig(plate, (224, 952, 1064, 1499), "blossoms.webp", (96, 57, 105, 0))


if __name__ == "__main__":
    main()
