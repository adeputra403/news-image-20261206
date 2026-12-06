"""News-image entry for 6 December 2026: write the bundled poster to /output.

The poster is a 1024x1024 PNG — six world-news panels for Sunday 6 December
2026 (Fort Hood execution, Saudi-Houthi escalation, Ukraine/Kaniv strikes,
Bitcoin's crash, the Gambia vote count, China's satellite weapon test) plus
an ALSO TODAY footer — bundled in this repository as entry.png. This program
copies it to the output directory and verifies the copy byte for byte.

Standard library only. No network, no randomness, no clock reads: two runs
produce identical bytes.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py [--output-dir DIR]
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
SIDE = 1024
CHUNK = 1 << 16
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8"


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(CHUNK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _probe_dimensions(path):
    """Return (width, height) of a PNG or JPEG file, read from its header."""
    with open(path, "rb") as handle:
        head = handle.read(1 << 16)
    if head[:8] == PNG_MAGIC:
        width, height = struct.unpack(">II", head[16:24])
        return width, height
    if head[:2] == JPEG_MAGIC:
        pos = 2
        while pos + 9 < len(head):
            if head[pos] != 0xFF:
                pos += 1
                continue
            marker = head[pos + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                height, width = struct.unpack(">HH", head[pos + 5:pos + 9])
                return width, height
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                pos += 2
                continue
            segment = struct.unpack(">H", head[pos + 2:pos + 4])[0]
            pos += 2 + segment
    return None


def _fail(message):
    print(f"entry: {message}", file=sys.stderr)
    return 2


def _check_bundled(path):
    """Validate the bundled poster; return (size, sha256) or an error string."""
    if not os.path.isfile(path):
        return None, f"bundled poster missing: {path}"
    size = os.path.getsize(path)
    if size == 0:
        return None, "bundled poster is empty"
    if size > MAX_BYTES:
        return None, f"bundled poster is {size} bytes, over the 1 MiB limit"
    dims = _probe_dimensions(path)
    if dims is None:
        return None, "bundled poster is neither PNG nor JPEG"
    if dims != (SIDE, SIDE):
        return None, f"bundled poster is {dims[0]}x{dims[1]}, must be 1024x1024"
    return (size, _sha256_file(path)), None


def _copy_verified(src, dst, expected):
    try:
        shutil.copyfile(src, dst)
    except OSError as exc:
        return f"cannot write {dst}: {exc}"
    got = (os.path.getsize(dst), _sha256_file(dst))
    if got != expected:
        return f"copy failed integrity check: {dst} differs from {src}"
    return None


def _parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Copy the bundled news poster to the output directory.")
    parser.add_argument(
        "--output-dir", default=None,
        help="output directory (default: $MAKEFUN_OUTPUT_DIR or /output)")
    return parser.parse_args(argv)


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    args = _parse_args(argv)
    out = args.output_dir or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    dst = os.path.join(out, "entry.png")
    if os.path.abspath(src) == os.path.abspath(dst):
        return _fail("output directory must differ from the repo root")
    checked, error = _check_bundled(src)
    if error is not None:
        return _fail(error)
    os.makedirs(out, exist_ok=True)
    error = _copy_verified(src, dst, checked)
    if error is not None:
        return _fail(error)
    size, digest = checked
    print(f"entry.png OK: 1024x1024, {size} bytes, sha256 {digest[:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
