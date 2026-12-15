"""Compose two local railway layers, updating only matching metadata entries."""
import hashlib
import json
import re

from . import GLB, MAN, RAIL
from .storage import freeze, inputs, load, need, railmap, read_table, resolve, save, sha, tiles


def prepare(run, roots):
    from .geometry import Art, Mesh, np
    from .structure import check_map, choose, match, missing, repair, safe_group, stock

    need(not run.exists(), "please choose a new run name")
    need(
        all(r.is_dir() and not run.resolve().is_relative_to(r) for r in roots),
        "invalid input or mixed destination",
    )
    roots = [r.resolve().as_posix() for r in roots]
    job = {"roots": roots, "inputs": inputs(roots), "files": []}
    art = Art(resolve(roots, GLB), roots)
    ref, err = stock(roots, art)
    job.update(original_triangles=len(art.tri), vertex_error_mm=err * 1000)
    original = railmap(resolve(roots, RAIL))
    wanted = [choose(art, detail) for detail in range(4)]
    data = load(resolve(roots, MAN))
    db = {t["key"]: t for t in data["tiles"]}
    for tile, d in tiles(roots).items():
        b = Mesh(resolve(roots, d[0]))
        ids, p = ref[tile]
        check_map(b, art, safe_group(original, b))
        for level, rel in d.items():
            path = resolve(roots, rel)
            m = b if level == 0 else Mesh(path)
            entry = dict(
                tile=tile,
                key=m.name,
                level=level,
                rel=rel,
                path=path.resolve().as_posix(),
                old_sha=sha(path),
                old_size=path.stat().st_size,
                old_tris=db[tile][f"lod{level}_tris"],
                surface_count=len(db[tile]["surfaces"]),
                vertex_hash=hashlib.sha256(m.vertex_data).hexdigest(),
                added=0,
                removed=0,
            )
            if level:
                out, g, info, old, new = repair(m, b, ids, p, art, wanted[level], original)
                if out:
                    dst = run / "stage" / rel
                    save(dst, out)
                    made = Mesh(dst)
                    check_map(made, art, g)
                    afters, extra = match(made, b, ids, p, art)
                    need(
                        set(new) == set(afters)
                        and not extra
                        and not missing(art, wanted[level], ids, p, afters),
                        "partial coverage " + m.name,
                    )
                    lo, sz = np.array(db[tile]["aabb"]).reshape(2, 3)
                    need(
                        ((made.v.min(0) >= lo - 0.0001) & (made.v.max(0) <= lo + sz + 0.0001)).all(),
                        "outside tile " + m.name,
                    )
                    need(m.name in original or (g < 0).all(), "new railroad map required")
                    entry.update(
                        info,
                        after_sha=sha(dst),
                        after_size=len(out),
                        new_vertex_hash=hashlib.sha256(made.vertex_data).hexdigest(),
                        groups=[np.flatnonzero(g == k).tolist() for k in range(8)],
                    )
                    print(
                        m.name,
                        "+",
                        info["added"],
                        "-",
                        info["removed"],
                        "faces, bytes %+d" % (len(out) - entry["old_size"]),
                    )
            job["files"].append(entry)
    freeze(job)
    save(run / "job.json", job)
    need(sum("after_sha" in row for row in job["files"]) == 15, "bridge stage coverage")
    print(
        "PASS source",
        len(art.tri),
        "triangles,",
        len(job["files"]),
        "files,",
        sum("after_sha" in j for j in job["files"]),
        "changed",
    )


def substitute(text, pattern, value):
    r, n = re.subn(pattern, lambda m: m[1] + str(value), text)
    need(n == 1, "metadata mismatch " + pattern)
    return r


def sidecars(run, job):
    roots = job["roots"]
    old = resolve(roots, MAN)
    rail = resolve(roots, RAIL)
    return edit_metadata(old.read_bytes(), rail.read_bytes(), job["files"], load(run / "hashes.json"))


def edit_metadata(manifest_bytes, rail_bytes, files, records):
    text, rt = manifest_bytes.decode("utf8"), rail_bytes.decode("utf8")
    manifest = json.loads(text)
    mapping = read_table(rt)
    need(len(records) == len(files), "missing native rows")
    db = {t["key"]: t for t in manifest["tiles"]}
    deltas = [0] * 4
    size = 0
    reported = []
    for item in files:
        key = item["key"]
        row = records[key]
        tile = item["tile"]
        level = item["level"]
        if key in mapping:
            need(
                mapping[key][:2] == [row["before"], row["n0"]],
                key + " stale input rail map, use corresponding input layer",
            )
        need(
            row["tris0"] == item["old_tris"]
            and row["tris1"] == row["tris0"] + item["added"] - item["removed"],
            key + " face count",
        )
        if "after_sha" not in item:
            continue
        size += item["after_size"] - item["old_size"]
        deltas[level] += item["added"] - item["removed"]
        field = f"lod{level}_tris"
        db[tile][field] = row["tris1"]
        pattern = r'\{[^{}]*"key"\s*:\s*"' + re.escape(tile) + r'"[^{}]*\}'
        (m,) = list(re.finditer(pattern, text))
        sub = substitute(m[0], rf'("{field}"\s*:\s*){row["tris0"]}\b', row["tris1"])
        text = text[: m.start()] + sub + text[m.end() :]
        if level == 0:
            need(db[tile]["bytes"] == item["old_size"], "expected L0 size for " + tile)
            db[tile]["bytes"] = item["after_size"]
            (m,) = list(re.finditer(pattern, text))
            sub = substitute(m[0], rf'("bytes"\s*:\s*){item["old_size"]}\b', item["after_size"])
            text = text[: m.start()] + sub + text[m.end() :]
        if key in mapping:
            need(
                row["n1"] == item["new_count"] and row["after"] != row["before"],
                "native vertex signature " + key,
            )
            mapping[key] = [row["after"], row["n1"], item["groups"]]
            pattern = r'(?ms)^(\s*"' + re.escape(key) + r'"\s*:\s*)\[.*?^\t\]\](?=,)'
            body = "[%d, %d, [\n" % (row["after"], row["n1"])
            for group in item["groups"]:
                raw = ", ".join(map(str, group))
                if len(group) > 18:
                    raw = (
                        "\n"
                        + "".join(
                            "\t\t\t" + ", ".join(map(str, group[i : i + 16])) + ",\n"
                            for i in range(0, len(group), 16)
                        )
                        + "\t\t"
                    )
                body += "\t\t[" + raw + "],\n"
            rt = substitute(rt, pattern, body + "\t]]")
            reported.append(dict(key=key, **row))
    for field, delta in [("total_bytes", size), ("total_triangles", deltas[0])] + [
        (f"static_lod{k}_triangles", n) for k, n in enumerate(deltas) if n
    ]:
        prev = manifest[field]
        manifest[field] += delta
        text = substitute(text, rf'("{field}"\s*:\s*){prev}\b', manifest[field])
    need(json.loads(text) == manifest, "manifest fields")
    need(read_table(rt) == mapping, "rail fields")
    sums = [sum(t[f"lod{j}_tris"] for t in manifest["tiles"]) for j in range(4)]
    need(
        sums == [manifest[f"static_lod{j}_triangles"] for j in range(4)]
        and all(x > y for x, y in zip(sums, sums[1:])),
        "L0..3 totals",
    )
    return (
        text.encode(),
        rt.encode(),
        dict(
            triangle_delta=deltas,
            bytes_delta=size,
            total_bytes=manifest["total_bytes"],
            rail_fingerprints=reported,
        ),
    )


def metadata(run):
    job = load(run / "job.json")
    freeze(job)
    manifest, rail, detail = sidecars(run, job)
    for key, data in ((MAN, manifest), (RAIL, rail)):
        if data != resolve(job["roots"], key).read_bytes():
            save(run / "stage" / key, data)
    save(run / "evidence/metadata.json", detail)
    print(
        "PASS metadata",
        detail["triangle_delta"],
        detail["bytes_delta"],
        "bytes,",
        len(detail["rail_fingerprints"]),
        "rail updates",
    )
    expected = ([12] * 4, 721, 29) if job.get("seats") else ([0, 0, 4425, 10270], 353203, 14)
    need((detail["triangle_delta"], detail["bytes_delta"], len(detail["rail_fingerprints"])) == expected,
         "unexpected change to counts or fingerprints")
    order = [row["rel"] for row in job["files"] if "after_sha" in row] + [MAN, RAIL]
    entries = []
    for key in order:
        f = run / "stage" / key
        entries.append(dict(path=key, before=job["inputs"][key], after=sha(f), bytes=f.stat().st_size))
    save(run / "install.json", entries)
