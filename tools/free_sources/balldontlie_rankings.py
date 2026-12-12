#!/usr/bin/env python3
"""DRAFT: ATP singles ranking (rank and points) from BALLDONTLIE's free tier.

The free tier covers GET https://api.balldontlie.io/atp/v1/rankings at
5 requests per minute; the Race endpoint is paid, which is why Race points
come from atp_race_saved.py instead. A free key is read from the
BALLDONTLIE_API_KEY environment variable (none is created or stored here).

UNVERIFIED LIVE: written from BALLDONTLIE's public docs. No call was made
with a real key, so run it once with --pages 1 and look at the raw file.

Every raw response is saved with its sha256 so the run can be re-checked,
and --from-raw re-parses saved responses with no network at all.
Output JSON has an "atp" object shaped like te["atp"]: {"Last First": [rank, points]}.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from names import Matcher, load_aliases, load_expected, te_key

PARSER_VERSION = "balldontlie-rankings-draft-0.1"
BASE = "https://api.balldontlie.io/atp/v1/rankings"
FREE_TIER_GAP_SECONDS = 12.5  # 5 requests/minute, with a margin


def fetch(date, pages, raw_dir, key, sleep=time.sleep):
    raw_dir.mkdir(parents=True, exist_ok=True)
    cursor, saved = None, []
    for page in range(1, pages + 1):
        params = {"per_page": 100}
        if date:
            params["date"] = date
        if cursor:
            params["cursor"] = cursor
        url = f"{BASE}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"Authorization": key, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
        path = raw_dir / f"rankings_{date or 'latest'}_p{page}.json"
        path.write_bytes(body)
        saved.append(path)
        cursor = json.loads(body).get("meta", {}).get("next_cursor")
        if not cursor:
            break
        sleep(FREE_TIER_GAP_SECONDS)
    return saved


def build(raw_files, date=None, expected=None, aliases=None):
    files, rows, problems = [], [], []
    for path in raw_files:
        body = Path(path).read_bytes()
        files.append({"file": Path(path).name, "sha256": hashlib.sha256(body).hexdigest()})
        for item in json.loads(body).get("data", []):
            p = item.get("player") or {}
            rows.append({"rank": item.get("rank"), "points": item.get("points"),
                         "ranking_date": item.get("ranking_date"), "player_id": p.get("id"),
                         "first_name": p.get("first_name") or "", "last_name": p.get("last_name") or ""})
    dates = sorted({r["ranking_date"] for r in rows if r["ranking_date"]})
    if len(dates) > 1:
        problems.append(f"responses mix ranking dates {dates}")
    if date and dates and dates != [date]:
        problems.append(f"asked for {date} but the API returned {dates}")
    ids = [r["player_id"] for r in rows]
    if len(ids) != len(set(ids)):
        problems.append("duplicate player ids across pages")
    if any(r["rank"] is None or r["points"] is None for r in rows):
        problems.append("a row has no rank or points")
    if not rows:
        problems.append("no ranking rows returned")

    matcher = Matcher(expected or [], aliases)
    atp, unmatched = {}, []
    for r in sorted(rows, key=lambda r: (r["rank"] or 10**9)):
        full = f"{r['first_name']} {r['last_name']}"
        key = matcher.match(full)
        if key is None:
            key = te_key(r["first_name"], r["last_name"])
            if expected:
                unmatched.append(key)
        atp[key] = [r["rank"], r["points"]]
    missing = [k for k in (expected or []) if k not in atp]
    return {
        "source": "BALLDONTLIE ATP rankings (free tier)",
        "ranking_date": dates[0] if len(dates) == 1 else None,
        "parser_version": PARSER_VERSION,
        "files": files,
        "row_count": len(rows),
        "atp": atp,
        "missing": missing,
        "unmatched_rows": unmatched,
        "problems": problems,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date", help="ranking Monday (YYYY-MM-DD); omit for the latest")
    ap.add_argument("--pages", type=int, default=5, help="100 players per page (default 5 = top 500)")
    ap.add_argument("--raw-dir", required=True, help="where raw responses are saved (outside the public repo)")
    ap.add_argument("--from-raw", nargs="+", help="re-parse saved responses instead of calling the API")
    ap.add_argument("--expected", help="TE-shaped JSON, JSON list or text file of expected 'Last First' names")
    ap.add_argument("--aliases", help="CSV te_key,source_name for players whose names differ")
    ap.add_argument("--out", required=True)
    ap.add_argument("--require-all", action="store_true", help="fail if any expected player is missing")
    a = ap.parse_args(argv)
    if a.date and not re.match(r"^\d{4}-\d{2}-\d{2}$", a.date):
        ap.error("--date must be YYYY-MM-DD")
    if a.from_raw:
        raw = a.from_raw
    else:
        key = os.environ.get("BALLDONTLIE_API_KEY")
        if not key:
            ap.error("set BALLDONTLIE_API_KEY (free key from balldontlie.io) or use --from-raw")
        raw = fetch(a.date, a.pages, Path(a.raw_dir), key)
    result = build(raw, a.date, load_expected(a.expected) if a.expected else None, load_aliases(a.aliases))
    Path(a.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['row_count']} rows, {len(result['missing'])} missing, "
          f"{len(result['problems'])} problems -> {a.out}")
    for line in result["problems"]:
        print("PROBLEM:", line, file=sys.stderr)
    for k in result["missing"]:
        print("MISSING (not zero):", k, file=sys.stderr)
    return 1 if result["problems"] or (a.require_all and result["missing"]) else 0


if __name__ == "__main__":
    sys.exit(main())
