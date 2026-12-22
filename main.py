#!/usr/bin/env python3
"""Write the corgi astronaut ramen picture to /output/entry.png.

The artwork ships in this repository as scene.jpg (1024x1024 JPEG).
This program validates the asset against the competition gate
(whole JPEG, square, at most 1024x1024, under 1 MiB) and then
copies its bytes deterministically to the output path.
Standard library only, no network.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "scene.jpg")
MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024


def jpeg_dimensions(data):
    """Return (width, height) from the first SOF segment of a JPEG."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("asset is not a JPEG (missing SOI marker)")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        raise ValueError("asset is not a whole JPEG (missing EOI marker)")
    pos = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG segment at offset %d" % pos)
        marker = data[pos + 1]
        if marker in sof_markers:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found before image data
            break
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + length
    raise ValueError("no SOF segment found in JPEG")


def validate(data):
    if not data:
        raise ValueError("asset is empty")
    if len(data) > MAX_BYTES:
        raise ValueError("asset is %d bytes, over the 1 MiB gate" % len(data))
    width, height = jpeg_dimensions(data)
    if width != height:
        raise ValueError("asset is %dx%d, not square" % (width, height))
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError("asset is %dx%d, over 1024x1024" % (width, height))
    return width, height


def output_path():
    if os.path.isdir("/output") or os.access("/", os.W_OK):
        return "/output/entry.png"
    return os.path.join(HERE, "output", "entry.png")


def main():
    with open(ASSET, "rb") as fh:
        data = fh.read()
    width, height = validate(data)
    dest = output_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, dest)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (dest, width, height, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
