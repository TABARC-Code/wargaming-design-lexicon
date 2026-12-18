import csv
import io
import json
import unittest
from pathlib import Path

from build_dnd_crosswalk import ROOT, FOLDER, URL, build


class DndCrosswalkTests(unittest.TestCase):
    def test_generated_files_are_current(self):
        for name, content in build().items():
            self.assertEqual((FOLDER / name).read_bytes(), content.encode())

    def test_every_concept_has_a_published_anchor(self):
        entries = json.loads((FOLDER / "dnd-srd-5.2.1.json").read_text())
        rows = list(csv.DictReader(io.StringIO(build()["crosswalk.csv"])))
        with (ROOT / "data/terms.csv").open(newline="", encoding="utf-8-sig") as f:
            ids = {r["term_id"] for r in csv.DictReader(f)}
        self.assertEqual(len(entries), len({r["candidate_key"] for r in rows}))
        self.assertEqual(len(rows), len({(r["candidate_key"], r["wg_id"]) for r in rows}))
        for row in rows:
            self.assertIn(row["wg_id"], ids)
            self.assertTrue(row["source_url"].startswith(URL + "#page="))
            self.assertTrue(row["reason"])
        for entry in entries:
            self.assertEqual(1, sum(
                r["candidate_key"] == entry["key"] and r["association"] == "primary comparison"
                for r in rows
            ))


if __name__ == "__main__":
    unittest.main()
