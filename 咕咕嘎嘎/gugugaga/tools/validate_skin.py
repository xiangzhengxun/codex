import json
from pathlib import Path
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "img" / "standard"


def check_image(path: Path, size: tuple[int, int]) -> None:
    with Image.open(path) as image:
        assert image.size == size, f"{path.name}: expected {size}, got {image.size}"
        assert image.mode == "RGBA", f"{path.name}: expected RGBA, got {image.mode}"
        alpha = image.getchannel("A")
        assert alpha.getextrema()[1] > 0, f"{path.name}: no visible pixels"
        for point in ((0, 0), (size[0] - 1, 0)):
            assert alpha.getpixel(point) == 0, f"{path.name}: top corner is not transparent"


def main() -> None:
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    # Bongo Cat Mver 0.1.6 uses mode 1 for its standard desktop layout.
    assert config["mode"] == 1
    assert config["standard"]["l2d"] is False
    assert config["standard"]["mouse"] is False

    for required in ("Bongo Cat Mver.exe", "BongoCatMverUI.dll", "sfml-graphics-2.dll"):
        assert (ROOT / required).is_file(), f"missing runtime file: {required}"

    check_image(STANDARD / "cat.png", (612, 354))
    check_image(STANDARD / "up.png", (612, 354))
    for index in range(8):
        check_image(STANDARD / "hand" / f"{index}.png", (612, 400))

    for index in range(4):
        path = STANDARD / "face" / f"{index}.png"
        with Image.open(path) as image:
            assert image.size == (612, 354)
            assert image.mode == "RGBA"
            assert image.getchannel("A").getextrema() == (0, 0)

    print("PASS: runtime files, config, 8 hand poses, 4 face layers, dimensions and alpha")


if __name__ == "__main__":
    main()
