"""THE RACE 2026 revision w40 r3: CHAN transfer Paul -> Prizmic from 2026-06-08 (week 16).

Decision (Patrick, 30 Nov 2026): recompute totals. Paul's credited Race is frozen at his
Tennis Explorer Race on 2026-06-08 (1,505); Prizmic's credited Race is his TE Race minus
his 2026-06-08 baseline (468). Duels count by match date, as for Engel->Blockx and
Sinner->Lehecka.

Usage: python3 -I make_r3.py DATA_DIR TE_JSON TA_PRIZMIC_HTML
"""
import collections, datetime as dt, json, re, statistics, sys
from pathlib import Path

DATA, TE_JSON, TA_HTML = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
T = "2026-06-08"            # transfer date (competition week 16)
WEEK_T = 16
PAUL_BASE, PRIZ_BASE = 1505, 468
CUTOFF = "2026-11-23"       # exclusive match cutoff of week 40

load = lambda n: json.loads((DATA / f"{n}.json").read_text())
players, matches, joueurs, hebdo, cal = (load(n) for n in ("players", "matches", "joueurs", "hebdo", "calendar"))
credited = lambda x: x["result"] == "V" and x["opponent_team"] and x["opponent_team"] != x["team"]
R2_CREDITED = {x["mid"] for x in matches if credited(x)}
te = {r["week"]: r for r in json.loads(TE_JSON.read_text())}

# ---------- membership at a date ----------
TRANSFERS = {  # full name: (team, from, to) ; to exclusive
    "Justin Engel": ("PAT", None, "2026-06-08"), "Alexander Blockx": ("PAT", "2026-06-08", None),
    "Jannik Sinner": ("CHEF", None, "2026-10-12"), "Jiri Lehecka": ("CHEF", "2026-10-12", None),
    "Tommy Paul": ("CHAN", None, T), "Dino Prizmic": ("CHAN", T, None),
}
base_team = {p["full"]: p["team"] for p in players}
def team_at(full, date):
    if full in TRANSFERS:
        t, a, b = TRANSFERS[full]
        return t if (a is None or date >= a) and (b is None or date < b) else ""
    return base_team.get(full, "")

# ---------- 1. matches ----------
changed = collections.Counter()
for x in matches:
    if x["player"] == "Paul Tommy":
        x["short"] = "Paul (sorti)"
        if x["event_date"] >= T and x["opponent_team"]:
            x["opponent_team"] = ""; changed["paul_rows_unlabelled"] += 1
    elif x["opponent"] == "Tommy Paul" and x["event_date"] >= T and x["opponent_team"]:
        x["opponent_team"] = ""; changed["rows_vs_paul_unlabelled"] += 1
    elif x["opponent"] == "Dino Prizmic" and x["event_date"] >= T:
        lab = "" if x["team"] == "CHAN" else "CHAN"
        if x["opponent_team"] != lab:
            x["opponent_team"] = lab; changed["rows_vs_prizmic_labelled"] += 1

COLS = ['date','tourney','surface','level','wl','rk','seed','entry','round','score','bestof','opp','vrk','vseed','ventry','vhand','vdob','vht','vcty','x19','minutes','ace','df','svpt','first_in','first_won','second_won','svgms','bp_saved','bp_faced','o_ace','o_df','o_svpt','o_first_in','o_first_won','o_second_won','o_svgms','o_bp_saved','o_bp_faced']
html = TA_HTML.read_text(encoding="utf-8", errors="replace")
mx = [dict(zip(COLS, r)) for r in json.loads(re.search(r"var matchmx = (\[.*?\]);\s*\n", html, re.S).group(1))]
iso = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"
mx = sorted((r for r in mx if "2026-01-01" <= iso(r["date"]) < CUTOFF), key=lambda r: (r["date"], r["round"]))

EVENT = {"Australian Open": "Open d'Australie", "Roland Garros": "Roland-Garros", "Paris Masters": "Paris",
         "Indian Wells Masters": "Masters d'Indian Wells", "Miami Masters": "Masters de Miami",
         "Monte Carlo Masters": "Masters de Monte-Carlo", "Madrid Masters": "Masters de Madrid",
         "Rome Masters": "Masters de Rome", "Canada Masters": "Masters du Canada",
         "Cincinnati Masters": "Masters de Cincinnati", "Shanghai Masters": "Masters de Shanghai"}
def event_name(t):
    if t.startswith("Davis Cup"): return "Coupe Davis" + t[len("Davis Cup"):]
    return EVENT.get(t, t)
LEVEL = {"G": "Grand Chelem", "M": "Masters 1000", "A": "ATP 500/250", "C": "Challenger",
         "D": "Compétition par équipes", "F": "Finales ATP"}
ROUND = {"R128": "1/64", "R64": "1/32", "R32": "1/16", "R16": "1/8", "QF": "1/4", "SF": "1/2", "F": "F", "RR": "Poule"}
SURF = {"Hard": "Dur", "Clay": "Terre battue", "Grass": "Gazon"}

next_id = max(int(x["mid"][1:]) for x in matches) + 1
known_events = {x["event"] for x in matches}
priz_rows = []
for r in mx:
    q = str(r["round"]).startswith("Q")
    lvl = "Qualifications" if q else LEVEL.get(r["level"], "ITF")
    d = iso(r["date"]); res = "V" if r["wl"] == "W" else "D"
    opp_team = team_at(r["opp"], d)
    if opp_team == "CHAN" and d >= T: opp_team = ""                 # teammate
    if d < T and res == "V": opp_team = ""                          # wins before entry earn no duel
    priz_rows.append({"mid": f"M{next_id:04d}", "player": "Prizmic Dino", "short": "Prizmic (entré)", "team": "CHAN",
        "event_date": d, "event": event_name(r["tourney"]), "level": lvl, "surface": SURF.get(r["surface"], r["surface"]),
        "round": r["round"] if q else ROUND.get(r["round"], r["round"]), "result": res,
        "walkover": "W/O" in str(r["score"]), "opponent": r["opp"], "opponent_team": opp_team,
        "opponent_rank": int(r["vrk"]) if str(r["vrk"]).isdigit() else None, "score": r["score"]})
    next_id += 1
pi = max(i for i, x in enumerate(matches) if x["player"] == "Paul Tommy")
matches[pi + 1:pi + 1] = priz_rows
unknown_events = sorted({x["event"] for x in priz_rows} - known_events)

# ---------- 2. players ----------
def duel(full_player, rows, team, post_only_losses_from=None):
    w = sum(1 for x in rows if x["result"] == "V" and x["opponent_team"] and x["opponent_team"] != x["team"])
    l = sum(1 for x in rows if x["result"] == "D" and x["opponent_team"] and x["opponent_team"] != x["team"]
            and (post_only_losses_from is None or x["event_date"] >= post_only_losses_from))
    return w, l
for p in players:
    if p["player"] == "Lehecka Jiri": continue          # keeps its approved post-entry-only loss count
    rows = [x for x in matches if x["player"] == p["player"]]
    w, l = duel(p["player"], rows, p["team"])
    if (w, l) != (p["duel_w"], p["duel_l"]): changed[f"duel:{p['short']}"] += 1
    p["duel_w"], p["duel_l"], p["duel_pts"] = w, l, 5 * w
paul = next(p for p in players if p["player"] == "Paul Tommy")
paul["short"], paul["transfer_date"] = "Paul (sorti)", T

pr = priz_rows; nw = [x for x in pr if not x["walkover"]]
f = lambda v: float(v) if v not in ("", None) else None
drs = []
for r in mx:
    if f(r["svpt"]):
        spw = (f(r["first_won"]) + f(r["second_won"])) / f(r["svpt"])
        rpw = (f(r["o_svpt"]) - f(r["o_first_won"]) - f(r["o_second_won"])) / f(r["o_svpt"])
        if spw < 1: drs.append(rpw / (1 - spw))
main = lambda x: x["level"] in ("Grand Chelem", "Masters 1000", "ATP 500/250", "Finales ATP")
sw = lambda s, res: sum(1 for x in nw if x["surface"] == s and x["result"] == res)
finals = [x for x in pr if x["round"] == "F"]
wins = sorted((x for x in nw if x["result"] == "V" and x["opponent_rank"]), key=lambda x: x["opponent_rank"])
pw, pl = duel("Prizmic Dino", pr, "CHAN", post_only_losses_from=T)
TE_FINAL = json.loads((TE_JSON.parent / "prizmic_te_20261123.json").read_text())
ELO = json.loads((TE_JSON.parent / "prizmic_elo_20261123.json").read_text())
prizmic = {"team": "CHAN", "player": "Prizmic Dino", "short": "Prizmic (entré)", "full": "Dino Prizmic",
    "w": sum(1 for x in nw if x["result"] == "V"), "l": sum(1 for x in nw if x["result"] == "D"),
    "walkovers": sum(1 for x in pr if x["walkover"]),
    "main_tour_w": sum(1 for x in nw if main(x) and x["result"] == "V"), "main_tour_l": sum(1 for x in nw if main(x) and x["result"] == "D"),
    "titles": sum(1 for x in finals if x["result"] == "V"), "finals": len(finals),
    "title_events": " ; ".join(x["event"] for x in finals if x["result"] == "V"),
    "duel_pts": 5 * pw, "duel_w": pw, "duel_l": pl,
    "hard_w": sw("Dur", "V"), "hard_l": sw("Dur", "D"), "clay_w": sw("Terre battue", "V"), "clay_l": sw("Terre battue", "D"),
    "grass_w": sw("Gazon", "V"), "grass_l": sw("Gazon", "D"),
    "tpw": None, "rpw": None, "dr": round(statistics.mean(drs), 3), "ace_pct": None, "first_won": None, "second_won": None,
    "best_win_opponent": wins[0]["opponent"] if wins else None, "best_win_opp_rank": wins[0]["opponent_rank"] if wins else None,
    "best_win_event": f"{wins[0]['event']}, {wins[0]['round']}" if wins else None,
    **TE_FINAL, **ELO, "age": 21.2,
    "matches_through": CUTOFF, "rankings_date": CUTOFF, "transfer_date": T}
assert set(prizmic) == set(paul), set(prizmic) ^ set(paul)
prizmic = {k: prizmic[k] for k in paul}                       # same key order
players.insert(players.index(paul) + 1, prizmic)

# ---------- 3. joueurs ----------
last_paul = max(i for i, r in enumerate(joueurs) if r["player"] == "Paul Tommy")
old_paul = {}
for r in joueurs:
    if r["player"] == "Paul Tommy":
        old_paul[r["week"]] = r["race"]
        if r["week"] >= WEEK_T: r["race"] = PAUL_BASE
priz_j = [{"team": "CHAN", "player": "Prizmic Dino", "week": w, "race": te[w]["Prizmic Dino"] - PRIZ_BASE}
          for w in range(WEEK_T, 41)]
joueurs[last_paul + 1:last_paul + 1] = priz_j
assert te[WEEK_T]["Paul Tommy"] == PAUL_BASE and te[WEEK_T]["Prizmic Dino"] == PRIZ_BASE

# ---------- 4. hebdo ----------
D = dt.date.fromisoformat
weeks = sorted({(r["week"], D(r["date"])) for r in hebdo})
def entry_week(event, start):
    end = None
    for c in cal:
        if c["start"] == start and (c["event"] in event or event.endswith(c["event"]) or event == c["short"]):
            end = D(c["end"])
    # a Davis Cup tie ends at the weekend: its duels enter the next Monday's update
    end = end or D(start) + dt.timedelta(days=2 if event.startswith("Coupe Davis") else 6)
    return next(w for w, d in weeks if d >= end)
DUEL_DELTAS = []   # (team, week, delta, why): duel credits that the transfer removes or adds
for x in matches:
    was, now = x["mid"] in R2_CREDITED, bool(credited(x))
    if was != now:
        DUEL_DELTAS.append((x["team"], entry_week(x["event"], x["event_date"]), 5 if now else -5,
                            f"{x['short']} v {x['opponent']}, {x['event']} {x['round']} ({x['event_date']})"))
for r in hebdo:
    w, t = r["week"], r["team"]
    if t == "CHAN" and w >= WEEK_T:
        r["race"] = r["race"] - (old_paul[w] - PAUL_BASE) + (te[w]["Prizmic Dino"] - PRIZ_BASE)
    r["duels"] += sum(d for team, wk, d, _ in DUEL_DELTAS if team == t and wk <= w)
    r["total"] = r["race"] + r["duels"]

out = {"players": players, "matches": matches, "joueurs": joueurs, "hebdo": hebdo}
for n, v in out.items():
    (DATA / f"{n}.json").write_text(json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
print(json.dumps({"changed": changed, "prizmic_rows": len(priz_rows), "unknown_events": unknown_events,
                  "duel_deltas": DUEL_DELTAS, "final": {r["team"]: (r["race"], r["duels"], r["total"]) for r in hebdo if r["week"] == 40}},
                 ensure_ascii=False, indent=1))
