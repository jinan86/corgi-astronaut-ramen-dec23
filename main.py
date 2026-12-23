#!/usr/bin/env python3
"""Zero-G Noodle Wrestle — salin scene.jpg ke entry.png setelah validasi ketat.

Aturan validasi:
- scene.jpg harus ada di samping main.py.
- File harus JPEG utuh: diawali SOI (FF D8) dan diakhiri EOI (FF D9).
- Dimensi dari segmen SOF0/SOF2 harus persegi, > 0, dan <= 1024.
- Ukuran file harus < 1 MiB.
Output: entry.png di MAKEFUN_OUTPUT_DIR (bila diset) atau /output,
byte-identik dengan scene.jpg.
"""

import os
import sys
from pathlib import Path

MAX_BYTES = 1024 * 1024  # 1 MiB, eksklusif
MAX_DIM = 1024

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"

# Marker JPEG yang tidak membawa payload (tanpa field length).
STANDALONE_MARKERS = {0x01} | set(range(0xD0, 0xD9))  # TEM, RST0-7, SOI
SOF_MARKERS = {0xC0, 0xC2}  # SOF0 (baseline), SOF2 (progressive)


def fail(message):
    raise SystemExit(f"main.py: error: {message}")


def parse_dimensions(data):
    """Parse segmen JPEG dan kembalikan (width, height) dari SOF0/SOF2.

    Pemindaian header berlanjut sampai SOS agar SOF ganda dan SOI kedua
    ikut tertolak, bukan hanya SOF pertama yang dipercaya.
    """
    pos = 2  # lewati SOI
    size = len(data)
    dims = None
    while pos < size:
        # Setiap segmen diawali 0xFF; byte 0xFF berulang adalah padding.
        if data[pos] != 0xFF:
            fail(f"byte tak terduga 0x{data[pos]:02X} di offset {pos}, "
                 "mengharapkan awal segmen 0xFF")
        while pos < size and data[pos] == 0xFF:
            pos += 1
        if pos >= size:
            fail("file terpotong: marker tidak lengkap")
        marker = data[pos]
        pos += 1
        if marker == 0x00:
            fail("marker 0x00 tidak valid di luar data scan")
        if marker == 0xD9:
            fail("EOI ditemukan sebelum data scan (SOS)")
        if marker == 0xD8:
            fail("SOI kedua ditemukan di region header")
        if marker in STANDALONE_MARKERS:
            continue
        # Segmen lain: 2 byte length (termasuk 2 byte length itu sendiri).
        if pos + 2 > size:
            fail(f"file terpotong: length segmen 0xFF{marker:02X} tidak lengkap")
        seg_len = int.from_bytes(data[pos:pos + 2], "big")
        if seg_len < 2:
            fail(f"length segmen 0xFF{marker:02X} tidak valid: {seg_len}")
        if pos + seg_len > size:
            fail(f"file terpotong: segmen 0xFF{marker:02X} melewati akhir file")
        if marker in SOF_MARKERS:
            if dims is not None:
                fail("segmen SOF ganda ditemukan")
            payload = data[pos + 2:pos + seg_len]
            if len(payload) < 5:
                fail(f"segmen SOF 0xFF{marker:02X} terlalu pendek")
            height = int.from_bytes(payload[1:3], "big")
            width = int.from_bytes(payload[3:5], "big")
            dims = (width, height)
        if marker == 0xDA:  # SOS: data scan mulai, header selesai
            if dims is None:
                fail("SOS ditemukan sebelum segmen SOF0/SOF2")
            return dims
        pos += seg_len
    fail("segmen SOF0/SOF2 tidak ditemukan")


def validate(scene_path):
    """Validasi scene.jpg; gagal keras bila tidak memenuhi syarat.

    Mengembalikan bytes isi file yang sudah tervalidasi.
    """
    if not scene_path.is_file():
        fail(f"file tidak ditemukan: {scene_path}")
    data = scene_path.read_bytes()
    if len(data) >= MAX_BYTES:
        fail(f"ukuran file {len(data)} byte >= batas 1 MiB")
    if len(data) < 4 or not data.startswith(SOI):
        fail("bukan JPEG: tidak diawali SOI (FF D8)")
    if not data.endswith(EOI):
        fail("bukan JPEG utuh: tidak diakhiri EOI (FF D9)")
    width, height = parse_dimensions(data)
    if width == 0 or height == 0:
        fail(f"dimensi nol tidak valid: {width}x{height}")
    if width != height:
        fail(f"dimensi harus persegi, ditemukan {width}x{height}")
    if width > MAX_DIM:
        fail(f"dimensi {width}x{height} melebihi batas {MAX_DIM}")
    return data


def main():
    here = Path(__file__).resolve().parent
    scene = here / "scene.jpg"
    data = validate(scene)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.png"
    # Tulis bytes tervalidasi apa adanya agar output byte-identik.
    dest.write_bytes(data)
    print(f"OK: {scene} -> {dest} ({len(data)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
