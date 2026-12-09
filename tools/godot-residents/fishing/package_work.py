"""Package and verify the frozen resident fishing/farm clips without rebaking."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import re
from struct import unpack_from
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
CATALOGUE = HERE.parents[2]
ACTIONS = {
    "fishing-cast": 16, "fishing-wait": 20, "fishing-reel": 16,
    "farm-till": 12, "farm-sow": 14, "farm-water": 16, "farm-harvest": 14,
}
DIRECTIONS = dict(zip(
    ("front", "front-right", "right", "back-right", "back", "back-left", "left", "front-left"),
    (0, 45, 90, 135, 180, -135, -90, -45), strict=True,
))
ARCHIVE_LIMIT = 2 * 1024**3
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_member(archive, name, data):
    # Fix ZIP timestamps and modes so copying the frozen source tree can reproduce the ZIP.
    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    archive.writestr(info, data, compress_type=ZIP_STORED)


def copy_png(archive, release, name, size, animation=None):
    raw = (release / name).read_bytes()
    require(len(raw) >= 33 and raw[:16] == PNG_MAGIC + b"\x00\x00\x00\rIHDR"
            and unpack_from(">II", raw, 16) == tuple(size) and raw[24:26] == b"\x08\x06",
            f"Invalid RGBA PNG or dimensions: {name}")
    offset = 33
    while offset + 12 <= len(raw):
        length, tag = unpack_from(">I4s", raw, offset)
        end = offset + length + 12
        require(end <= len(raw), f"Truncated PNG chunk: {name}")
        if tag == b"acTL":
            require(animation is not None and length == 8
                    and unpack_from(">II", raw, offset + 8) == animation,
                    f"APNG frame count or loop disagrees: {name}")
            break
        if tag == b"IDAT":
            require(animation is None, f"Missing animation control in {name}")
            break
        offset = end
    else:
        raise ValueError(f"Missing image data: {name}")
    write_member(archive, name, raw)


def add_clip(archive, release, actor, action, direction):
    leaf = f"{actor}/{action}/{direction}"
    sequence_dir, clip_dir = f"sequences/{leaf}", f"runtime/clips/{leaf}"
    sequence_path, clip_path = f"{sequence_dir}/sequence.json", f"{clip_dir}/clip.json"
    sequence_raw, clip_raw = (release / sequence_path).read_bytes(), (release / clip_path).read_bytes()
    seq, clip = json.loads(sequence_raw), json.loads(clip_raw)
    count = ACTIONS[action]
    for document in (seq, clip):
        identity = tuple(document[key] for key in ("character_id", "action", "direction"))
        require(identity == (actor, action, direction) and document["yaw_degrees"] == DIRECTIONS[direction]
                and len(document["frames"]) == count, f"Clip identity, angle or coverage disagrees: {leaf}")
    require(seq["format"] == "lythomere.fishing-sequence/1"
            and (clip["format"], clip["version"]) == ("lythomere.godot-resident-clip", 1),
            f"Unexpected metadata formats: {leaf}")
    require(all(seq[key] == clip[key] for key in ("loop", "duration_ms", "projection_degrees", "events"))
            and seq["loop"] == (action == "fishing-wait") and clip["in_place"],
            f"Playback metadata disagrees: {leaf}")
    for key in ("canvas", "pivot", "pixels_per_metre"):
        values = seq[key] if isinstance(seq[key], list) else [seq[key]]
        runtime = clip[key] if isinstance(clip[key], list) else [clip[key]]
        require([value / 2 for value in values] == runtime, f"Registration disagrees in {key}: {leaf}")
    holds = [frame["duration_ms"] for frame in seq["frames"]]
    require(all(type(ms) is int and ms > 0 for ms in holds) and sum(holds) == seq["duration_ms"]
            and holds == [frame["duration_ms"] for frame in clip["frames"]], f"Frame timing disagrees: {leaf}")

    write_member(archive, sequence_path, sequence_raw)
    frame_paths = []
    for i, frame in enumerate(seq["frames"]):
        name = f"frames/{i:03d}.png"
        require(frame["file"] == name, f"Unexpected PNG member in {leaf}: {frame['file']}")
        path = f"{sequence_dir}/{name}"
        copy_png(archive, release, path, seq["canvas"])
        frame_paths.append(path)
    sheet = seq["sheet"]
    require(sheet["file"] == "sheet.png" and seq["preview"] == "preview.png"
            and sheet["columns"] == 4 and sheet["rows"] == (count + 3) // 4,
            f"Unexpected preview or sheet layout: {leaf}")
    sheet_path, preview_path = f"{sequence_dir}/sheet.png", f"{sequence_dir}/preview.png"
    cell_w, cell_h = sheet["cell_size"]
    copy_png(archive, release, sheet_path, (cell_w * sheet["columns"], cell_h * sheet["rows"]))
    copy_png(archive, release, preview_path, sheet["cell_size"], (count, 0 if seq["loop"] else 1))

    write_member(archive, clip_path, clip_raw)
    atlas_paths = []
    for atlas in clip["atlases"]:
        name = atlas["file"]
        require(re.fullmatch(r"atlas-[A-Za-z0-9_-]+\.webp", name), f"Invalid atlas path in {leaf}: {name}")
        path = f"{clip_dir}/{name}"
        require(path not in atlas_paths, f"Repeated atlas path: {path}")
        raw = (release / path).read_bytes()
        require(raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and len(raw) == atlas["bytes"]
                and sha256(raw).hexdigest() == atlas["sha256"], f"Atlas bytes disagree: {path}")
        write_member(archive, path, raw)
        atlas_paths.append(path)
    cw, ch = clip["canvas"]
    for frame in clip["frames"]:
        page = frame["page"]
        require(type(page) is int and 0 <= page < len(atlas_paths), f"Missing frame atlas in {leaf}")
        aw, ah = clip["atlases"][page]["size"]
        x, y, w, h = frame["rect"]
        ox, oy = frame["offset"]
        require(min(x, y, ox, oy) >= 0 and min(w, h) > 0 and x+w <= aw and y+h <= ah
                and ox+w <= cw and oy+h <= ch, f"Frame rectangle outside its atlas or canvas: {leaf}")
    return {"sequence": sequence_path, "clip": clip_path, "sheet": sheet_path,
            "preview": preview_path, "frames": frame_paths, "atlases": atlas_paths}


def readme(actor, name, anchor, rights):
    origin = (
        "文心手动轮椅造型沿用文心的原设来源与权利记录。" if actor == "wenxin-wheelchair" else
        "鲸鱼娘的既有馆藏有项目指定的归档记录。本批新动作的独立公开分发权待核实。" if actor == "whale-maid" else
        "角色原设来自项目方提供的初来者 R3 底稿。"
    )
    return f"""# {name} · 钓鱼与农事

角色 ID 为 `{actor}`。本包共 56 段动作，覆盖抛竿、等鱼、收竿、翻土、播种、浇水和采收。八向顺序为正面 `front`、右前 `front-right`、右侧 `right`、右后 `back-right`、背面 `back`、左后 `back-left`、左侧 `left`、左前 `front-left`。

- `index.json` 列出动作、方向及对应文件。所有文件路径均以 ZIP 根为起点。
- `sequences/{actor}/<动作>/<方向>/` 内有全注册画布 `frames/*.png`、四列等格 `sheet.png`、APNG `preview.png` 及 `sequence.json`。切图从左到右、从上到下排列，格子和 APNG 共用一个裁切窗口，放回原画布时使用 `sheet.offset`。
- `runtime/index.json` 是 Godot 索引，路径从 `runtime/` 起算。`runtime/clips/{actor}/<动作>/<方向>/` 内的 `clip.json` 与同目录 WebP 图集页配套使用。每帧按 `page` 和 `rect` 取图，以 `offset - pivot` 对齐画面原点。读取 `duration_ms` 播放，等鱼动作循环。
- 注册点 `pivot` 为正立造型的脚底或轮椅造型的轮底位置，单位为像素，从画布左上角向右、向下计。PNG 全画布和 Godot 图集使用各自的 `canvas`、`pivot` 与 `pixels_per_metre`，后者采用一半像素尺度。
- `{anchor}` 是原画肩、肘、握点的制作记录。重新绘制可在璃境仓库用 `tools/godot-residents/fishing/bake.py` 查到所需的 R3 母版和对应 Godot 工程参数，同目录有 `painting.py`、`performance.py`、`tackle.py`、`fieldwork.py`、`field_props.py` 和 `field_effects.py`。

## 来源与授权

本包供项目维护者交接、审阅与归档。{origin}权利登记为 `{rights}`，来源见璃境馆藏 `collection/characters/first-residents-r3/`。公开发行、商业使用或再许可前，须向相应权利人确认第三方原设、立绘或模型衍生素材及最终帧的许可和署名范围。角色名称与相关品牌仅用于识别。
"""


def verify_zip(path):
    with ZipFile(path) as archive:
        index = json.loads(archive.read("index.json"))
        runtime_path = index["runtime_index"]
        runtime = json.loads(archive.read(runtime_path))
        actor = index["actor_id"]
        runtime_root = PurePosixPath(runtime_path).parent
        runtime_clips = runtime["characters"][actor]["clips"]
        expected = {"README.md", "index.json", runtime_path, index["anchors"]}
        for action, directions in index["clips"].items():
            for direction, row in directions.items():
                seq_path = PurePosixPath(row["sequence"])
                clip_path = PurePosixPath(row["clip"])
                seq, clip = json.loads(archive.read(str(seq_path))), json.loads(archive.read(str(clip_path)))
                require(clip_path == runtime_root / runtime_clips[action][direction],
                        f"Broken runtime index in {path.name}: {clip_path}")
                require(row["sheet"] == str(seq_path.parent / seq["sheet"]["file"])
                        and row["preview"] == str(seq_path.parent / seq["preview"])
                        and row["frames"] == [str(seq_path.parent / frame["file"]) for frame in seq["frames"]]
                        and row["atlases"] == [str(clip_path.parent / atlas["file"]) for atlas in clip["atlases"]],
                        f"Broken dependency index in {path.name}: {seq_path}")
                expected.update((str(seq_path), str(clip_path), row["sheet"], row["preview"],
                                 *row["frames"], *row["atlases"]))
        files = archive.infolist()
        actual = {entry.filename for entry in files}
        require(actual == expected and len(actual) == len(files),
                f"Missing, extra or duplicate paths in {path.name}: missing={expected-actual}, extra={actual-expected}")
        require(all(item.compress_type == ZIP_STORED for item in files), f"Unexpected ZIP method in {path.name}")
        bad_member = archive.testzip()
        require(bad_member is None, f"ZIP CRC failure in {path.name}: {bad_member}")
        return len(files)


def package_actor(release, stage, record, rights_record):
    actor, name = record["id"], record["name"]
    anchor = f"source/anchors/{actor}.json"
    anchor_raw = (HERE / "anchors" / f"{actor}.json").read_bytes()
    require(json.loads(anchor_raw).keys() == DIRECTIONS.keys(), f"Incomplete original anchors for {actor}")
    rights = rights_record["rightsStatus"]
    runtime_path = "runtime/index.json"
    path = stage / f"{actor}.zip"
    clips = {}
    with ZipFile(path, "x", allowZip64=False) as archive:
        write_member(archive, "README.md", readme(actor, name, anchor, rights).encode("utf-8"))
        write_member(archive, anchor, anchor_raw)
        for action in ACTIONS:
            clips[action] = {direction: add_clip(archive, release, actor, action, direction)
                             for direction in DIRECTIONS}
        index = {
            "format": "lythomere.resident-work-portable", "version": 1,
            "actor_id": actor, "name": name, "direction_order": list(DIRECTIONS),
            "runtime_index": runtime_path, "anchors": anchor,
            "provenance": {
                "edition": "first-residents-r3", "source_actor_id": rights_record["id"],
                "source_sheet_sha256": rights_record["sourceSheetSha256"],
                "master_record_sha256": rights_record["masterRecordSha256"],
                "rights_status": rights, "distribution": "local-only",
            },
            "clips": clips,
        }
        # This isolated runtime has an independently selectable character, even for the seated variant.
        runtime_index = {
            "format": "lythomere.godot-resident-runtime", "version": 1,
            "distribution": "local-only", "direction_order": list(DIRECTIONS),
            "characters": {actor: {"name": name, "clips": {
                action: {direction: PurePosixPath(row["clip"]).relative_to("runtime").as_posix()
                         for direction, row in directions.items()}
                for action, directions in clips.items()
            }}},
        }
        write_member(archive, "index.json", json_bytes(index))
        write_member(archive, runtime_path, json_bytes(runtime_index))
    size = path.stat().st_size
    require(size < ARCHIVE_LIMIT, f"{path.name} reaches the 2 GiB limit")
    entries = verify_zip(path)
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    rows = [row for directions in clips.values() for row in directions.values()]
    stats = {"actor_id": actor, "file": path.name, "sha256": digest, "bytes": size, "entries": entries,
             "clips": len(rows), "frames": sum(len(row["frames"]) for row in rows),
             "atlas_pages": sum(len(row["atlases"]) for row in rows)}
    print(f"{path.name}: {stats['clips']} clips, {entries} entries, {size} bytes, CRC OK", flush=True)
    return stats


def package(release, output, workers):
    require(not output.exists(), f"Choose a new output directory: {output}")
    register = CATALOGUE / "collection" / "characters" / "first-residents-r3" / "register.json"
    records = {record["id"]: record for record in json.loads(register.read_bytes())["characters"]}
    require(len(records) == 13, "Expected all 13 actor records")
    for source in (release / "sequences", release / "runtime" / "clips"):
        require({child.name for child in source.iterdir() if child.is_dir()} == records.keys(),
                f"Actor directories disagree with the roster: {source}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".resident-work-", dir=output.parent) as temporary:
        stage = Path(temporary) / "packages"
        stage.mkdir()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            jobs = [pool.submit(package_actor, release, stage, record, records[record.get("variantOf", actor)])
                    for actor, record in sorted(records.items())]
            archives = [job.result() for job in jobs]
        totals = {key: sum(row[key] for row in archives)
                  for key in ("clips", "frames", "atlas_pages", "bytes", "entries")}
        (stage / "archives.json").write_bytes(json_bytes({
            "format": "lythomere.resident-work-archives", "version": 1, "release": release.name,
            "compression": "ZIP_STORED", "actions": list(ACTIONS), "directions": list(DIRECTIONS),
            "archive_count": len(archives), "totals": totals, "archives": archives,
        }))
        checksums = "".join(f"{row['sha256']}  {row['file']}\n" for row in archives)
        (stage / "SHA256SUMS.txt").write_bytes(checksums.encode("ascii"))
        require(not output.exists(), f"Output directory appeared during packaging: {output}")
        stage.rename(output)
    print(f"{len(archives)} archives, {totals['clips']} clips, {totals['frames']} frames -> {output}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="Frozen directory containing sequences and runtime")
    parser.add_argument("--output", type=Path, help="New output directory (default: <release>/packages)")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    args = parser.parse_args()
    release = args.release.resolve()
    output = (args.output or release / "packages").resolve()
    try:
        package(release, output, args.workers)
    except (KeyError, OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
