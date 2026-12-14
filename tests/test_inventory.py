import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from lorelock.__main__ import inventory

class InventoryTests(unittest.TestCase):
    def test_manifest_and_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()
            (source / "a.txt").write_bytes(b"fictional sample")
            (source / "b.txt").write_bytes(b"fictional sample")
            out = root / "out"
            report = inventory(source, out)
            rows = [json.loads(line) for line in (out / "assets.jsonl").read_text().splitlines()]
            self.assertEqual(report["inventoried"], 2)
            self.assertEqual(report["bytes"], 32)
            self.assertEqual([r["path"] for r in rows], ["a.txt", "b.txt"])
            self.assertEqual(rows[0]["sha256"], hashlib.sha256(b"fictional sample").hexdigest())
            self.assertEqual(rows[0]["sha256"], rows[1]["sha256"])
            self.assertIsNone(report["narrative_coverage"])
    def test_output_inside_source_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)
            with self.assertRaises(ValueError):
                inventory(source, source / "out")
            self.assertFalse((source / "out").exists())
    def test_existing_output_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()
            output = root / "output"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                inventory(source, output)
