"""Resolve read-only inputs in application order and write a new layer exclusively."""
import hashlib
import json
from pathlib import Path
import re

from . import BRIDGE, GLB, LAYERS, MAN, RAIL, TILES


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def save(p, data):
    p.parent.mkdir(exist_ok=True, parents=True)
    if not isinstance(data, bytes):
        data = (json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n").encode("utf8")
    with p.open("xb") as stream:
        stream.write(data)


def resolve(roots, key):
    for root in reversed(roots):
        p = Path(root) / key
        if p.is_file():
            return p
    raise ValueError("missing " + key)


def railmap(p):
    return read_table(p.read_text("utf8"))


def read_table(text):
    return json.loads(re.sub(r",\s*([\]}])", r"\1", text.split("TABLE := ", 1)[1]))


def grade(text):
    # Read two numeric literals only. No input script is executed.
    (plane,) = re.findall(
        r"(?m)^static func rail_y\([^\n]+\n[ \t]+return +([-0-9.]+) *\+ *([-0-9.]+) *\* *x *$", text
    )
    return tuple(map(float, plane))


def tiles(roots):
    data = load(resolve(roots, MAN))
    out = {}
    for t in data["tiles"]:
        if t["key"] not in TILES:
            continue
        need(t["surfaces"][0] == "opaque", "material slot")
        out[t["key"]] = {n: "baked/" + Path(t[k]).name for n, k in enumerate(LAYERS) if t.get(k)}
    need(len(out) == len(TILES), "rail tile inventory")
    return out


def inputs(roots):
    paths = tiles(roots)
    files = [
        MAN,
        RAIL,
        GLB,
        BRIDGE,
        "town_layout.gd",
        "rail_survey.gd",
        "rail_transit.gd",
    ]
    files += sorted({v for rows in paths.values() for v in rows.values()})
    need(len(files) == 41, "unexpected number of railway batches")
    return {r: sha(resolve(roots, r)) for r in files}


def freeze(job):
    need(inputs(job["roots"]) == job["inputs"], "input drift, rebuild under a new run name")
