"""Raise the cap tops and add a small shoe from same-batch iron, after the bridge pass."""
import hashlib

from . import GLB, MAN, RAIL
from .geometry import Art, Mesh, build_resource, np
from .storage import freeze, inputs, load, need, railmap, resolve, save, sha, tiles
from .structure import check_map, match, safe_group, stock


def shoe(art, base, ids, sel):
    # Shrink a rigid, horizontal iron cuboid about its centre without rotating
    # it. The face normals and tangents are axial, so the packed frames survive.
    # Zero-based ordinals after sorting disconnected components by their longitudinal centre.
    need(len(art.kinds["slab"]) == 90 and len(art.kinds["mast"]) == 21, "changed donor inventory")
    donor = art.kinds["slab"][53]
    mast = art.kinds["mast"][13]
    owners = art.tri_owner[ids[sel]]
    src = base.ix[sel[owners == donor]]
    v, ix = np.unique(src.ravel(), return_inverse=True)
    ix = ix.reshape(-1, 3)
    need(len(v) == 24 and len(ix) == 12 and (base.slot[v] == 14).all(), "shoe donor")
    pole = np.unique(base.v[base.ix[sel[owners == mast]]].reshape(-1, 3), axis=0).astype("d")
    need(len(pole) == 14, "pole")
    bottom = pole[pole[:, 1] < np.median(pole[:, 1])]
    need(len(bottom) == 7, "pole ring")
    centre = bottom.mean(0)
    centre[1] -= 0.008
    q = base.v[v].astype("d")
    p = ((q - q.mean(0)) * [0.087, 0.12, 0.087] + centre).astype("<f")
    return p, base.dirs[v], base.attr[v], ix


def roles(art, b, ids, sel, m):
    matchset, extra = match(m, b, ids, sel, art)
    need(not extra, m.name + " run the primary pass first")
    which = np.asarray(list(matchset.values()), int)
    parts = art.tri_owner[ids[list(matchset)]]
    is_cap = art.kind[parts] == "cap"
    caps = np.unique(parts[is_cap])
    top = []
    for cap in caps:
        block = m.ix[which[parts == cap]]
        indices = np.unique(block)
        need(len(block) == 12 and len(indices) == 24, "uncapped component")
        upper = indices[m.v[indices, 1] > art.parts[cap]["c"][1]]
        need(len(upper) == 12 and np.all(m.slot[upper] == 12), "cap material")
        top.extend(upper)
    top = np.array(sorted(top), int)
    need(
        not np.isin(m.ix[np.setdiff1d(np.arange(len(m.ix)), which[is_cap])], top).any(),
        "cap shared outside",
    )
    return which, parts, top, len(caps)


def prepare_seats(run, base):
    need(
        base and not run.exists() and (base / "install.json").is_file(),
        "provide a verified primary run and new name",
    )
    source = load(base / "job.json")
    need(not source.get("seats"), "already seated")
    roots = source["roots"] + [(base / "stage").as_posix()]
    job = dict(
        seats=True,
        base=base.name,
        roots=roots,
        inputs=inputs(roots),
        files=[],
    )
    art = Art(resolve(roots, GLB), roots)
    ref, _ = stock(roots, art)
    rail = railmap(resolve(roots, RAIL))
    db = {t["key"]: t for t in load(resolve(roots, MAN))["tiles"]}
    for tile, d in tiles(roots).items():
        b = Mesh(resolve(roots, d[0]))
        ids, sel = ref[tile]
        pad = shoe(art, b, ids, sel) if tile == "tile_0_-1" else None
        for level, rel in d.items():
            path = resolve(roots, rel)
            m = b if level == 0 else Mesh(path)
            g = safe_group(rail, m)
            check_map(m, art, g)
            which, parts, top, num = roles(art, b, ids, sel, m)
            row = dict(
                key=m.name,
                tile=tile,
                rel=rel,
                level=level,
                old_size=path.stat().st_size,
                old_sha=sha(path),
                path=path.as_posix(),
                old_tris=db[tile][f"lod{level}_tris"],
                vertex_hash=hashlib.sha256(m.vertex_data).hexdigest(),
                added=0,
                removed=0,
                caps=num,
            )
            if len(top) or pad:
                need(np.all(g[top] == -1), "clearance vertex at cap")
                v = m.v.copy()
                v[top, 1] += 0.012
                dirs, attr, ix = m.dirs, m.attr, m.ix
                if pad:
                    v, dirs, attr, ix = [
                        np.concatenate((orig, new))
                        for orig, new in zip([v, dirs, attr, ix], [*pad[:3], pad[3] + len(m.v)])
                    ]
                    row["added"] = len(pad[3])
                raw = build_resource(m, v, dirs, attr, ix, m.aabb)
                dst = run / "stage" / rel
                save(dst, raw)
                z = Mesh(dst)
                row.update(
                    after_sha=sha(dst),
                    after_size=len(raw),
                    new_vertex_hash=hashlib.sha256(z.vertex_data).hexdigest(),
                    old_count=len(m.v),
                    new_count=len(z.v),
                    new_indices=len(z.ix),
                    groups=rail[m.name][2] if m.name in rail else [[] for _ in range(8)],
                )
            job["files"].append(row)
    need(sum("after_sha" in row for row in job["files"]) == 30, "seating coverage")
    need(sum(row["caps"] for row in job["files"] if row["level"] == 0) == 27, "cap inventory")
    freeze(job)
    save(run / "job.json", job)
    print(
        "PASS isolated seating layer",
        sum("after_sha" in row for row in job["files"]),
        "affected resources",
    )
