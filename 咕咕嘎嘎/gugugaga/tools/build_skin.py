from pathlib import Path
from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "source"
STANDARD = ROOT / "img" / "standard"
RESAMPLE = Image.Resampling.LANCZOS


def alpha_bbox(image: Image.Image) -> tuple[int, int, int, int]:
    bbox = image.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError("source image has no visible pixels")
    return bbox


def prepare_base() -> Image.Image:
    source = Image.open(SOURCE / "character-master.png").convert("RGBA")
    # The engine's base layer is 612x354. A direct fit keeps the full desk and
    # keyboard visible while matching its fixed rendering contract.
    return source.resize((612, 354), RESAMPLE)


def prepare_flipper() -> Image.Image:
    source = Image.open(SOURCE / "flipper-master.png").convert("RGBA")
    source = source.crop(alpha_bbox(source))
    return source.resize((40, 108), RESAMPLE)


def paste_rotated(canvas: Image.Image, sprite: Image.Image, x: int, y: int,
                  angle: float, mirror: bool = False) -> None:
    item = ImageOps.mirror(sprite) if mirror else sprite
    item = item.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    canvas.alpha_composite(item, (x, y))


def build_hand(sprite: Image.Image, poses: list[tuple[int, int, float, bool]]) -> Image.Image:
    canvas = Image.new("RGBA", (612, 400), (0, 0, 0, 0))
    for pose in poses:
        paste_rotated(canvas, sprite, *pose)
    return canvas


def main() -> None:
    base = prepare_base()
    base.save(STANDARD / "cat.png")
    base.save(STANDARD / "up.png")
    base.save(STANDARD / "mousebg.png")
    base.save(STANDARD / "tabletbg.png")

    blank_face = Image.new("RGBA", (612, 354), (0, 0, 0, 0))
    for index in range(4):
        blank_face.save(STANDARD / "face" / f"{index}.png")

    flipper = prepare_flipper()
    poses = [
        [(224, 238, -18, False)],
        [(242, 238, -9, False)],
        [(260, 238, 1, False)],
        [(348, 238, 18, True)],
        [(206, 239, -27, False)],
        [(366, 239, 27, True)],
        [(225, 238, -17, False), (347, 238, 17, True)],
        [(270, 238, 5, False), (304, 238, -5, True)],
    ]
    preview_dir = ROOT / "assets" / "preview"
    preview_dir.mkdir(parents=True, exist_ok=True)
    for index, pose in enumerate(poses):
        hand = build_hand(flipper, pose)
        hand.save(STANDARD / "hand" / f"{index}.png")
        preview = Image.new("RGBA", (612, 400), (238, 242, 246, 255))
        preview.alpha_composite(base, (0, 0))
        preview.alpha_composite(hand, (0, 0))
        preview.convert("RGB").save(preview_dir / f"pose-{index}.jpg", quality=92)

    # Kept for compatibility even though mouse-follow mode is disabled.
    arm = Image.new("RGBA", (360, 232), (0, 0, 0, 0))
    arm_sprite = flipper.resize((40, 108), RESAMPLE)
    paste_rotated(arm, arm_sprite, 160, 75, 0)
    arm.save(STANDARD / "arm.png")
    ImageOps.mirror(arm).save(STANDARD / "arm副本.png")


if __name__ == "__main__":
    main()
