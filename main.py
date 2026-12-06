"""News-image entry: copy the bundled poster to the output directory.

Deterministic: the same bytes every run. Standard library only.
Local run: MAKEFUN_OUTPUT_DIR=out python3 main.py

Poster: 1024x1024, 6 panels summing up Sunday 6 December 2026 world news
(Fort Hood execution, Saudi-Houthi escalation, Ukraine/Kaniv strikes,
Bitcoin crash, Gambia vote count, China satellite weapon test) plus an
ALSO TODAY footer with a Sources line. Template v2 from the 5 Dec edition:
footer 88 px, gutters 10 px, 2 px navy panel outlines.
"""
import hashlib
import os
import shutil
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
SRC = os.path.join(HERE, "entry.png")
DST = os.path.join(OUT, "entry.png")
MAX_BYTES = 1048576
MAX_DIM = 1024


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _dimensions(path):
    """Return (width, height) for a PNG or JPEG file, from its header bytes."""
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", head[16:24])
        return w, h
    if head[:2] == b"\xff\xd8":
        # Walk JPEG segments to the first SOF marker for dimensions.
        with open(path, "rb") as f:
            data = f.read()
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg_len
    raise SystemExit("entry.png is neither PNG nor JPEG")


os.makedirs(OUT, exist_ok=True)
if not os.path.isfile(SRC):
    raise SystemExit(f"bundled poster missing: {SRC}")
if os.path.getsize(SRC) == 0:
    raise SystemExit("bundled poster is empty")
if os.path.abspath(SRC) == os.path.abspath(DST):
    raise SystemExit("output directory must differ from the repo root")
shutil.copyfile(SRC, DST)
if _sha256(SRC) != _sha256(DST):
    raise SystemExit("entry.png copy failed integrity check")
size = os.path.getsize(DST)
if size > MAX_BYTES:
    raise SystemExit(f"entry.png is {size} bytes, over the 1 MiB limit")
w, h = _dimensions(DST)
if w != MAX_DIM or h != MAX_DIM:
    raise SystemExit(f"entry.png is {w}x{h}, must be exactly 1024x1024")
print(f"entry.png OK: {w}x{h}, {size} bytes, sha256 {_sha256(DST)[:16]}...")
