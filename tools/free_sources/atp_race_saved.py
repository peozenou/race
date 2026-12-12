#!/usr/bin/env python3
"""DRAFT: read ATP Race points from pages Patrick saves by hand.

Why by hand: atptour.com's terms forbid "systematic retrieval" of its data
without written permission, so nothing here downloads from it. Each Monday
the pages https://www.atptour.com/en/rankings/singles-race-to-turin (one per
rank range, e.g. Top 100, 101-200, 201-300) are saved from a browser
("Save Page As > Webpage, HTML only") and this script parses those files.

UNVERIFIED: the HTML selectors below were written from the public layout,
because atptour.com could not be opened from the session that wrote this.
Check them against a real saved page before relying on the output.

What it does, in the same spirit as the Tennis Explorer contract:
- keeps the sha256 of every saved file it read;
- reads rank, points and the player link slug from each table row;
- refuses duplicate players, ranks that go backwards, and points that rise
  as rank falls;
- joins each row to an expected "Last First" key; an expected player who is
  not found is listed under "missing", never given zero points.

Output JSON has a "race" object shaped like te["race"]: {"Last First": [rank, points]}.
"""
import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from names import Matcher, load_aliases, load_expected

PARSER_VERSION = "atp-race-saved-draft-0.1"
PLAYER_HREF = re.compile(r"/en/players/([a-z0-9-]+)/([a-z0-9]{4})/(overview|rankings-breakdown)", re.I)
RANK = re.compile(r"^T?(\d+)$")
NUMBER = re.compile(r"^\d{1,3}(,\d{3})*$|^\d+$")


class RowParser(HTMLParser):
    """Collect each <tr>: its cell texts, cell classes, and player links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell, self.href = [], None, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr":
            self.row = {"cells": [], "links": []}
        elif tag in ("td", "th") and self.row is not None:
            self.cell = {"cls": a.get("class") or "", "text": ""}
        elif tag == "a" and self.row is not None:
            self.href = a.get("href") or ""
            self.row["links"].append({"href": self.href, "text": "", "cell": len(self.row["cells"])})

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.row is not None and self.cell is not None:
            self.cell["text"] = " ".join(self.cell["text"].split())
            self.row["cells"].append(self.cell)
            self.cell = None
        elif tag == "a":
            self.href = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"] += data
        if self.href is not None and self.row and self.row["links"]:
            self.row["links"][-1]["text"] += data


def to_int(text):
    return int(text.replace(",", ""))


def parse_row(row):
    """Return {rank, points, slug, code, name_text} or None if not a player row."""
    player = next((l for l in row["links"] if PLAYER_HREF.search(l["href"]) and "overview" in l["href"]), None)
    if not player:
        return None
    slug, code = PLAYER_HREF.search(player["href"]).group(1, 2)
    rank = next((int(RANK.match(c["text"]).group(1)) for c in row["cells"] if RANK.match(c["text"])), None)
    # Points: the rankings-breakdown link if present, else a cell whose class says "points".
    points_text = next((l["text"].strip() for l in row["links"] if "rankings-breakdown" in l["href"]
                        and NUMBER.match(l["text"].strip())), None)
    if points_text is None:
        points_text = next((c["text"] for c in row["cells"] if "points" in c["cls"].split()
                            and NUMBER.match(c["text"])), None)
    if rank is None or points_text is None:
        raise ValueError(f"Player row for {slug} has no readable rank or points")
    return {"rank": rank, "points": to_int(points_text), "slug": slug.lower(), "code": code.lower(),
            "name_text": " ".join(player["text"].split())}


def parse_file(path):
    data = Path(path).read_bytes()
    p = RowParser()
    p.feed(data.decode("utf-8", errors="replace"))
    rows = [r for r in (parse_row(row) for row in p.rows) if r]
    return {"file": Path(path).name, "sha256": hashlib.sha256(data).hexdigest(), "rows": rows}


def build(files, publication_date, expected=None, aliases=None):
    parsed = [parse_file(f) for f in files]
    rows = sorted((r for p in parsed for r in p["rows"]), key=lambda r: (r["rank"], r["slug"]))
    problems = []
    seen = {}
    for r in rows:
        if r["slug"] in seen:
            problems.append(f"duplicate player {r['slug']} (ranks {seen[r['slug']]} and {r['rank']})")
        seen[r["slug"]] = r["rank"]
    for a, b in zip(rows, rows[1:]):
        if b["points"] > a["points"]:
            problems.append(f"points rise from rank {a['rank']} ({a['points']}) to {b['rank']} ({b['points']})")
    if not rows:
        problems.append("no player rows found: the saved page layout may differ from the draft selectors")
    elif rows[0]["rank"] != 1:
        problems.append(f"first saved rank is {rows[0]['rank']}, not 1: a range page may be missing")

    matcher = Matcher(expected or [], aliases)
    race, unmatched = {}, []
    for r in rows:
        key = matcher.match(r["slug"]) or (matcher.match(r["name_text"]) if r["name_text"] else None)
        if key:
            race[key] = [r["rank"], r["points"]]
        else:
            unmatched.append(r["slug"])
    missing = [k for k in (expected or []) if k not in race]
    return {
        "source": "atptour.com singles race to Turin, pages saved by hand",
        "publication_date": publication_date,
        "parser_version": PARSER_VERSION,
        "files": [{"file": p["file"], "sha256": p["sha256"], "rows": len(p["rows"])} for p in parsed],
        "row_count": len(rows),
        "lowest_rank_saved": rows[-1]["rank"] if rows else None,
        "race": race,
        "missing": missing,
        "unmatched_rows": unmatched,
        "rows": rows,
        "problems": problems,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pages", nargs="+", help="saved ATP Race HTML files")
    ap.add_argument("--publication-date", required=True, help="Monday the ATP published this Race (YYYY-MM-DD)")
    ap.add_argument("--expected", help="TE-shaped JSON, JSON list or text file of expected 'Last First' names")
    ap.add_argument("--aliases", help="CSV te_key,source_name for players whose names differ")
    ap.add_argument("--out", required=True)
    ap.add_argument("--require-all", action="store_true", help="fail if any expected player is missing")
    a = ap.parse_args(argv)
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", a.publication_date):
        ap.error("--publication-date must be YYYY-MM-DD")
    result = build(a.pages, a.publication_date, load_expected(a.expected) if a.expected else None,
                   load_aliases(a.aliases))
    Path(a.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['row_count']} rows, {len(result['race'])} joined, {len(result['missing'])} missing, "
          f"{len(result['problems'])} problems -> {a.out}")
    for line in result["problems"]:
        print("PROBLEM:", line, file=sys.stderr)
    for key in result["missing"]:
        print("MISSING (not zero):", key, file=sys.stderr)
    return 1 if result["problems"] or (a.require_all and result["missing"]) else 0


if __name__ == "__main__":
    sys.exit(main())
