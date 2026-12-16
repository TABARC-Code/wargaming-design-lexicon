"""Build an indexed research database from a cumulative JSON and optional patches."""
import argparse
import json
import sqlite3
from pathlib import Path

def build(master, patches, output):
    data = json.loads(Path(master).read_text(encoding="utf-8"))
    keys = {"candidates": lambda r: r["candidate_key"],
            "relationships": lambda r: (r["source"], r["predicate"], r["target"]),
            "occurrences": lambda r: (r["candidate_key"], r["system"], r["edition"], r["section"], r["source_url"])}
    merged = {k: {} for k in keys}
    for doc in [data] + [json.loads(Path(p).read_text(encoding="utf-8")) for p in patches]:
        for k, key in keys.items():
            for row in doc.get(k, []):
                ident = key(row)
                if ident in merged[k] and merged[k][ident] != row:
                    raise ValueError(f"Conflicting record: {ident}")
                merged[k][ident] = row
    ids = merged["candidates"]
    for a, _, b in merged["relationships"]:
        if a not in ids or b not in ids or a == b:
            raise ValueError(f"Invalid relationship: {a}, {b}")
    for a, *_ in merged["occurrences"]:
        if a not in ids:
            raise ValueError(f"Missing occurrence endpoint: {a}")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    with sqlite3.connect(output) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE candidates(id TEXT PRIMARY KEY, title TEXT, category TEXT, record TEXT NOT NULL);
        CREATE TABLE relationships(source TEXT REFERENCES candidates(id), predicate TEXT, target TEXT REFERENCES candidates(id), record TEXT NOT NULL, PRIMARY KEY(source,predicate,target));
        CREATE TABLE occurrences(candidate_key TEXT REFERENCES candidates(id), record TEXT NOT NULL);
        CREATE INDEX rel_target ON relationships(target);
        CREATE INDEX rel_predicate ON relationships(predicate);
        CREATE INDEX candidate_category ON candidates(category);
        CREATE VIEW neighbours AS SELECT source AS id,target AS neighbour,predicate,'outgoing' AS direction FROM relationships UNION ALL SELECT target,source,predicate,'incoming' FROM relationships;
        CREATE VIEW unconnected AS SELECT * FROM candidates WHERE id NOT IN (SELECT id FROM neighbours);
        CREATE VIRTUAL TABLE candidate_search USING fts5(id UNINDEXED,title,definition,system,category);
        """)
        for a,r in ids.items():
            db.execute("INSERT INTO candidates VALUES(?,?,?,?)",(a,r["title"],r.get("category"),json.dumps(r,ensure_ascii=False)))
            db.execute("INSERT INTO candidate_search VALUES(?,?,?,?,?)",(a,r["title"],r.get("definition",""),r.get("system",""),r.get("category","")))
        db.executemany("INSERT INTO relationships VALUES(?,?,?,?)",[(a,p,b,json.dumps(r,ensure_ascii=False)) for (a,p,b),r in merged["relationships"].items()])
        db.executemany("INSERT INTO occurrences VALUES(?,?)",[(r["candidate_key"],json.dumps(r,ensure_ascii=False)) for r in merged["occurrences"].values()])
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert {a:json.loads(r) for a,r in db.execute("SELECT id,record FROM candidates")}==ids
        assert {(a,p,b):json.loads(r) for a,p,b,r in db.execute("SELECT * FROM relationships")}==merged["relationships"]
        print({**{k:len(v) for k,v in merged.items()},"unconnected":db.execute("SELECT count(*) FROM unconnected").fetchone()[0]})

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master")
    parser.add_argument("output")
    parser.add_argument("patches",nargs="*")
    args=parser.parse_args()
    build(args.master,args.patches,args.output)
