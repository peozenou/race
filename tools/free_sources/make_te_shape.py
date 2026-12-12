#!/usr/bin/env python3
"""DRAFT: combine the two outputs into the file shape the pipeline already reads,
{"atp": {"Last First": [rank, points]}, "race": {...}}, like inputs/te_YYYYMMDD.json.

It refuses to combine when either input reported problems, and it carries the
"missing" lists into a sidecar so nobody mistakes an absent player for zero.
"""
import argparse
import json
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--race", required=True, help="output of atp_race_saved.py")
    ap.add_argument("--atp", required=True, help="output of balldontlie_rankings.py")
    ap.add_argument("--out", required=True, help="e.g. inputs/rankings_20261228.json")
    a = ap.parse_args(argv)
    race, atp = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (a.race, a.atp))
    problems = race["problems"] + atp["problems"]
    if problems:
        print("Not combined; fix these first:", *problems, sep="\n  ", file=sys.stderr)
        return 1
    Path(a.out).write_text(json.dumps({"atp": atp["atp"], "race": race["race"]}, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    sidecar = {"race_publication_date": race["publication_date"], "atp_ranking_date": atp["ranking_date"],
               "race_files": race["files"], "atp_files": atp["files"],
               "missing_race": race["missing"], "missing_atp": atp["missing"]}
    Path(a.out).with_suffix(".evidence.json").write_text(json.dumps(sidecar, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {a.out} and its evidence sidecar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
