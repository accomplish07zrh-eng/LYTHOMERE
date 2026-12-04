import json
import tempfile
import unittest
from pathlib import Path
from tools.catalog import collect, render


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def add_work(self, shelf, name, **changes):
        work = self.root / "collection" / shelf / name
        work.mkdir(parents=True)
        (work / "source.js").write_text("// source", encoding="utf-8")
        asset = {"id": name, "title": "A work", "summary": "A study.",
                 "files": {"source": "source.js"}}
        asset.update(changes)
        (work / "asset.json").write_text(json.dumps(asset), encoding="utf-8")

    def test_unknown_nested_shelf_and_role(self):
        self.add_work("new-medium/sub-shelf", "first", files={"unexpected-role": "source.js"})
        data = collect(self.root)
        self.assertEqual(data["works"][0]["collection"], "new-medium/sub-shelf")
        self.assertEqual([s["path"] for s in data["collections"]], ["new-medium", "new-medium/sub-shelf"])
        self.assertIn("New Medium / Sub Shelf", render(data)["CATALOG.md"])
        self.assertEqual(render(data), render(collect(self.root)))

    def test_empty_shelf_hidden(self):
        shelf = self.root / "collection" / "empty"
        shelf.mkdir(parents=True)
        (shelf / ".collection.json").write_text('{"title":"Empty shelf"}', encoding="utf-8")
        self.assertNotIn("Empty shelf", render(collect(self.root))["CATALOG.md"])

    def test_duplicate_id(self):
        self.add_work("a", "first")
        self.add_work("b", "first")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            collect(self.root)

    def test_missing_file(self):
        self.add_work("a", "first", files={"source": "missing.js"})
        with self.assertRaisesRegex(ValueError, "missing"):
            collect(self.root)

    def test_path_escape(self):
        self.add_work("a", "first", files={"source": "../source.js"})
        with self.assertRaisesRegex(ValueError, "unsafe"):
            collect(self.root)


if __name__ == "__main__":
    unittest.main()
