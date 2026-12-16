"""Crop the college crest to a square and write docs/logos/nec.png.

The crest supplied by the department sits in a wide canvas with the artwork
in the middle. This finds the ink, squares the box around it so the crest is
centred with equal air on all four sides, and leaves a small margin so the
gear teeth do not touch the edge.

    python docs/crop_logo.py <source image>
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
OUT = HERE / "logos" / "nec.png"
MARGIN = 0.03          # share of the square left as white air
SIZE = 1100            # pixels, enough for 1.3 in at well over 300 dpi


def ink_box(image, threshold=25):
    """The bounding box of everything that is not the white background."""
    rgb = image.convert("RGB")
    white = Image.new("RGB", rgb.size, (255, 255, 255))
    mask = ImageChops.difference(rgb, white).convert("L")
    return mask.point(lambda p: 255 if p > threshold else 0).getbbox()


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not src or not src.exists():
        raise SystemExit("usage: python docs/crop_logo.py <source image>")

    image = Image.open(src)
    if image.mode in ("RGBA", "LA", "P"):
        # Flatten onto white so the transparent corners do not go black.
        flat = Image.new("RGB", image.size, (255, 255, 255))
        rgba = image.convert("RGBA")
        flat.paste(rgba, mask=rgba.split()[3])
        image = flat
    else:
        image = image.convert("RGB")

    box = ink_box(image)
    if box is None:
        raise SystemExit("the source looks blank")
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0)
    side = int(round(side / (1 - 2 * MARGIN)))        # add the white air
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2

    square = Image.new("RGB", (side, side), (255, 255, 255))
    square.paste(image, (side // 2 - cx, side // 2 - cy))
    square = square.resize((SIZE, SIZE), Image.LANCZOS)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    square.save(OUT, optimize=True)
    print(f"ink {x1 - x0}x{y1 - y0} -> square {side} -> {OUT.name} {square.size}")


if __name__ == "__main__":
    main()
