#!/usr/bin/env python3
"""Build the D&D research crosswalk without altering published WG records."""
import argparse
import csv
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "research/r376"
URL = "https://media.dndbeyond.com/compendium-images/srd/5.2/SRD_CC_v5.2.1.pdf"
ATTRIBUTION = (
    "This work includes material from the System Reference Document 5.2.1 "
    "(“SRD 5.2.1”) by Wizards of the Coast LLC, available at "
    "https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under "
    "Creative Commons Attribution 4.0 International License, available at "
    "https://creativecommons.org/licenses/by/4.0/legalcode."
)


def build():
    with (ROOT / "data/terms.csv").open(encoding="utf-8-sig", newline="") as f:
        terms = {r["term_id"]: r for r in csv.DictReader(f)}
    entries = json.loads((FOLDER / "dnd-srd-5.2.1.json").read_text())
    extra = json.loads((FOLDER / "associations.json").read_text())
    assert len({r["key"] for r in entries}) == len(entries)
    assert len({r["title"].casefold() for r in entries}) == len(entries)
    assert set(extra) <= {r["title"] for r in entries}
    notes = json.loads((FOLDER / "comparison-notes.json").read_text())
    groups = {}
    rows = []
    for r in entries:
        assert re.fullmatch(r"DND-R376-\d{3}", r["key"]), r
        assert re.fullmatch(r"[\d,–]+", r["pages"]), r
        assert r["definition"].strip(), r
        primary = r["anchor"]
        links = [(primary, notes[primary])] + [
            (key, reason) for key, reason in extra.get(r["title"], [])
        ]
        assert len({key for key, _ in links}) == len(links), r
        first_page = re.split("[,–]", r["pages"])[0]
        for i, (key, reason) in enumerate(links):
            assert key in terms and reason, (r["title"], key)
            term = terms[key]
            kind = "primary comparison" if i == 0 else "related comparison"
            rows.append({
                "candidate_key": r["key"], "dnd_concept": r["title"],
                "wg_id": key, "wg_concept": term["canonical_term"],
                "category": term["category"], "association": kind,
                "reason": reason, "definition": r["definition"],
                "edition": "D&D SRD 5.2.1", "pages": r["pages"],
                "source_url": f"{URL}#page={first_page}",
                "status": "research comparison",
            })
            groups.setdefault(key, []).append((r, kind, reason, first_page))
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    md = [
        "# D&D concept crosswalk", "",
        "The entries below compare SRD 5.2.1 mechanics with existing WG concepts. "
        "A comparison does not establish that two rules are interchangeable. "
        "WG identifiers refer to the published CSV snapshot. No new WG IDs are assigned.",
        "",
        f"{len(entries)} D&D concepts, {len(rows)} associations, {len(groups)} existing concepts.",
        "", "## Browse by associated concept", "",
    ]
    for key in sorted(groups, key=lambda k: terms[k]["canonical_term"].casefold()):
        md += [f"### {terms[key]['canonical_term']} ({key})", ""]
        for r, kind, reason, page in sorted(groups[key], key=lambda x: x[0]["title"]):
            md.append(
                f"- **{r['title']}** ([SRD p. {r['pages']}]({URL}#page={page})). "
                f"{r['definition']} *{kind.capitalize()}.* {reason}."
                if not reason.endswith(".") else
                f"- **{r['title']}** ([SRD p. {r['pages']}]({URL}#page={page})). "
                f"{r['definition']} *{kind.capitalize()}.* {reason}"
            )
        md.append("")
    md += ["## Attribution", "", ATTRIBUTION, "",
           "Descriptions are shortened, independently worded comparisons.", ""]
    return {"crosswalk.csv": out.getvalue(), "README.md": "\n".join(md)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, content in build().items():
        path = FOLDER / name
        if args.check:
            if not path.exists() or path.read_bytes() != content.encode():
                raise SystemExit(f"Out of date: {path}")
        else:
            path.write_bytes(content.encode())
    print("D&D crosswalk verified" if args.check else "D&D crosswalk built")


if __name__ == "__main__":
    main()
