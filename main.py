#!/usr/bin/env python3
"""Eight-Arm Express: Noodle Lasso Over One Ramen Pot — entry validator & deployer."""

import hashlib
import os
import shutil
import struct
import sys


ENTRY_NAME = "entry.png"
EXPECTED_SHA256 = "4b29f7058c7890d89ba07746e3fb7a5a87daad051b1dcd21122c5a93427bab83"
MAX_SIZE = 1048576

# Candidate output directories, tried in priority order
OUTPUT_PATHS = ("MAKEFUN_OUTPUT_DIR", "/output", "./output")


def validate(path: str) -> None:
    """Raise ValueError on failure; checks size, PNG sig, IHDR 1024×1024, IEND, sha256."""
    with open(path, "rb") as fh:
        data = fh.read()

    if len(data) > MAX_SIZE:
        raise ValueError(f"entry.png is {len(data)} bytes, exceeds {MAX_SIZE} limit")

    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("entry.png missing PNG signature")

    if len(data) < 24:
        raise ValueError("entry.png too short for IHDR chunk")

    if struct.unpack(">I", data[8:12])[0] != 13:
        raise ValueError(f"IHDR length is {struct.unpack('>I', data[8:12])[0]}, expected 13")

    if data[12:16] != b"IHDR":
        raise ValueError("First chunk is not IHDR")

    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (1024, 1024):
        raise ValueError(f"IHDR reports {w}x{h}, expected 1024x1024")

    if data[-8:-4] != b"IEND":
        raise ValueError("entry.png missing IEND chunk at end")

    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        raise ValueError(
            f"SHA-256 mismatch: got {hashlib.sha256(data).hexdigest()}, expected {EXPECTED_SHA256}"
        )


def _try_copy(path: str, dest_path: str) -> str:
    """Attempt to copy *path* to *dest_path*; return the path on success, None on failure."""
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    shutil.copy2(path, dest_path)
    return dest_path


def deploy(path: str) -> None:
    """Copy entry.png through candidate output paths until one succeeds."""
    for candidate in OUTPUT_PATHS:
        # Resolve env-var-style candidates
        if candidate in os.environ:
            dest_path = os.path.join(os.environ[candidate], ENTRY_NAME)
        elif candidate.startswith("/") or candidate.startswith("."):
            dest_path = os.path.join(candidate, ENTRY_NAME)
        else:
            continue  # skip unresolvable entries

        try:
            result = _try_copy(path, dest_path)
            print(f"Copied to {candidate}: {result}")
            return
        except OSError:
            continue

    print("ERROR: all output paths failed", file=sys.stderr)
    sys.exit(1)


def main() -> int:
    """Validate entry.png beside this script, then deploy."""
    entry_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ENTRY_NAME)

    if not os.path.isfile(entry_path):
        print(f"ERROR: {entry_path} not found", file=sys.stderr)
        return 1

    try:
        validate(entry_path)
    except (ValueError, OSError) as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 1

    print("entry.png validated OK.")
    deploy(entry_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
