"""Export selected, registered RGBA grids from a standalone Brumère site packet."""

import argparse
import base64
import binascii
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from math import isclose, isfinite
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory
import zlib


FORMAT = "lythomere.world-surveys/1"
SCRIPT_ID = "brumere-site"


class SiteTag(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.capture = False
        self.found = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        properties = dict(attrs)
        if tag == "script" and properties.get("id") == SCRIPT_ID:
            if self.found:
                raise ValueError("The offline build has more than one site packet")
            if properties.get("type") != "application/octet-stream":
                raise ValueError("The site packet must be an application/octet-stream script")
            self.found = self.capture = True

    def handle_data(self, data):
        if self.capture:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.capture:
            self.capture = False


def object_with_unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = value
    return result


def read_packet(html):
    parser = SiteTag()
    parser.feed(html.decode("utf-8-sig"))
    parser.close()
    if not parser.found or parser.capture:
        raise ValueError("The offline build has no complete site packet")
    compressed = base64.b64decode("".join("".join(parser.text).split()), validate=True)
    packet = gzip.decompress(compressed)
    if len(packet) < 4:
        raise ValueError("Site packet has no header length")
    length, = struct.unpack_from("<I", packet)
    start = (4 + length + 3) & ~3
    if not length or start > len(packet):
        raise ValueError("Site header extends past the packet")
    header = json.loads(packet[4:4 + length], object_pairs_hook=object_with_unique_keys)
    parts = header.get("parts") if isinstance(header, dict) else None
    if not isinstance(parts, dict):
        raise ValueError("Site header has no parts table")
    return compressed, memoryview(packet)[start:], parts


def digest(payload):
    return sha256(payload).hexdigest()


def check_digest(payload, expected, label):
    if expected is not None and digest(payload) != expected:
        raise ValueError(f"{label} SHA-256 differs from the survey descriptor")


def read_grids(html, descriptor):
    if descriptor.get("format") != FORMAT:
        raise ValueError(f"Expected {FORMAT}")
    source = descriptor.get("source", {})
    check_digest(html, source.get("html_sha256"), "Input HTML")
    compressed, data, parts = read_packet(html)
    check_digest(compressed, source.get("site_gzip_sha256"), "Embedded gzip packet")
    maps = descriptor["maps"]
    if not isinstance(maps, dict) or not maps:
        raise ValueError("The descriptor must select at least one grid")
    world = descriptor["world_domain"]
    for axis in ("x_metres", "z_metres"):
        lo, hi = world[axis]
        if not all(type(n) in (int, float) and isfinite(n) for n in (lo, hi)) or not lo < hi:
            raise ValueError(f"Invalid world extent: {axis}")
    grids, spans = {}, []
    for name, grid in maps.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or grid["file"] != f"{name}.png":
            raise ValueError(f"Invalid grid name or output file: {name}")
        width, height = grid["size_px"]
        if any(type(n) is not int or n <= 0 for n in (width, height)):
            raise ValueError(f"Invalid grid dimensions: {name}")
        if grid.get("encoding") != "RGBA8_UNORM_LINEAR" or len(grid.get("channels", ())) != 4:
            raise ValueError(f"Expected four linear RGBA8 channels: {name}")
        if "metres_per_texel" in grid:
            step = grid["metres_per_texel"]
            x_min, x_max = world["x_metres"]
            z_min, z_max = world["z_metres"]
            if not (isclose(width * step, x_max - x_min) and isclose(height * step, z_max - z_min)):
                raise ValueError(f"Grid sampling does not match the world extent: {name}")
        section = parts.get(grid["part"])
        if not isinstance(section, list) or len(section) != 3:
            raise ValueError(f"Missing or invalid packet part: {name}")
        kind, offset, count = section
        if (kind != "Uint8Array" or type(offset) is not int or type(count) is not int or offset < 0
                or offset % 4 or count != width * height * 4 or offset + count > len(data)):
            raise ValueError(f"Invalid RGBA extent for packet part: {name}")
        end = offset + count
        if any(offset < hi and lo < end for lo, hi in spans):
            raise ValueError(f"Selected packet parts overlap: {name}")
        spans.append((offset, end))
        raw = bytes(data[offset:end])
        check_digest(raw, grid.get("rgba_sha256"), name + " RGBA")
        grids[name] = raw
    return grids, {"html_sha256": digest(html), "site_gzip_sha256": digest(compressed)}


def read_png(path, size):
    from PIL import Image

    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "RGBA" or image.size != tuple(size):
            raise ValueError(f"Expected a lossless RGBA PNG of size {size}: {path.name}")
        return image.tobytes()


def run(html, descriptor_path, destination, verify=False):
    descriptor = json.loads(descriptor_path.read_bytes(), object_pairs_hook=object_with_unique_keys)
    grids, input_hashes = read_grids(html.read_bytes(), descriptor)
    if verify:
        for name, raw in grids.items():
            grid = descriptor["maps"][name]
            path = destination / grid["file"]
            if read_png(path, grid["size_px"]) != raw:
                raise ValueError(f"PNG samples differ from the original packet: {path}")
    else:
        from PIL import Image

        destination = destination.resolve()
        if destination.exists():
            raise ValueError(f"Use a new output directory: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".survey-export-", dir=destination.parent) as directory:
            stage = Path(directory) / "verified"
            stage.mkdir()
            output = {}
            for name, raw in grids.items():
                grid = descriptor["maps"][name]
                path = stage / grid["file"]
                Image.frombytes("RGBA", tuple(grid["size_px"]), raw).save(path, optimize=True)
                if read_png(path, grid["size_px"]) != raw:
                    raise ValueError(f"PNG round trip changed data channels: {path.name}")
                output[name] = {**grid, "rgba_sha256": digest(raw), "png_sha256": digest(path.read_bytes())}
            manifest = {**descriptor, "source": {**descriptor.get("source", {}), **input_hashes}, "maps": output}
            (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            stage.rename(destination)
    for name, raw in grids.items():
        print(f"{name}: {len(raw)} RGBA bytes, sha256 {digest(raw)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("offline_html", type=Path)
    parser.add_argument("descriptor", type=Path, help="world-surveys/1 JSON describing the selected maps")
    parser.add_argument("directory", type=Path, help="new output directory or existing PNG directory for --verify")
    parser.add_argument("--verify", action="store_true", help="compare existing PNGs without writing")
    args = parser.parse_args(argv)
    try:
        run(args.offline_html, args.descriptor, args.directory, args.verify)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, EOFError, binascii.Error, zlib.error) as error:
        parser.exit(1, f"Survey export failed: {error}\n")


if __name__ == "__main__":
    main()
