#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture Contest.

Writes one 1024x1024 picture to /output/entry.png: a chubby dog caught
red-pawed on top of the ruined Christmas dinner table, one paw in the
cranberry sauce, a drumstick bone in its grinning mouth, wide guilty
eyes on the viewer, captioned "The turkey attacked first."

The artwork ships in assets/; this program normalises it to a PNG of at
most 1024x1024 and at most 1 MiB, as the gate requires.
"""

import glob
import os


def find_artwork() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    for pattern in ("assets/*.webp", "assets/*.png", "assets/*.jpg",
                    "assets/*.jpeg"):
        hits = sorted(glob.glob(os.path.join(here, pattern)))
        if hits:
            return hits[0]
    raise FileNotFoundError("no artwork found in assets/")


def main() -> None:
    from PIL import Image

    img = Image.open(find_artwork()).convert("RGB")
    img.thumbnail((1024, 1024), Image.LANCZOS)

    out_dir = "/output" if os.path.isdir("/output") else "."
    out_path = os.path.join(out_dir, "entry.png")
    img.save(out_path, "PNG", optimize=True)

    # Gate cap: 1 MiB. Quantise progressively until under it.
    colours = 256
    while os.path.getsize(out_path) > 1_048_576 and colours >= 32:
        img.quantize(colors=colours).save(out_path, "PNG", optimize=True)
        colours //= 2

    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
