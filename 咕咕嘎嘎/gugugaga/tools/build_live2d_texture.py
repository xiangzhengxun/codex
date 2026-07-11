from pathlib import Path
from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "img" / "standard" / "cat_model" / "cat.2048"
ORIGINAL = MODEL / "texture_00.original.png"
AI_ATLAS = ROOT / "assets" / "source" / "live2d-atlas-ai.png"
OUTPUT = MODEL / "texture_00.png"


def main() -> None:
    original = Image.open(ORIGINAL).convert("RGBA")
    repaint = Image.open(AI_ATLAS).convert("RGB")
    repaint = repaint.resize(original.size, Image.Resampling.LANCZOS)

    # The moc3 file addresses fixed UV polygons. Keep the original alpha mask
    # byte-for-byte so no generated pixels can alter an island silhouette.
    repaint.putalpha(original.getchannel("A"))
    repaint.save(OUTPUT)

    saved = Image.open(OUTPUT).convert("RGBA")
    alpha_delta = ImageChops.difference(
        original.getchannel("A"), saved.getchannel("A")
    ).getbbox()
    if alpha_delta is not None:
        raise RuntimeError("Live2D alpha mask changed")
    print(f"Wrote {OUTPUT}")
    print(f"Texture size: {saved.size[0]}x{saved.size[1]}")
    print("Alpha mask identical to original: True")


if __name__ == "__main__":
    main()
