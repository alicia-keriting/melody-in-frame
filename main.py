"""make.fun entry: write the finished melody picture to /output/entry.png.

The picture is the 1024x1024 PNG the build produced; this program only
places it where the harness asks for it, byte for byte, so both runs agree.
"""
import os
import shutil
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = HERE / "assets" / "entry.png"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
EDGE = 1024


def entry_image() -> Path:
    """The shipped picture, refused early unless it is the gate's own shape."""
    if not IMAGE.is_file():
        raise SystemExit(f"missing picture: {IMAGE.name}")
    data = IMAGE.read_bytes()
    if data[:8] != PNG_MAGIC:
        raise SystemExit(f"not a PNG: {IMAGE.name}")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"too large for the gate: {len(data)} bytes")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EDGE, EDGE):
        raise SystemExit(f"wrong size: {width}x{height}, the gate wants {EDGE}x{EDGE}")
    return IMAGE


def main() -> None:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    source = entry_image()
    shutil.copyfile(source, target)
    written = target.read_bytes()
    if written[:8] != PNG_MAGIC:
        raise SystemExit("the written picture lost its PNG header")
    if len(written) != source.stat().st_size:
        raise SystemExit("the written picture is not a byte-for-byte copy")
    width, height = struct.unpack(">II", written[16:24])
    if (width, height) != (EDGE, EDGE):
        raise SystemExit(f"the written picture measures {width}x{height}, not {EDGE}x{EDGE}")


if __name__ == "__main__":
    main()
