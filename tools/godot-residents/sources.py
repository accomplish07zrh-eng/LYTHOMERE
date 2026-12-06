"""Read the release register and the older unpacked delivery register."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
from re import fullmatch
from zipfile import ZipFile

from motion_io import local_file, read_json, require


DIRECTIONS = ("front", "front-right", "right", "back-right", "back", "back-left", "left", "front-left")
ANGLES = dict(zip(DIRECTIONS, (0, 45, 90, 135, 180, -135, -90, -45), strict=True))
ACTIONS = ("idle", "walk", "run")


@dataclass(frozen=True)
class ClipInput:
    character: str
    action: str
    direction: str
    path: Path
    member: str = ""
    registered: dict = field(default_factory=dict)
    reviewed: dict | None = None
    comparison: Path | None = None
    sequence: Path | None = None
    archive_name: str | None = None
    loose_sequence: Path | None = None

    @property
    def label(self):
        return f"{self.character}/{self.action}/{self.direction}"


@contextmanager
def access(clip):
    if clip.member:
        with ZipFile(clip.path) as archive:
            yield lambda name: archive.read(str(PurePosixPath(clip.member) / name))
    else:
        yield lambda name: local_file(clip.path, name).read_bytes()


def json_bytes(data):
    return json.loads(data.decode("utf-8-sig"))


def sha_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def catalog_choices(registry, wanted):
    require(not (set(wanted) - registry.keys()), f"Unknown characters: {sorted(set(wanted) - registry.keys())}")
    return {character: registry[character] for character in sorted(wanted or registry)}


def clip_locations(character, entry):
    require(fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", character), f"Invalid character ID: {character}")
    for action in (*ACTIONS, *sorted(entry["clips"].keys() - set(ACTIONS))):
        require(fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", action), f"Invalid action ID: {action}")
        directions = entry["clips"][action]
        require(directions.keys() <= ANGLES.keys(), f"Unknown directions for {character}/{action}")
        if action in ACTIONS:
            require(directions.keys() == ANGLES.keys(), f"Incomplete directions for {character}/{action}")
        for direction in DIRECTIONS:
            if direction in directions:
                yield action, direction, directions[direction]


def release_inputs(root, delivery, wanted, check_sequences):
    registry = catalog_choices(read_json(root / "game/characters.json")["characters"], wanted)
    source_registry = read_json(root / "game/sources.json")
    delivery_registry = read_json(delivery / "characters.json")["characters"] if delivery else {}
    collection = read_json(root / "collection.json")
    archive_hashes = {entry["archive"]: entry["sha256"] for entry in collection["archives"]}
    wheel_sha = (root / "special/SHA256SUMS.txt").read_text(encoding="utf-8").split()[0]
    archive_hashes["special/wenxin-wheelchair.zip"] = wheel_sha
    source_designs = {entry["id"]: entry for entry in read_json(root / "production/reference-sources.json")}
    reviewed = {entry["baseDirectory"]: entry for entry in read_json(root / "motion-index.json")["entries"]}
    paths, provenance, jobs = {}, {}, []
    for character, entry in registry.items():
        base_character = "wenxin" if character == "wenxin-wheelchair" else character
        declaration = collection["characters"][base_character]
        record = {"name": declaration["name"], "source_rights": declaration["rights"],
                  "reference": source_designs[base_character], "distribution": "local-only", "archives": []}
        if character == "wenxin-wheelchair":
            record.update(name="文心一言 · 手动轮椅", variant_of="wenxin", review="special/coverage.json")
        elif character == "whale-maid":
            record["review"] = "evidence/wave/playback.json"
        provenance[character] = record
        for action, direction, relative_clip in clip_locations(character, entry):
            folder = str(PurePosixPath("delivery") / PurePosixPath(relative_clip).parent)
            expected = reviewed[folder]
            require((expected["id"], expected["action"], expected["direction"]) == (character, action, direction),
                    f"Release index identity mismatch: {folder}")
            base = {"character": character, "action": action, "direction": direction,
                    "registered": entry, "reviewed": expected}
            matching = delivery_registry.get(character, {}).get("clips", {}).get(action, {}).get(direction)
            if matching is not None:
                base["comparison"] = local_file(delivery, matching).parent
            archive_name = expected.get("runtimeArchive")
            if archive_name:
                require(archive_name in source_registry[character], f"Archive disagrees with the game source index: {folder}")
                sequence_name = expected.get("sequenceArchive")
                sequence = None
                for name in (archive_name, sequence_name) if check_sequences and sequence_name != archive_name else (archive_name,):
                    if name is None:
                        continue
                    if name not in paths:
                        path = local_file(root, name)
                        digest = sha_file(path)
                        require(digest == archive_hashes[name], f"Release SHA-256 mismatch: {name}")
                        paths[name] = path
                        record["archives"].append({"file": name, "sha256": digest})
                if check_sequences and sequence_name:
                    sequence = paths[sequence_name]
                jobs.append(ClipInput(path=paths[archive_name], member=folder, archive_name=archive_name,
                                      sequence=sequence, **base))
            else:
                jobs.append(ClipInput(path=local_file(root, folder), **base))
    if not wanted:
        require(len(jobs) == len(reviewed), "The game and motion indexes list different clips")
    references = ["local-catalogue/RIGHTS.md", "review/art-notes.md", "production/reference-sources.json",
                  "game/sources.json", "motion-index.json", "special/coverage.json", "evidence/wave/playback.json"]
    fingerprint = {name: sha_file(root / name) for name in references}
    wave = next((j for j in jobs if j.character == "whale-maid" and j.action == "wave"), None)
    if wave is not None:
        evidence = read_json(root / "evidence/wave/playback.json")
        require(not wave.member and sha_file(wave.path / "clip.json") == evidence["candidateClipSHA256"],
                "The whale wave differs from the reviewed capture")
    return jobs, provenance, {"kind": "first-residents-release", "records_sha256": fingerprint}


def delivery_inputs(root, wanted, index=None, loose_sequences=False):
    index = index or root / "characters.json"
    registry = catalog_choices(read_json(index)["characters"], wanted)
    jobs, provenance = [], {}
    for character, entry in registry.items():
        for action, direction, relative_clip in clip_locations(character, entry):
            folder = local_file(root, relative_clip).parent
            sequence = folder / "frames" if loose_sequences else None
            if sequence is not None:
                require(sequence.is_dir(), f"Missing source PNG directory for {character}/{action}/{direction}")
            jobs.append(ClipInput(character, action, direction, folder, registered=entry, loose_sequence=sequence))
        provenance[character] = {"name": character, "distribution": "local-only"}
    return jobs, provenance, {"kind": "unpacked-delivery", "index_sha256": sha_file(index)}
