import json
from pathlib import Path
from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "img" / "standard" / "cat_model"
TEXTURES = MODEL / "cat.2048"


def main() -> None:
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    assert config["mode"] == 1
    assert config["standard"]["l2d"] is True
    assert config["standard"]["mouse"] is True

    model = json.loads((MODEL / "cat.model3.json").read_text(encoding="utf-8"))
    refs = model["FileReferences"]
    for relative in (refs["Moc"], refs["Physics"], refs["DisplayInfo"]):
        assert (MODEL / relative).is_file(), f"missing Live2D file: {relative}"
    assert refs["Textures"] == ["cat.2048/texture_00.png"]

    original = Image.open(TEXTURES / "texture_00.original.png").convert("RGBA")
    current = Image.open(TEXTURES / "texture_00.png").convert("RGBA")
    assert current.size == (2048, 2048)
    assert current.mode == "RGBA"
    assert ImageChops.difference(
        original.getchannel("A"), current.getchannel("A")
    ).getbbox() is None
    assert ImageChops.difference(original.convert("RGB"), current.convert("RGB")).getbbox()

    print("PASS: Live2D mode, model references, 2048 RGBA texture and exact UV alpha mask")


if __name__ == "__main__":
    main()
