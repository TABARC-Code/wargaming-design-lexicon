import csv
import io
import json
import unittest

from build_cleric_domains import build, EXPECTED, FOLDER


class ClericDomainTests(unittest.TestCase):
    def test_all_domains_are_linked(self):
        rows = list(csv.DictReader(io.StringIO(build()["crosswalk.csv"])))
        self.assertEqual({r["dnd_concept"].removesuffix(" Domain") for r in rows}, EXPECTED)
        self.assertEqual(len(rows), len({(r["dnd_concept"], r["wg_id"]) for r in rows}))
        self.assertTrue(all(r["source_label"] and r["reason"] for r in rows))

    def test_generated_files_match(self):
        for name, content in build().items():
            self.assertEqual((FOLDER / name).read_bytes(), content.encode())


if __name__ == "__main__":
    unittest.main()
