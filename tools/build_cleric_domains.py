#!/usr/bin/env python3
"""Build the thematic Cleric domain index against stable WG identifiers."""
import argparse
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "research/r377"
EXPECTED = set("Arcana Death Forge Grave Knowledge Life Light Nature Order Peace Tempest Trickery Twilight War".split())


def build():
    with (ROOT / "data/terms.csv").open(encoding="utf-8-sig", newline="") as f:
        terms = {r["term_id"]: r for r in csv.DictReader(f)}
    domains = json.loads((FOLDER / "cleric-domains.json").read_text())
    assert len(domains) == len(EXPECTED) and {d["name"] for d in domains} == EXPECTED
    rows, groups = [], {}
    for domain in domains:
        assert domain["source"].startswith("https://www.dndbeyond.com/")
        assert domain["theme"] and domain["book"] and domain["links"]
        ids = [link[0] for link in domain["links"]]
        assert len(set(ids)) == len(ids)
        for key, reason in domain["links"]:
            assert key in terms and reason, (domain["name"], key)
            term = terms[key]
            rows.append({
                "dnd_concept": domain["name"] + " Domain",
                "wg_id": key, "wg_concept": term["canonical_term"],
                "category": term["category"], "definition": domain["theme"],
                "reason": reason, "source_label": domain["book"],
                "source_url": domain["source"], "status": "thematic comparison",
            })
            groups.setdefault(key, []).append((domain, reason))
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    md = [
        "# D&D Cleric Divine Domains", "",
        f"{len(domains)} domains and {len(rows)} thematic links across {len(groups)} existing concepts.",
        "",
        "These are Cleric subclass themes from the 2014 rules era. Each link is a design comparison, "
        "not a claim that a WG rule implements the domain. The 2024 revisions are labelled where applicable. "
        "Book references identify the source of each domain. The non-SRD domains are not covered by the SRD licence.",
        "", "## Browse by associated concept", "",
    ]
    for key in sorted(groups, key=lambda k: terms[k]["canonical_term"].casefold()):
        md += [f"### {terms[key]['canonical_term']} ({key})", ""]
        for d, reason in sorted(groups[key], key=lambda pair: pair[0]["name"]):
            md.append(f"- **{d['name']} Domain** ([{d['book']}]({d['source']})). {d['theme']} {reason}.")
        md.append("")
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
    print("Cleric domain crosswalk verified" if args.check else "Cleric domain crosswalk built")


if __name__ == "__main__":
    main()
