from collections import Counter
from .geometry import Mesh, bounds, build_resource, np
from .storage import need, resolve, tiles

SLOT = {"iron": 14, "stone": 12, "ground": 13, "outsidewood": 10}


def oriented(points):
    """Match geometry by three float32 positions with cyclic winding preserved."""
    a, b, c = map(bytes, points)
    return min(a + b + c, b + c + a, c + a + b)


def triangles(m, art):
    # Resolve a shared rail endpoint by triangles. Two joints can use the same corner.
    candidates = np.flatnonzero(np.isin(m.slot[m.ix[:, 0]], [6, 7, 10, 12, 13, 14]))
    v = m.v[m.ix[candidates]].astype("d")
    dist, ids = art.ftree.query(v.mean(1), k=4, distance_upper_bound=0.0044, workers=1)
    answer = np.full(len(m.ix), -1, "i")
    err = 0.0
    for k in range(4):
        j = np.flatnonzero((answer[candidates] < 0) & np.isfinite(dist[:, k]))
        q = art.tri[ids[j, k]]
        # glTF CCW is emitted as Godot CW.
        delta = np.min(
            [np.linalg.norm(v[j] - np.roll(q[:, ::-1], i, axis=1), axis=2).max(1) for i in range(3)],
            axis=0,
        )
        ok = delta < 0.0044
        if ok.any():
            err = max(err, float(delta[ok].max()))
        answer[candidates[j[ok]]] = ids[j[ok], k]
    selected = np.flatnonzero(answer >= 0)
    owners = art.tri_owner[answer[selected]]
    expected = np.array([art.parts[t]["slot"] for t in owners])
    need(np.all(m.slot[m.ix[selected]] == expected[:, None]), "material " + m.name)
    return answer, err


def stock(roots, art):
    for part in art.parts:
        part["slot"] = (
            (7 if part["material"] == "iron" else 6)
            if part["kind"] in ("abutment", "rivet", "truss_base", "truss_side")
            else SLOT[part["material"]]
        )
    paths = tiles(roots)
    seen = Counter()
    out = {}
    worst = 0.0
    for tile, mapping in paths.items():
        base = Mesh(resolve(roots, mapping[0]))
        ids, error = triangles(base, art)
        worst = max(error, worst)
        selected = np.flatnonzero(ids >= 0)
        seen.update(ids[selected].tolist())
        out[tile] = (ids, selected)
    missing = set(range(len(art.tri))) - seen.keys()
    dups = [k for k in seen if seen[k] != 1]
    need(
        not missing and not dups,
        "GLB coverage "
        + str(
            (
                len(seen),
                len(art.tri),
                len(missing),
                len(dups),
                Counter(art.kind[art.tri_owner[sorted(missing)]].tolist()),
                list(missing)[:8],
                dups[:8],
            )
        ),
    )
    return out, worst


# Full-depth support, both sides of the estuary truss and all overhead assemblies.
CORE = {
    "slab",
    "stone_slab",
    "bed",
    "pier",
    "cap",
    "foot",
    "truss_side",
    "truss_base",
    "abutment",
    "wire",
    "arm",
    "mast",
    "stay",
}


def choose(art, level):
    # Long rail and girder strips keep their original profile. No need to resurrect
    # the internal butt caps or tiny fasteners in a distant view.
    owner = art.tri_owner
    kind = art.kind[owner]
    points = art.tri
    wanted = np.isin(kind, list(CORE))
    long = np.ptp(points[:, :, 0], axis=1) > 1.0
    wanted |= np.isin(kind, ["rail_head", "rail_web", "girder"]) & long
    # Use the continuous outer plate. Skip the rows of narrow flange and diagonal trim.
    # The rolling stock uses the L0 rail head. Only bring back sparse genuine ties below it.
    # Spacing is measured in arc length by the author, including across tile boundaries.
    ties = art.kinds["tie"]
    step = 3 if level == 3 else 2
    wanted |= np.isin(owner, ties[::step] + [ties[-1]] + art.anchors["tie"]) & (
        np.linalg.norm(np.ptp(points, axis=1), axis=1) > 1.0
    )
    if level == 3:
        # End the lowest detail run at its last complete support. The next tile
        # deliberately has no overhead-wire entry in the offset table.
        for name, keep in (("mast", 19), ("arm", 19), ("stay", 19), ("wire", 72)):
            wanted &= ~np.isin(owner, art.kinds[name][keep:])
    return wanted


def match(m, b, ids, selected, art):
    # Find the actual current LOD corner triples, preserving their winding.
    lookup = {oriented(b.v[b.ix[i]]): i for i in selected}
    need(len(lookup) == len(selected), "duplicate L0 triangle")
    pids = art.classify(m)
    owners = pids[m.ix]
    inside = (owners >= 0).all(1)
    need(not np.any((owners >= 0).any(1) & ~inside), "unexpected cross-model merge " + m.name)
    seen = {}
    stretched = []
    for i in np.flatnonzero(inside):
        j = lookup.get(oriented(m.v[m.ix[i]]))
        if j is None:
            kinds = set(art.kind[owners[i]])
            need(
                kinds in ({"wire"}, {"rail_head"}) and (m.slot[m.ix[i]] == 14).all(),
                "unknown simplified face " + m.name + str(kinds),
            )
            stretched.append(int(i))
            continue
        need(
            j not in seen and np.all(m.slot[m.ix[i]] == b.slot[b.ix[j, 0]]),
            "duplicate or unexpected slot " + m.name,
        )
        seen[j] = int(i)
    return seen, stretched


def safe_group(table, m):
    groups = table.get(m.name, [0, len(m.v), [[] for _ in range(8)]])
    need(groups[1] == len(m.v) and len(groups[2]) == 8, "incompatible rail table count " + m.name)
    g = np.full(len(m.v), -1, "i")
    for k, ids in enumerate(groups[2]):
        need(
            all(0 <= i < len(g) for i in ids) and len(ids) == len(set(ids)) and np.all(g[ids] == -1),
            "bad rail index",
        )
        g[ids] = k
    return g


def row_key(m, i):
    return (m.v[i].tobytes(), int(m.dirs[i]), m.attr[i].tobytes())


def check_map(m, art, groups):
    owner = art.classify(m)
    ty = art.kind[owner]
    need(
        np.array_equal(np.flatnonzero(ty == "wire"), np.flatnonzero((groups >= 1) & (groups <= 3))),
        m.name + " wire membership",
    )
    need(
        np.array_equal(np.flatnonzero(ty == "stay"), np.flatnonzero((groups == 0) | (groups == 7))),
        m.name + " stay membership",
    )
    need(
        (m.slot[(groups == 0) | (groups == 7) | ((groups >= 1) & (groups <= 3))] == 14).all(),
        "rail material",
    )
    h = art.height(m.v)
    for name, expect in [
        ("wire", np.where(h < 2.55, 1, np.where(h < 2.64, 2, 3))),
        ("stay", np.where(h < 2.4, 0, 7)),
    ]:
        need(np.all(expect[ty == name] == groups[ty == name]), m.name + " offset type " + name)


def counts(art, ids, indices):
    return dict(Counter(art.kind[art.tri_owner[ids[list(indices)]]].tolist())) if len(indices) else {}


def repair(m, b, ids, selected, art, wanted, table):
    matched, remove = match(m, b, ids, selected, art)
    old = safe_group(table, m)
    basegroup = safe_group(table, b)
    check_map(m, art, old)
    # Existing simplified ties with eight longitudinal faces still support the rails.
    add = missing(art, wanted, ids, selected, matched)
    if not add and not remove:
        return None, old, {}, list(matched), list(matched)
    remove_mask = np.zeros(len(m.ix), bool)
    remove_mask[remove] = True
    # The only replacements are long, simplified strips. Never leave doubled
    # triangles, and never change any unrelated original vertex or attribute.
    kept = m.ix[~remove_mask]
    orig = np.unique(m.ix[remove_mask])
    used = np.ones(len(m.v), bool)
    used[orig] = False
    used[kept] = True
    oldids = np.flatnonzero(used)
    remap = np.cumsum(used) - 1
    relevant = np.unique(m.ix[list(matched.values())])
    lookup = {row_key(m, i): remap[i] for i in relevant}
    extra = []
    rows = {}
    append = []
    for j in add:
        corners = []
        for i in b.ix[j]:
            if i not in rows:
                k = row_key(b, i)
                if k not in lookup:
                    lookup[k] = len(oldids) + len(extra)
                    extra.append(i)
                new = lookup[k]
                rows[i] = new
                if new < len(oldids):
                    need(old[oldids[new]] == basegroup[i], "conflicting clearance")
            corners.append(rows[i])
        append.append(corners)
    v, d, attr, group = [
        np.concatenate((a[oldids], z[extra]))
        for a, z in [(m.v, b.v), (m.dirs, b.dirs), (m.attr, b.attr), (old, basegroup)]
    ]
    ix = np.concatenate((remap[kept], np.asarray(append, dtype="i").reshape(-1, 3)))
    need(len(v) - len(np.unique(ix)) == len(m.v) - len(np.unique(m.ix)), "new orphan " + m.name)
    box = bounds(m.aabb, v)
    new = build_resource(m, v, d, attr, ix, box)
    info = dict(
        added=len(add),
        removed=len(remove),
        removed_vertices=int((~used).sum()),
        appended_vertices=len(extra),
        by_kind=counts(art, ids, add),
        removed_faces=remove,
        source_faces=[int(x) for x in add],
        box=list(box),
        old_count=len(m.v),
        new_count=len(v),
        old_indices=len(m.ix),
        new_indices=len(ix),
    )
    return new, group, info, list(matched), list(matched) + add


def missing(art, wanted, ids, selected, matched):
    return [j for j in selected if wanted[ids[j]] and j not in matched]
