"""THE RACE 2026 revision w40 r4: two more transfers effective 9 June 2026 (week 16).

Decisions (Patrick, 30 Nov 2026):
  JULES: Tommy Paul (released by CHAN on 8 June) replaces Ugo Humbert.
  DOC:   Martin Landaluce replaces Henry Bernet.
Same rules as the other 2026 transfers: the outgoing player's credited Race is frozen at his
Tennis Explorer Race of the transfer week (week 16, 8 June: Humbert 820, Bernet 0 as credited);
the incoming player is credited his TE Race minus his week-16 baseline (Paul 1,505, Landaluce 618).
Duels count by match date; events starting in the week of 8 June are after the transfer.

Usage: python3 -I make_r4.py DATA_DIR TE_JSON TA_LANDALUCE_HTML ELO_CSV YELO_CSV
"""
import collections, datetime as dt, json, re, statistics, sys, unicodedata
from pathlib import Path
import csv

DATA, TE_JSON, TA_HTML, ELO_CSV, YELO_CSV = map(Path, sys.argv[1:6])
T, T_LABEL, WEEK_T = "2026-06-08", "2026-06-09", 16
CUTOFF = "2026-11-23"
HUM_BASE, BER_BASE, PAUL_BASE, LAN_BASE = 820, 0, 1505, 618
PJ = "Paul Tommy (JULES)"

load = lambda n: json.loads((DATA / f"{n}.json").read_text())
players, matches, joueurs, hebdo, cal = (load(n) for n in ("players", "matches", "joueurs", "hebdo", "calendar"))
credited = lambda x: x["result"] == "V" and x["opponent_team"] and x["opponent_team"] != x["team"]
R3_CREDITED = {x["mid"] for x in matches if credited(x)}
te = {r["week"]: r for r in json.loads(TE_JSON.read_text())}
assert te[WEEK_T]["Humbert Ugo"] == HUM_BASE and te[WEEK_T]["Paul Tommy"] == PAUL_BASE and te[WEEK_T]["Landaluce Martin"] == LAN_BASE

changed = collections.Counter()
# ---------- 1. matches: labels around the four players ----------
for x in matches:
    post = x["event_date"] >= T
    if x["player"] == "Humbert Ugo":
        x["short"] = "Humbert (sorti)"
        if post and x["opponent_team"]: x["opponent_team"] = ""; changed["humbert_rows_unlabelled"] += 1
    elif x["player"] == "Bernet Henry":
        x["short"] = "Bernet (sorti)"
        if post and x["opponent_team"]: x["opponent_team"] = ""; changed["bernet_rows_unlabelled"] += 1
    elif post and x["opponent"] in ("Ugo Humbert", "Henry Bernet") and x["opponent_team"]:
        x["opponent_team"] = ""; changed["rows_vs_out_unlabelled"] += 1
    elif post and x["opponent"] == "Tommy Paul":
        lab = "" if x["team"] == "JULES" else "JULES"
        if x["opponent_team"] != lab: x["opponent_team"] = lab; changed["rows_vs_paul_labelled"] += 1
    elif post and x["opponent"] == "Martin Landaluce":
        lab = "" if x["team"] == "DOC" else "DOC"
        if x["opponent_team"] != lab: x["opponent_team"] = lab; changed["rows_vs_landaluce_labelled"] += 1

# membership on a date, for labelling the new rows
STINTS = {
    "Justin Engel": [("PAT", None, "2026-06-08")], "Alexander Blockx": [("PAT", "2026-06-08", None)],
    "Jannik Sinner": [("CHEF", None, "2026-10-12")], "Jiri Lehecka": [("CHEF", "2026-10-12", None)],
    "Dino Prizmic": [("CHAN", "2026-06-08", None)],
    "Tommy Paul": [("CHAN", None, T), ("JULES", T, None)],
    "Ugo Humbert": [("JULES", None, T)], "Henry Bernet": [("DOC", None, T)],
    "Martin Landaluce": [("DOC", T, None)],
}
base_team = {p["full"]: p["team"] for p in players}
def team_at(full, date):
    if full in STINTS:
        return next((t for t, a, b in STINTS[full] if (a is None or date >= a) and (b is None or date < b)), "")
    return base_team.get(full, "")

next_id = max(int(x["mid"][1:]) for x in matches) + 1
def label(opp, d, res, team):
    t = team_at(opp, d)
    if t == team: t = ""
    if d < T and res == "V": t = ""          # wins before entry earn no duel
    return t

# 1a. Paul's JULES stint: copy of his season rows, relabelled for JULES
paul_rows = [x for x in matches if x["player"] == "Paul Tommy"]
pj_rows = []
for x in paul_rows:
    y = dict(x, mid=f"M{next_id:04d}", player=PJ, short="Paul (entré)", team="JULES")
    y["opponent_team"] = label(x["opponent"], x["event_date"], x["result"], "JULES"); next_id += 1
    pj_rows.append(y)
pi = max(i for i, x in enumerate(matches) if x["player"] == "Humbert Ugo")
matches[pi + 1:pi + 1] = pj_rows

# 1b. Landaluce rows from Tennis Abstract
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
LEVEL = {"G": "Grand Chelem", "M": "Masters 1000", "A": "ATP 500/250", "C": "Challenger", "D": "Compétition par équipes", "F": "Finales ATP"}
ROUND = {"R128": "1/64", "R64": "1/32", "R32": "1/16", "R16": "1/8", "QF": "1/4", "SF": "1/2", "F": "F", "RR": "Poule"}
SURF = {"Hard": "Dur", "Clay": "Terre battue", "Grass": "Gazon"}
known_events = {x["event"] for x in matches}
lan_rows = []
for r in mx:
    q = str(r["round"]).startswith("Q")
    d = iso(r["date"]); res = "V" if r["wl"] == "W" else "D"
    lan_rows.append({"mid": f"M{next_id:04d}", "player": "Landaluce Martin", "short": "Landaluce (entré)", "team": "DOC",
        "event_date": d, "event": event_name(r["tourney"]), "level": "Qualifications" if q else LEVEL.get(r["level"], "ITF"),
        "surface": SURF.get(r["surface"], r["surface"]), "round": r["round"] if q else ROUND.get(r["round"], r["round"]),
        "result": res, "walkover": "W/O" in str(r["score"]), "opponent": r["opp"],
        "opponent_team": label(r["opp"], d, res, "DOC"),
        "opponent_rank": int(r["vrk"]) if str(r["vrk"]).isdigit() else None, "score": r["score"]})
    next_id += 1
bi = max(i for i, x in enumerate(matches) if x["player"] == "Bernet Henry")
matches[bi + 1:bi + 1] = lan_rows
unknown_events = sorted({x["event"] for x in lan_rows} - known_events)

# ---------- 2. players ----------
def duel(rows, post_only_losses_from=None):
    w = sum(1 for x in rows if x["result"] == "V" and x["opponent_team"] and x["opponent_team"] != x["team"])
    l = sum(1 for x in rows if x["result"] == "D" and x["opponent_team"] and x["opponent_team"] != x["team"]
            and (post_only_losses_from is None or x["event_date"] >= post_only_losses_from))
    return w, l
POST_ONLY = {"Lehecka Jiri": "2026-10-12", "Prizmic Dino": "2026-06-08"}
pidx = {p["player"]: p for p in players}
hum, ber, paul = pidx["Humbert Ugo"], pidx["Bernet Henry"], pidx["Paul Tommy"]
hum["short"], hum["transfer_date"] = "Humbert (sorti)", T_LABEL
ber["short"], ber["transfer_date"] = "Bernet (sorti)", T_LABEL
pj = dict(paul, team="JULES", player=PJ, short="Paul (entré)", transfer_date=T_LABEL)
players.insert(players.index(hum) + 1, pj)

nw = [x for x in lan_rows if not x["walkover"]]
f = lambda v: float(v) if v not in ("", None) else None
drs = []
for r in mx:
    if f(r["svpt"]) and f(r["o_svpt"]):
        spw = (f(r["first_won"]) + f(r["second_won"])) / f(r["svpt"])
        rpw = (f(r["o_svpt"]) - f(r["o_first_won"]) - f(r["o_second_won"])) / f(r["o_svpt"])
        if spw < 1: drs.append(rpw / (1 - spw))
main = lambda x: x["level"] in ("Grand Chelem", "Masters 1000", "ATP 500/250", "Finales ATP")
sw = lambda s, res: sum(1 for x in nw if x["surface"] == s and x["result"] == res)
finals = [x for x in lan_rows if x["round"] == "F"]
wins = sorted((x for x in nw if x["result"] == "V" and x["opponent_rank"]), key=lambda x: x["opponent_rank"])
nk = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())
elo = next(r for r in csv.DictReader(open(ELO_CSV, encoding="utf-8")) if nk(r["Player"]) == "martinlandaluce")
yel = next(r for r in csv.DictReader(open(YELO_CSV, encoding="utf-8")) if nk(r["Player"]) == "martinlandaluce")
lan = {"team": "DOC", "player": "Landaluce Martin", "short": "Landaluce (entré)", "full": "Martin Landaluce",
    "w": sum(1 for x in nw if x["result"] == "V"), "l": sum(1 for x in nw if x["result"] == "D"),
    "walkovers": sum(1 for x in lan_rows if x["walkover"]),
    "main_tour_w": sum(1 for x in nw if main(x) and x["result"] == "V"), "main_tour_l": sum(1 for x in nw if main(x) and x["result"] == "D"),
    "titles": sum(1 for x in finals if x["result"] == "V"), "finals": len(finals),
    "title_events": " ; ".join(x["event"] for x in finals if x["result"] == "V"),
    "duel_pts": 0, "duel_w": 0, "duel_l": 0,
    "hard_w": sw("Dur", "V"), "hard_l": sw("Dur", "D"), "clay_w": sw("Terre battue", "V"), "clay_l": sw("Terre battue", "D"),
    "grass_w": sw("Gazon", "V"), "grass_l": sw("Gazon", "D"),
    "tpw": None, "rpw": None, "dr": round(statistics.mean(drs), 3), "ace_pct": None, "first_won": None, "second_won": None,
    "best_win_opponent": wins[0]["opponent"] if wins else None, "best_win_opp_rank": wins[0]["opponent_rank"] if wins else None,
    "best_win_event": f"{wins[0]['event']}, {wins[0]['round']}" if wins else None,
    "atp_rank": 71, "atp_points": 822, "race_rank": 71, "race_points": 822,
    "elo": float(elo["Elo"]), "elo_rank": int(elo["Elo Rank"]), "hard_elo": float(elo["hElo"]), "clay_elo": float(elo["cElo"]),
    "grass_elo": float(elo["gElo"]), "yelo": float(yel["yElo"]), "age": 20.9,
    "matches_through": CUTOFF, "rankings_date": CUTOFF, "elo_date": CUTOFF, "transfer_date": T_LABEL}
assert set(lan) == set(paul), set(lan) ^ set(paul)
lan = {k: lan[k] for k in paul}
players.insert(players.index(ber) + 1, lan)
POST_ONLY.update({PJ: T, "Landaluce Martin": T})
for p in players:
    if p["player"] == "Lehecka Jiri": continue          # keeps its approved post-entry-only loss count
    rows = [x for x in matches if x["player"] == p["player"] and x["team"] == p["team"]]
    w, l = duel(rows, POST_ONLY.get(p["player"]))
    if (w, l) != (p["duel_w"], p["duel_l"]): changed[f"duel:{p['short']}"] += 1
    p["duel_w"], p["duel_l"], p["duel_pts"] = w, l, 5 * w

# ---------- 3. joueurs ----------
old = collections.defaultdict(dict)
for r in joueurs:
    if r["player"] in ("Humbert Ugo", "Bernet Henry"):
        old[r["player"]][r["week"]] = r["race"]
        if r["week"] >= WEEK_T: r["race"] = HUM_BASE if r["player"] == "Humbert Ugo" else BER_BASE
assert old["Humbert Ugo"][WEEK_T] == HUM_BASE and old["Bernet Henry"][WEEK_T] == BER_BASE
def insert_after(name, rows):
    i = max(k for k, r in enumerate(joueurs) if r["player"] == name)
    joueurs[i + 1:i + 1] = rows
insert_after("Humbert Ugo", [{"team": "JULES", "player": PJ, "week": w, "race": te[w]["Paul Tommy"] - PAUL_BASE} for w in range(WEEK_T, 41)])
insert_after("Bernet Henry", [{"team": "DOC", "player": "Landaluce Martin", "week": w, "race": te[w]["Landaluce Martin"] - LAN_BASE} for w in range(WEEK_T, 41)])

# ---------- 4. hebdo ----------
D = dt.date.fromisoformat
weeks = sorted({(r["week"], D(r["date"])) for r in hebdo})
def entry_week(event, start):
    end = None
    for c in cal:
        if c["start"] == start and (c["event"] in event or event.endswith(c["event"]) or event == c["short"]):
            end = D(c["end"])
    end = end or D(start) + dt.timedelta(days=2 if event.startswith("Coupe Davis") else 6)
    return next(w for w, d in weeks if d >= end)
DUEL_DELTAS = []
for x in matches:
    was, now = x["mid"] in R3_CREDITED, bool(credited(x))
    if was != now:
        DUEL_DELTAS.append((x["team"], entry_week(x["event"], x["event_date"]), 5 if now else -5,
                            f"{x['short']} v {x['opponent']}, {x['event']} {x['round']} ({x['event_date']})"))
for r in hebdo:
    w, t = r["week"], r["team"]
    if w >= WEEK_T and t == "JULES":
        r["race"] = r["race"] - (old["Humbert Ugo"][w] - HUM_BASE) + (te[w]["Paul Tommy"] - PAUL_BASE)
    if w >= WEEK_T and t == "DOC":
        r["race"] = r["race"] - (old["Bernet Henry"][w] - BER_BASE) + (te[w]["Landaluce Martin"] - LAN_BASE)
    r["duels"] += sum(d for team, wk, d, _ in DUEL_DELTAS if team == t and wk <= w)
    r["total"] = r["race"] + r["duels"]

for n, v in {"players": players, "matches": matches, "joueurs": joueurs, "hebdo": hebdo}.items():
    (DATA / f"{n}.json").write_text(json.dumps(v, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
print(json.dumps({"changed": changed, "paul_jules_rows": len(pj_rows), "landaluce_rows": len(lan_rows), "unknown_events": unknown_events,
                  "duel_deltas": sorted(DUEL_DELTAS, key=lambda d: (d[0], d[1])),
                  "final": {r["team"]: (r["race"], r["duels"], r["total"]) for r in hebdo if r["week"] == 40}},
                 ensure_ascii=False, indent=1))
