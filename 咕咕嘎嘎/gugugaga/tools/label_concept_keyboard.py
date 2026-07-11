from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / "assets" / "preview"
SOURCE = PREVIEW / "concept-unlabeled.png"
OUTPUT = PREVIEW / "concept-keyboard-character-facing.png"
FONT = Path(r"C:\Windows\Fonts\arialbd.ttf")


def glyph(letter: str) -> Image.Image:
    tile = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    font = ImageFont.truetype(str(FONT), 34)
    box = draw.textbbox((0, 0), letter, font=font, stroke_width=1)
    width = box[2] - box[0]
    height = box[3] - box[1]
    draw.text(
        ((80 - width) / 2 - box[0], (80 - height) / 2 - box[1]),
        letter,
        font=font,
        fill=(22, 22, 22, 255),
        stroke_width=1,
        stroke_fill=(22, 22, 22, 255),
    )
    # 180 degrees toward the character plus the keyboard's screen-space slant.
    return tile.rotate(190, resample=Image.Resampling.BICUBIC, expand=False)


def main() -> None:
    image = Image.open(SOURCE).convert("RGBA")
    centers = {
        "Q": (762, 703), "W": (843, 718), "E": (924, 734), "R": (1004, 750),
        "A": (729, 751), "S": (812, 768), "D": (895, 784), "F": (978, 801),
    }
    for letter, (x, y) in centers.items():
        tile = glyph(letter)
        image.alpha_composite(tile, (x - 40, y - 40))
    image.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
