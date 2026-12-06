#!/usr/bin/env python3
"""Install the app icon from the approved artwork.

Reads the approved artwork, kept as delivered in docs/branding/:

    NogaiKeyboard_AppIcon_1024.png    1024 × 1024, opaque RGB PNG: the Nogai
                                      tamga in a white roundel above a white
                                      keyboard, on a red field

and writes into Assets.xcassets:

    AppIcon.appiconset/AppIcon-1024.png   the artwork itself, byte for byte
    AppLogo.imageset/AppLogo.png          512 × 512, the logo on the app's screen

Needs Pillow:

    python3 scripts/make_icon.py

The artwork is not redrawn: no pixel is repainted and nothing is cropped. The
app icon is a copy of the file; only the logo is scaled (Lanczos). The source
is the one file named above, pinned by its SHA-256: the script installs the
approved artwork or nothing, and any other file under that name stops it. New
artwork is installed by replacing the file and the hash together.

The script also checks what iOS requires of an app icon and stops if a check
fails: a 1024 px square PNG, no transparency, and a full-bleed square. Full
bleed here means that each corner carries the colour of the field 24 px
inside it (no pre-rounded corners) and that the outer 8 px hold no pixel of
another colour than the field (no margin, outline or shadow).
"""
import hashlib
import io
import os
import sys

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(REPO, "docs", "branding", "NogaiKeyboard_AppIcon_1024.png")
SOURCE_SHA256 = "3a241e7286dabed5be703e8e5a843930a3d51db3a2dbd5302966dd90fb9b6476"
ASSETS = os.path.join(REPO, "NogaiKeyboard", "NogaiKeyboard", "Assets.xcassets")
SIZE = 1024
LOGO_SIZE = 512
BORDER = 8        # px from each edge that are checked
REFERENCE = 24    # px inward from a corner where the field colour is sampled
TOLERANCE = 40    # summed RGB difference that counts as another colour


def distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def install(path, data):
    """Write the bytes, unless the file already holds exactly them."""
    if os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return "unchanged"
    with open(path, "wb") as f:
        f.write(data)
    return "written"


def main():
    name = os.path.basename(SOURCE)
    if not os.path.exists(SOURCE):
        sys.exit(f"error: no artwork in docs/branding/ (expected {name})")
    with open(SOURCE, "rb") as f:
        data = f.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        sys.exit(f"error: {name} is not the approved artwork (SHA-256 {digest}, "
                 f"expected {SOURCE_SHA256}); nothing was written")
    source = Image.open(io.BytesIO(data))
    if source.format != "PNG" or source.size != (SIZE, SIZE):
        sys.exit(f"error: the source is {source.format} {source.size}, expected a PNG of {SIZE} × {SIZE} px")
    if "A" in source.getbands() and source.getchannel("A").getextrema()[0] < 255:
        sys.exit("error: the source has transparent pixels; an app icon must be opaque")
    img = source.convert("RGB")
    px = img.load()

    last = SIZE - 1
    field = px[REFERENCE, REFERENCE]
    for (x, y), (ix, iy) in {(0, 0): (REFERENCE, REFERENCE), (last, 0): (last - REFERENCE, REFERENCE),
                             (0, last): (REFERENCE, last - REFERENCE),
                             (last, last): (last - REFERENCE, last - REFERENCE)}.items():
        if distance(px[x, y], px[ix, iy]) > TOLERANCE:
            sys.exit(f"error: the corner at ({x}, {y}) is not the colour of its field "
                     "(pre-rounded corners?); the artwork must be a full-bleed square")
    other = sum(1 for y in range(SIZE) for x in range(SIZE)
                if min(x, y, last - x, last - y) < BORDER and distance(px[x, y], field) > TOLERANCE)
    if other:
        sys.exit(f"error: {other} pixels in the outer {BORDER} px are not the colour of the field "
                 "(a margin, an outline or a shadow?); the artwork must be full bleed")

    logo = io.BytesIO()
    img.resize((LOGO_SIZE, LOGO_SIZE), Image.LANCZOS).save(logo, "PNG", optimize=True)
    icon_state = install(os.path.join(ASSETS, "AppIcon.appiconset", "AppIcon-1024.png"), data)
    logo_state = install(os.path.join(ASSETS, "AppLogo.imageset", "AppLogo.png"), logo.getvalue())

    corners = " ".join("#%02X%02X%02X" % px[x, y] for x, y in ((0, 0), (last, 0), (0, last), (last, last)))
    print(f"icon installed from {name}: app icon {SIZE} × {SIZE} RGB PNG, byte for byte ({icon_state}); "
          f"logo {LOGO_SIZE} × {LOGO_SIZE} ({logo_state}); no alpha, full bleed, "
          f"field #{'%02X%02X%02X' % field}, corner colours {corners}")


if __name__ == "__main__":
    main()
