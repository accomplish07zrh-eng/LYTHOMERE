#!/usr/bin/env python3
"""Discover works and render a deterministic catalogue (stdlib only)."""
import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
HEADER = "# The collection · 馆藏\n\n> An evolving collection of quiet worlds.\n\n"
EMPTY = "The shelves are ready; the first works will arrive in their own time.\n\n"
FOOTER = "---\n\n[Return to LYTHOMERE](README.md) · [Accession guide](docs/ACCESSION.md)\n"


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected an object")
    return value


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def local_file(work, value):
    if not nonempty(value) or "\\" in value:
        raise ValueError(f"{work}: expected a relative POSIX file path")
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or not p.parts or ":" in value:
        raise ValueError(f"{work}: unsafe file path {value!r}")
    target = (work / p).resolve()
    if not target.is_relative_to(work.resolve()) or not target.is_file():
        raise ValueError(f"{work}: missing or outside file {value!r}")


def collect(root):
    collection = root / "collection"
    shelves = {}
    works = []
    seen = set()
    for path in sorted(collection.rglob(".collection.json")):
        rel = path.parent.relative_to(collection).as_posix()
        meta = read_object(path)
        for field in ("title", "description"):
            if field in meta and not nonempty(meta[field]):
                raise ValueError(f"{path}: invalid {field}")
        shelves[rel] = meta
    for path in sorted(collection.rglob("asset.json")):
        work = path.parent
        rel = work.relative_to(collection)
        if len(rel.parts) < 2 or any(not SLUG.fullmatch(p) for p in rel.parts):
            raise ValueError(f"{path}: expected collection/<shelf>/<work> with slug paths")
        if any((p / "asset.json").is_file() for p in work.parents if p != work and p.is_relative_to(collection)):
            raise ValueError(f"{path}: nested works are not supported")
        data = read_object(path)
        ident = data.get("id")
        if not nonempty(ident) or not SLUG.fullmatch(ident) or ident in seen:
            raise ValueError(f"{path}: missing, invalid or duplicate id {ident!r}")
        seen.add(ident)
        for field in ("title", "summary"):
            if not nonempty(data.get(field)):
                raise ValueError(f"{path}: invalid {field}")
        tags = data.get("tags", [])
        if not isinstance(tags, list) or any(not nonempty(t) for t in tags) or len(tags) != len(set(tags)):
            raise ValueError(f"{path}: tags must be unique nonempty strings")
        files = data.get("files")
        if not isinstance(files, dict) or not files:
            raise ValueError(f"{path}: files must be a nonempty role mapping")
        for role, value in files.items():
            if not nonempty(role):
                raise ValueError(f"{path}: invalid file role")
            local_file(work, value)
        if "preview" in data:
            local_file(work, data["preview"])
        for field in ("rights", "provenance"):
            if field in data and not isinstance(data[field], dict):
                raise ValueError(f"{path}: {field} must be an object")
        shelf = rel.parent.as_posix()
        for parent in rel.parents:
            if parent != PurePosixPath("."):
                shelves.setdefault(parent.as_posix(), {})
        works.append({"path": work.relative_to(root).as_posix(),
                      "collection": shelf, "manifest": data})
    works.sort(key=lambda w: (w["collection"], w["manifest"]["id"]))
    return {"version": 1,
            "collections": [{"path": k, "metadata": v} for k, v in sorted(shelves.items())],
            "works": works}


def safe_text(value):
    # Display metadata as text, not injected Markdown or HTML.
    value = " ".join(value.split())
    for char in ("\\", "[", "]", "*", "_", "\x60", "<", ">", "|", "#", "&", "!", "~"):
        value = value.replace(char, "\\" + char)
    return value


def link(path):
    return quote(path, safe="/-._~")


def render(data):
    parts = [HEADER]
    groups = {s["path"]: s["metadata"] for s in data["collections"]}
    current = None
    if not data["works"]:
        parts.append(EMPTY)
    for work in data["works"]:
        shelf, asset, path = work["collection"], work["manifest"], work["path"]
        if current != shelf:
            current = shelf
            titles = []
            for p in PurePosixPath(shelf).parts:
                prefix = "/".join(PurePosixPath(shelf).parts[:len(titles) + 1])
                titles.append(groups.get(prefix, {}).get("title", p.replace("-", " ").title()))
            parts.append("## " + safe_text(" / ".join(titles)) + "\n\n")
            if groups[shelf].get("description"):
                parts.append(safe_text(groups[shelf]["description"]) + "\n\n")
        parts.append("### [" + safe_text(asset["title"]) + "](" + link(path) + ")\n\n")
        parts.append(safe_text(asset["summary"]) + "\n\n")
        if asset.get("tags"):
            parts.append("*" + safe_text(" · ".join(asset["tags"])) + "*\n\n")
        if "preview" in asset:
            parts.append("[Preview](" + link(path + "/" + asset["preview"]) + ") · ")
        parts.append("[Manifest](" + link(path + "/asset.json") + ")\n\n")
    parts.append(FOOTER)
    return {"CATALOG.md": "".join(parts),
            "catalog.json": json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    try:
        outputs = render(collect(ROOT))
        stale = []
        for name, content in outputs.items():
            path = ROOT / name
            if args.command == "build":
                path.write_text(content, encoding="utf-8", newline="\n")
            elif not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                stale.append(name)
        if stale:
            raise ValueError("Stale catalogue: " + ", ".join(stale) + "; run build")
    except (ValueError, OSError) as exc:
        print(f"LYTHOMERE: {exc}", file=sys.stderr)
        return 1
    print(f"LYTHOMERE: catalogue {args.command} complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
