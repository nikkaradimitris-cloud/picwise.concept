"""A look at how large the data kept only at OVHcloud is, to size a copy kept elsewhere: read-only.

Proposed to the owner on 27/12 (`docs/PICWISE_DAILY_WORK.md`, "The server's renewal of 24/01/2027"): a nightly copy
of the price history outside OVHcloud, made only on his yes; its size measured first. Prints, for each part of
`/srv/picwise/shared` the size on disk, and for the files that are not compressed already (the catalogue's memory, the
price history, among them) their size once compressed with gzip, read in pieces with nothing written; the free disk.
Names of files and sizes only. Changes nothing.
"""
import os
import shutil
import zlib

SHARED = "/srv/picwise/shared"
# Read in pieces of this size, compressed as gzip would compress them (level 6), nothing written.
PIECE = 4 * 1024 * 1024
SMALL = 1024 * 1024


def size_of(path: str) -> int:
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def gzipped_size(path: str) -> int:
    packer = zlib.compressobj(6, zlib.DEFLATED, 31)
    total = 0
    with open(path, "rb") as handle:
        while True:
            piece = handle.read(PIECE)
            if not piece:
                break
            total += len(packer.compress(piece))
    return total + len(packer.flush())


def mb(value: int) -> str:
    return f"{value / 1048576:,.1f} MB"


def main() -> int:
    parts = sorted(os.listdir(SHARED))
    print(f"{SHARED}: {mb(size_of(SHARED))} in all")
    for part in parts:
        print(f"  {part}: {mb(size_of(os.path.join(SHARED, part)))}")
    for root, _dirs, files in os.walk(SHARED):
        for name in sorted(files):
            path = os.path.join(root, name)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size < 50 * SMALL:
                continue
            line = f"  {os.path.relpath(path, SHARED)}: {mb(size)}"
            try:
                with open(path, "rb") as probe:
                    packed = probe.read(2) == b"\x1f\x8b"
                if not packed and not name.endswith((".gz", ".zst", ".bin")):
                    line += f", gzipped {mb(gzipped_size(path))}"
            except OSError:
                line += ", not readable by the site's user"
            print(line, flush=True)
    usage = shutil.disk_usage(SHARED)
    print(f"disk: {mb(usage.free)} free of {mb(usage.total)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
