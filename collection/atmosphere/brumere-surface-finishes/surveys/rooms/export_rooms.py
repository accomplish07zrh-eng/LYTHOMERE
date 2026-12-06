"""Archive the original Brumère room-light textures without reimplementing the survey."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image


FORMAT = "lythomere.world-room-lights/1"
SOURCE = {
    "repository": "https://github.com/accomplish07zrh-eng/brumere-river-town",
    "commit": "b85c386e6f5f8c4cdf1d29da3897d4fc494581da",
    "catalogue_commit": "9a73be418d36ded7ffe3d16b3cd953180cf657e6",
    "module": "src/room-lighting.js",
    "layout_module": "src/geography.js",
    "world_domain_module": "src/world-domain.js",
    "call": "surveyRoomLights(layout())",
}
COLUMNS = ("p_x", "p_y", "p_z", "range", "axis_x", "axis_y", "axis_z", "power", "shift", "amber", "floor", "reserved")
ROW = struct.Struct("<12f")
SAMPLE = """
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { layout } from './src/geography.js';
import { fieldBounds } from './src/world-domain.js';
import { roomEmitters, roomGrid, surveyRoomLights } from './src/room-lighting.js';
const output = fileURLToPath(new URL(process.argv[2]));
const release = surveyRoomLights(layout());
try {
    const grid = roomGrid.value.image;
    const values = roomEmitters.value.image;
    if (!(grid.data instanceof Uint8Array) || !(values.data instanceof Float32Array) || values.width !== 3)
        throw new Error('Unexpected original room texture layout');
    const littleEndian = Buffer.alloc(values.data.byteLength);
    for (const [index, value] of values.data.entries()) littleEndian.writeFloatLE(value, index * 4);
    writeFileSync(`${output}/room-grid.rgba`, grid.data);
    writeFileSync(`${output}/room-values.bin`, littleEndian);
    console.log(JSON.stringify({ bounds: fieldBounds, gridSize: [grid.width, grid.height],
        tableSize: [values.width, values.height] }));
} finally {
    release();
}
"""


def digest(data):
    return sha256(data).hexdigest()


def git(checkout, *arguments):
    process = subprocess.run(["git", "-C", str(checkout), *arguments],
                             check=True, capture_output=True, encoding="utf-8")
    return process.stdout.strip()


def original_inputs(checkout):
    checkout = checkout.resolve()
    for tree, pin in ((checkout, SOURCE["commit"]), (checkout / "assets/lythomere", SOURCE["catalogue_commit"])):
        if git(tree, "rev-parse", "HEAD") != pin:
            raise ValueError(f"Expected {pin} at {tree}")
        if git(tree, "status", "--porcelain", "--untracked-files=no"):
            raise ValueError(f"Tracked source files differ from the pinned checkout: {tree}")
    with TemporaryDirectory(prefix="room-light-source-") as path:
        temp = Path(path)
        sample = subprocess.run(["node", "--input-type=module", "-", temp.as_uri()], cwd=checkout,
                                input=SAMPLE, check=True, capture_output=True, encoding="utf-8")
        shape = json.loads(sample.stdout)
        return shape, (temp / "room-grid.rgba").read_bytes(), (temp / "room-values.bin").read_bytes()


def read_rows(raw, size):
    width, height = size
    if width != 3 or not 1 < height <= 256 or len(raw) != height * ROW.size:
        raise ValueError("Expected one sentinel and up to 255 rows of three Float32 RGBA texels")
    if raw[:ROW.size] != bytes(ROW.size):
        raise ValueError("Entry 0 must be the all-zero sentinel")
    rows = [list(row) for row in ROW.iter_unpack(raw)]
    for index, row in enumerate(rows[1:], 1):
        if (not all(math.isfinite(value) for value in row)
                or row[3] <= 0 or row[7] < 0 or row[8] not in (0, 1, 2, 3) or not 0 <= row[9] <= 1
                or row[11] != 0 or not math.isclose(math.hypot(*row[4:7]), 1, abs_tol=1e-6)):
            raise ValueError(f"Invalid emitter row {index}")
    return rows


def check_grid(raw, size, emitter_count):
    width, height = size
    if width <= 0 or height <= 0 or len(raw) != width * height * 4:
        raise ValueError("Wrong RGBA grid length")
    used = set()
    for cell in struct.iter_unpack("4B", raw):
        ids = tuple(value for value in cell if value)
        if cell[:len(ids)] != ids or len(set(ids)) != len(ids) or any(value > emitter_count for value in ids):
            raise ValueError("Invalid room ID, duplicate, or gap in grid cell")
        used.update(ids)
    if used != set(range(1, emitter_count + 1)):
        raise ValueError("Grid does not reference every original emitter")


def png_bytes(grid, size):
    output = BytesIO()
    Image.frombytes("RGBA", tuple(size), grid).save(output, format="PNG", optimize=True)
    return output.getvalue()


def decode_grid(png, size):
    with Image.open(BytesIO(png)) as image:
        if image.format != "PNG" or image.mode != "RGBA" or image.size != tuple(size):
            raise ValueError("Expected a room-grid RGBA PNG of the recorded size")
        return image.tobytes()


def describe(shape, grid, values, png):
    grid_size, table_size = shape["gridSize"], shape["tableSize"]
    rows = read_rows(values, table_size)
    check_grid(grid, grid_size, len(rows) - 1)
    bounds = shape["bounds"]
    if grid_size != [bounds["width"], bounds["depth"]]:
        raise ValueError("Expected the original one-texel-per-metre room grid")
    if decode_grid(png, grid_size) != grid:
        raise ValueError("PNG changed one of the four emitter IDs")
    return {
        "format": FORMAT,
        "source": SOURCE,
        "rights": "project-publication-only",
        "world_domain": {
            "unit": "metre", "up_axis": "+Y",
            "x_metres": [bounds["west"], bounds["west"] + bounds["width"]],
            "z_metres": [bounds["north"], bounds["north"] + bounds["depth"]],
            "columns_increase_towards": "+X", "rows_increase_towards": "+Z", "sampling": "texel-centre",
        },
        "grid": {"file": "room-grid.png", "size_px": grid_size, "encoding": "RGBA8_UINT_EMITTER_IDS",
                 "rgba_bytes": len(grid), "rgba_sha256": digest(grid), "png_sha256": digest(png),
                 "metres_per_texel": 1, "uv": "((X - west) / width, (Z - north) / depth)",
                 "empty_id": 0, "filter": "nearest", "wrap": "clamp-to-edge"},
        "table": {"file": "room-values.bin", "size_texels": table_size, "encoding": "RGBA32_FLOAT_LITTLE_ENDIAN",
                  "bytes": len(values), "sha256": digest(values), "row_stride_bytes": ROW.size,
                  "emitter_count": len(rows) - 1, "sentinel_row": 0, "columns": COLUMNS,
                  "shift_names": ["public", "evening", "morning", "duty"], "no_floor": -1000},
        "rows": rows,
    }


def descriptor_bytes(document):
    return (json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def run(checkout, output, verify=False):
    shape, grid, values = original_inputs(checkout)
    if verify:
        png = (output / "room-grid.png").read_bytes()
        if (output / "room-values.bin").read_bytes() != values:
            raise ValueError("The archived Float32 table differs from the original")
        if descriptor_bytes(describe(shape, grid, values, png)) != (output / "rooms.json").read_bytes():
            raise ValueError("The archived room descriptor differs from the original")
    else:
        png = png_bytes(grid, shape["gridSize"])
        document = descriptor_bytes(describe(shape, grid, values, png))
        output = output.resolve()
        if output.exists():
            raise ValueError(f"Use a new output directory: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".room-light-export-", dir=output.parent) as directory:
            stage = Path(directory) / "verified"
            stage.mkdir()
            (stage / "room-grid.png").write_bytes(png)
            (stage / "room-values.bin").write_bytes(values)
            (stage / "rooms.json").write_bytes(document)
            stage.rename(output)
    print(f"{shape['tableSize'][1] - 1} emitters, grid RGBA SHA-256 {digest(grid)}, Float32 SHA-256 {digest(values)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_checkout", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify", action="store_true", help="compare an existing archive with the original")
    args = parser.parse_args()
    try:
        run(args.original_checkout, args.output, args.verify)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Original source command failed: {(error.stderr or '').strip()}\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Room survey export failed: {error}\n")


if __name__ == "__main__":
    main()
