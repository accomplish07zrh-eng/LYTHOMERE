import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ENTRY = Path(__file__).resolve().parents[1] / "collection/characters/first-residents-r3"


class FirstResidentsTests(unittest.TestCase):
    def test_registered_coverage_and_checksums(self):
        record = json.loads((ENTRY / "register.json").read_bytes())
        characters = {entry["id"]: entry for entry in record["characters"]}
        self.assertEqual(len(characters), 13)
        variants = {key: entry["variantOf"] for key, entry in characters.items() if "variantOf" in entry}
        self.assertEqual(variants, {"wenxin-wheelchair": "wenxin"})
        runtime = record["runtime"]
        directions = set(runtime["directions"])
        base = len(set(runtime["baseActions"])) * len(directions)
        for entry in characters.values():
            extra = entry.get("additionalActions", {})
            for views in extra.values():
                self.assertTrue(set(views) <= directions)
                self.assertEqual(len(views), len(set(views)))
            self.assertEqual(entry["clips"], base + sum(map(len, extra.values())))
        for field, expected in (("clips", 327), ("frames", 7896), ("atlasPages", 414)):
            self.assertEqual(sum(p[field] for p in characters.values()), record["counts"][field])
            self.assertEqual(record["counts"][field], expected)

        archive = record["archive"]
        raw = (ENTRY / archive["checksumFile"]).read_bytes()
        sums = dict((name, sha) for sha, name in (line.split("  ") for line in raw.decode("ascii").splitlines()))
        self.assertEqual(set(sums), {*archive["partBytes"], archive["name"]})
        self.assertEqual(sums[archive["name"]], archive["sha256"])
        self.assertEqual(sum(archive["partBytes"].values()), archive["bytes"])
        notes = {a["name"]: a for a in record["release"]["textAttachments"]}
        self.assertEqual(len(archive["partBytes"]) + len(notes), record["release"]["attachmentCount"])
        self.assertEqual(notes["SHA256SUMS.txt"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(notes["SHA256SUMS.txt"]["bytes"], len(raw))

    def test_restore_order_and_failed_checksum(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            download = root / "download"
            download.mkdir()
            script = root / "restore.py"
            shutil.copyfile(ENTRY / "restore.py", script)
            name = "fixture.zip"
            parts = {name + f".{i:03d}": bytes([i, 0, 255, 13, 10]) for i in range(1, 5)}
            combined = b"".join(parts.values())
            checksums = "".join(hashlib.sha256(raw).hexdigest() + "  " + path + "\n"
                                for path, raw in {**parts, name: combined}.items())
            (root / "SHA256SUMS.txt").write_bytes(checksums.encode("ascii"))
            (download / "SHA256SUMS.txt").write_bytes(checksums.replace("\n", "\r\n").encode("ascii"))
            archive = {"name": name, "bytes": len(combined), "sha256": hashlib.sha256(combined).hexdigest(),
                       "partBytes": {path: len(raw) for path, raw in parts.items()}}
            (root / "register.json").write_text(json.dumps({"archive": archive}), encoding="utf-8")
            for path, raw in parts.items():
                (download / path).write_bytes(raw)
            output = download / name
            command = [sys.executable, "-B", str(script), str(download)]
            first = download / (name + ".001")
            first.write_bytes(parts[name + ".002"])
            bad = subprocess.run(command, capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"SHA-256 mismatch", bad.stderr)
            self.assertFalse(output.exists())
            first.write_bytes(parts[first.name])
            subprocess.run(command, capture_output=True, check=True)
            self.assertEqual(output.read_bytes(), combined)
