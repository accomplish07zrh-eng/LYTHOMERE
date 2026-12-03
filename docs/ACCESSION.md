# Accession · 入藏

The filesystem is the source of truth. The catalogue is a generated view, not a second hand-maintained taxonomy.

## A work

Place a work under `collection/<shelf>/<work>/`. Shelves may be nested without a prescribed depth; use lower-case, hyphenated names for paths. A work is any directory containing `asset.json`. Its sources, exports, previews and notes can live beside the manifest in whatever structure fits that work.

Copy [the manifest template](../templates/asset.json) and replace its example values. Required fields are `id`, `title`, `summary` and `files`. IDs must be globally unique, lower-case stable slugs, and independent of their shelf path. Do not change an ID just because a work moves. `files` is a mapping from arbitrary roles to paths relative to the work directory. Add new roles freely. Optional `tags`, `preview`, `rights`, `provenance` and other metadata may evolve with the work.

The [schema](../schemas/asset.schema.json) describes the interoperable core; additional fields are permitted. Unspecified rights do not grant permission to reuse a work. Record source, author and rights information before distributing third-party material.

## A new shelf

Create any new directory under `collection/`. A shelf can contain works or nested shelves. An optional `.collection.json` may supply a human-readable `title`, a short `description`, and additional metadata. Without it, the directory name becomes the display title. No registry edit, schema enum, README section, or code change is required.

The initial shelves are invitations rather than fixed boundaries. A work can be discovered by tags as well as its physical location. Empty shelves are omitted from the gallery until a work actually arrives.

## The catalogue

Run from the repository root:

```sh
python3 tools/catalog.py build
python3 tools/catalog.py check
```

The build discovers manifests recursively, validates their core fields and local file references, then writes `CATALOG.md` and `catalog.json` in deterministic order. The check compares the generated content without writing. Commit the generated files with the works. The JSON catalogue is intended for future preview sites, tools and clients.

The check does not render assets or verify their artistic quality, licensing truth or runtime compatibility. Preview and review the actual work separately. For large binaries, choose storage and distribution deliberately; do not commit generated caches or unlicensed source material.
