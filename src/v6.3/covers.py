# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=11.2,<13"]
# ///
"""Create three 1920 x 1080 editorial covers from the project's art and master."""
from pathlib import Path
from io import BytesIO
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/v6.3/covers"
MOVIE = OUT.parent / "JVKE - this is what winter feels like (V6.3).mp4"
SIZE = (1920, 1080)
NAVY = "#173747"
PAPER = "#F2F0E6"
GOLD = "#D5AC72"
FONTS = Path("C:/Windows/Fonts")


def title(canvas, xy, content, size, font="georgia.ttf", color=NAVY):
    face = ImageFont.truetype(str(FONTS / font), size)
    ImageDraw.Draw(canvas).text(xy, content, font=face, fill=color, anchor="lt")


def frame(seconds):
    data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(seconds),
                                    "-i", str(MOVIE), "-frames:v", "1", "-f", "image2pipe",
                                    "-vcodec", "png", "-"])
    return Image.open(BytesIO(data)).convert("RGB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    art = Image.open(ROOT / "cover/this is what winter feels like.jpg").convert("RGB")
    # The garden carries across the entire spread, fading into a paper margin.
    garden = ImageOps.fit(art, SIZE, centering=(.5, .56))
    mask = Image.linear_gradient("L").rotate(90).resize(SIZE)
    mask = mask.point(lambda x: round(246 * (1 - min(1, max(0, (x-82)/140)))**1.4))
    floral = Image.composite(Image.new("RGB", SIZE, "#E0EDF0"), garden, mask)
    title(floral, (103, 108), "J V K E", 60)
    title(floral, (92, 286), "this is what", 107)
    title(floral, (73, 399), "winter", 249, "georgiai.ttf")
    title(floral, (104, 665), "feels like", 107)
    ImageDraw.Draw(floral).line((110, 879, 435, 879), fill=NAVY, width=3)
    title(floral, (110, 911), "冬日编曲谱", 51, "simsun.ttc")
    floral.save(OUT / "01-winter-bloom.jpg", quality=94, subsampling=0)

    score = frame(149)
    board = Image.new("RGB", SIZE, NAVY)
    band = ImageOps.fit(score.crop((0, 570, 1920, 990)), (1920, 405))
    board.paste(band, (0, 675))
    drawing = ImageDraw.Draw(board)
    drawing.rectangle((0, 664, 1920, 675), fill=GOLD)
    title(board, (88, 82), "J V K E", 54, color=GOLD)
    title(board, (79, 218), "冬日编曲谱", 159, "simsun.ttc", PAPER)
    title(board, (94, 467), "this is what winter feels like", 81, "georgiai.ttf", PAPER)
    inset = ImageOps.fit(art, (455, 455))
    board.paste(inset, (1372, 104))
    board.save(OUT / "02-arrangement.jpg", quality=94, subsampling=0)

    sleeve = Image.new("RGB", SIZE, PAPER)
    sleeve.paste(ImageOps.fit(art, (882, 882)), (93, 96))
    drawing = ImageDraw.Draw(sleeve)
    drawing.line((1044, 100, 1824, 100), fill=NAVY, width=3)
    title(sleeve, (1047, 155), "JVKE", 76)
    title(sleeve, (1043, 309), "this is", 97)
    title(sleeve, (1041, 432), "what winter", 103, "georgiai.ttf")
    title(sleeve, (1041, 565), "feels like", 112)
    drawing.line((1044, 808, 1824, 808), fill=NAVY, width=3)
    title(sleeve, (1047, 855), "冬日编曲谱", 59, "simsun.ttc")
    title(sleeve, (1049, 945), "115 BPM    /    4/4", 29)
    sleeve.save(OUT / "03-record-sleeve.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    main()
