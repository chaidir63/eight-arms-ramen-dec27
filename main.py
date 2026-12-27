#!/usr/bin/env python3
"""Eight-Arm Express: Noodle Lasso Over One Ramen Pot — entry validator & deployer."""

import hashlib
import os
import shutil
import struct
import sys


ENTRY_NAME = "entry.png"
EXPECTED_SHA256 = "2e7b259b9180910dea802ee1af0e25709fd8f9badc2807685eb397946dd0c653"
MAX_SIZE = 1048576


def validate(path: str) -> None:
    """Raise ValueError on any validation failure.

    Checks: file existence (caller checks size), PNG signature,
    IHDR 1024x1024, IEND at end, and SHA-256.
    """
    with open(path, "rb") as fh:
        data = fh.read()

    if len(data) > MAX_SIZE:
        raise ValueError(
            f"entry.png is {len(data)} bytes, exceeds {MAX_SIZE} limit"
        )

    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("entry.png is not a valid PNG (bad signature)")

    # IHDR chunk must start at offset 12 and be 13 bytes long
    if len(data) < 24:
        raise ValueError("entry.png too short for IHDR chunk")

    ihdr_len = struct.unpack(">I", data[8:12])[0]
    if ihdr_len != 13:
        raise ValueError(
            f"IHDR length is {ihdr_len}, expected 13"
        )

    if data[12:16] != b"IHDR":
        raise ValueError("First chunk is not IHDR")

    w, h = struct.unpack(">II", data[16:24])
    if (w, h) != (1024, 1024):
        raise ValueError(f"IHDR reports {w}x{h}, expected 1024x1024")

    # IEND must be the last chunk
    if data[-8:-4] != b"IEND":
        raise ValueError("entry.png is missing IEND chunk at end")

    # SHA-256
    actual = hashlib.sha256(data).hexdigest()
    if actual != EXPECTED_SHA256:
        raise ValueError(
            f"SHA-256 mismatch: got {actual}, expected {EXPECTED_SHA256}"
        )


def resolve_output_dir() -> str:
    """Return the first writable output directory.

    Priority: MAKEFUN_OUTPUT_DIR env var (if set to a non-empty string),
    then /output, then ./output.
    """
    candidates = []

    # Step 1: env var (only if present and non-empty)
    env_val = os.environ.get("MAKEFUN_OUTPUT_DIR", "")
    if env_val:
        candidates.append(os.path.join(env_val, ENTRY_NAME))

    # Step 2: fallback paths (always attempted)
    candidates.extend([
        os.path.join("/output", ENTRY_NAME),
        os.path.join("./output", ENTRY_NAME),
    ])

    for candidate in candidates:
        dname = os.path.dirname(candidate) or "."
        try:
            os.makedirs(dname, exist_ok=True)
            # Touch to confirm writability
            tmp = os.path.join(dname, ".write_test")
            with open(tmp, "w"):
                pass
            os.remove(tmp)
            return dname
        except OSError:
            continue

    raise SystemExit("ERROR: cannot write to any candidate output directory")


def deploy(entry_path: str) -> None:
    """Copy entry.png to the first writable output directory."""
    out_dir = resolve_output_dir()
    dest = os.path.join(out_dir, ENTRY_NAME)
    shutil.copy2(entry_path, dest)
    print(f"Deployed to {dest}")


def main() -> int:
    """Validate entry.png beside this script, then deploy."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    entry_path = os.path.join(script_dir, ENTRY_NAME)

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
