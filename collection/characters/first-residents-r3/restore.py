"""Restore the First Residents R3 archive from its four raw binary parts (Python 3.8+)."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def restore(directory):
    here = Path(__file__).resolve().parent
    archive = json.loads((here / "register.json").read_text(encoding="utf-8"))["archive"]
    parts = archive["partBytes"]
    names = [archive["name"] + f".{i:03d}" for i in range(1, 5)]
    expected = (here / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    received = (directory / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    if received != expected:
        raise ValueError("The download checksum list differs from the catalogue copy.")
    sums = {name: digest for digest, name in (line.split("  ", 1) for line in expected)}
    if set(parts) != set(names) or set(sums) != {*names, archive["name"]}:
        raise ValueError("The catalogue part list is incomplete.")
    output = directory / archive["name"]
    for name in names:
        if (directory / name).stat().st_size != parts[name]:
            raise ValueError(f"Incorrect part size: {name}")

    total = hashlib.sha256()
    written = 0
    combined = output.open("xb")
    try:
        with combined:
            for name in names:
                part = hashlib.sha256()
                with (directory / name).open("rb") as stream:
                    for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
                        part.update(block)
                        total.update(block)
                        combined.write(block)
                        written += len(block)
                if part.hexdigest() != sums[name]:
                    raise ValueError(f"SHA-256 mismatch: {name}")
        if written != archive["bytes"] or total.hexdigest() != archive["sha256"] or total.hexdigest() != sums[output.name]:
            raise ValueError("The restored ZIP does not match its registered size and SHA-256.")
    except BaseException:
        # The exclusive open above created this file. Discard incomplete output on failure.
        output.unlink()
        raise
    print(f"{output.name}  {written} bytes  SHA-256 {total.hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder containing .001 to .004 and SHA256SUMS.txt")
    try:
        restore(parser.parse_args().directory)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
