#!/usr/bin/env python3
"""Build 2027/data/*.json (teams, players, draft) for the THE RACE 2027 pre-season dashboard.

Inputs (frozen in ./inputs):
  players_2026_w40r4.json      approved 2026 player dataset (release w40 r4, TE rankings 23 Nov 2026)
  te_20261123.json             Tennis Explorer ATP and Race top-100 pages, 23 Nov 2026 (rank, points)
  ta_elo_20261123_parsed.csv   Tennis Abstract Elo report dated 23 Nov 2026
  ta_yelo_20261123_parsed.csv  Tennis Abstract yElo report dated 23 Nov 2026
  age_country_20261123.csv     age (from date of birth) and country code, 23 Nov 2026
Mercato facts: draft of 28-29 November 2026 as reported by Patrick; corrected 30 Nov 2026 (DOC kept Landaluce) and 1 Dec 2026 (JULES dropped Bublik, not Paul);
the mercato was redone on 6 Dec 2026 (JULES drops Bublik, Dimitrov and Paul; order JULES, PAT, CHAN, DOC), which replaces the November draft.
"""
import json, pathlib, re, unicodedata
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[3] / "2027" / "data"
IN = HERE / "inputs"

def nk(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)

# full name, TE name, short label
P = {
 "Ben Shelton": "Shelton Ben", "Alex De Minaur": "De Minaur Alex", "Learner Tien": "Tien Learner",
 "Alexander Blockx": "Blockx Alexander", "Rafael Jodar": "Jodar Rafael",
 "Novak Djokovic": "Djokovic Novak", "Lorenzo Musetti": "Musetti Lorenzo", "Frances Tiafoe": "Tiafoe Frances",
 "Alexander Bublik": "Bublik Alexander", "Tommy Paul": "Paul Tommy", "Martin Landaluce": "Landaluce Martin", "Jannik Sinner": "Sinner Jannik", "Andrey Rublev": "Rublev Andrey",
 "Felix Auger-Aliassime": "Auger Aliassime Felix", "Brandon Nakashima": "Nakashima Brandon",
 "Alexander Zverev": "Zverev Alexander", "Flavio Cobolli": "Cobolli Flavio", "Taylor Fritz": "Fritz Taylor",
 "Moise Kouame": "Kouame Moise", "Joao Fonseca": "Fonseca Joao",
 "Carlos Alcaraz": "Alcaraz Carlos", "Daniil Medvedev": "Medvedev Daniil", "Jakub Mensik": "Mensik Jakub",
 "Alex Michelsen": "Michelsen Alex", "Holger Rune": "Rune Holger", "Arthur Fils": "Fils Arthur",
 "Jiri Lehecka": "Lehecka Jiri", "Jack Draper": "Draper Jack", "Casper Ruud": "Ruud Casper",
 "Darwin Blanch": "Blanch Darwin", "Grigor Dimitrov": "Dimitrov Grigor",
 "Dino Prizmic": "Prizmic Dino", "Nicolai Budkov Kjaer": "Budkov Kjaer Nicolai",
}
SHORT = {"De Minaur Alex": "De Minaur", "Budkov Kjaer Nicolai": "Budkov Kjaer", "Auger Aliassime Felix": "Auger-Aliassime"}

TEAMS = [  # 2026 final standing after the 30 Nov correction; the 6 Dec draft followed it (reverse order)
 {"team": "DOC", "color": "#f6b26b", "rank_2026": 2, "total_2026": 18239, "draft_slot": 4},
 {"team": "CHAN", "color": "#6fa8dc", "rank_2026": 3, "total_2026": 17780, "draft_slot": 3},
 {"team": "PAT", "color": "#8e7cc3", "rank_2026": 4, "total_2026": 14618, "draft_slot": 2},
 {"team": "JULES", "color": "#999999", "rank_2026": 5, "total_2026": 12847, "draft_slot": 1},
]
KEEP = {
 "PAT": ["Shelton Ben", "De Minaur Alex", "Tien Learner", "Blockx Alexander"],
 "JULES": ["Djokovic Novak", "Musetti Lorenzo", "Tiafoe Frances"],
 "DOC": ["Zverev Alexander", "Cobolli Flavio", "Fritz Taylor", "Kouame Moise", "Landaluce Martin"],
 "CHAN": ["Alcaraz Carlos", "Medvedev Daniil", "Mensik Jakub", "Michelsen Alex", "Rune Holger"],
}
DROPS = {
 "JULES": ["Bublik Alexander", "Dimitrov Grigor", "Paul Tommy"], "PAT": ["Ruud Casper", "Blanch Darwin"],
 "DOC": ["Budkov Kjaer Nicolai"], "CHAN": ["Prizmic Dino"],
}
CHEF_RELEASED = ["Lehecka Jiri", "Draper Jack", "Jodar Rafael", "Fonseca Joao", "Fils Arthur", "Rublev Andrey"]
PICKS = [  # n, round, team, player, came from
 (1, 1, "JULES", "Sinner Jannik", "libre depuis son départ de CHEF le 12 octobre"),
 (2, 1, "PAT", "Jodar Rafael", "libéré par CHEF"),
 (3, 1, "CHAN", "Fonseca Joao", "libéré par CHEF"),
 (4, 1, "DOC", "Fils Arthur", "libéré par CHEF"),
 (5, 2, "JULES", "Auger Aliassime Felix", "sans équipe en 2026"),
 (6, 2, "PAT", "Lehecka Jiri", "libéré par CHEF"),
 (7, 3, "JULES", "Nakashima Brandon", "sans équipe en 2026"),
]
TEAM_2026 = {}  # TE name -> 2026 league team at season end (or note)
p26 = {r["player"]: r for r in json.load(open(IN / "players_2026_w40r4.json", encoding="utf-8"))}
for n, r in p26.items():
    TEAM_2026[n] = r["team"]
TEAM_2026["Sinner Jannik"] = "CHEF (jusqu'au 12 oct.)"
TEAM_2026["Paul Tommy"] = "JULES (CHAN jusqu'au 8 juin)"

te = json.load(open(IN / "te_20261123.json", encoding="utf-8"))
elo = pd.read_csv(IN / "ta_elo_20261123_parsed.csv"); elo["k"] = elo.Player.map(nk)
yelo = pd.read_csv(IN / "ta_yelo_20261123_parsed.csv"); yelo["k"] = yelo.Player.map(nk)
ac = pd.read_csv(IN / "age_country_20261123.csv"); ac["k"] = ac.player.map(nk)
AGE_FIX = {"jackdraper": (24.92, "GBR")}  # born 22 Dec 2001; absent from the age/country table

team_of = {n: t for t, l in KEEP.items() for n in l}
for n, _, t, p, _ in [(x[0], x[1], x[2], x[3], x[4]) for x in PICKS]:
    team_of[p] = t
pick_of = {p[3]: p for p in PICKS}
dropped_by = {n: t for t, l in DROPS.items() for n in l}

rows = []
for full, ten in P.items():
    k = nk(full)
    e = elo[elo.k == k].iloc[0]; yv = yelo[yelo.k == k].iloc[0]
    if k in AGE_FIX: age, cty = AGE_FIX[k]
    else:
        a = ac[ac.k == k].iloc[0]; age, cty = float(a.age), a.country
    r26 = p26.get(ten)
    atp = te["atp"].get(ten)
    if atp: atp_rank, atp_pts = atp
    else: atp_rank, atp_pts = r26["atp_rank"], r26["atp_points"]
    if ten == "Sinner Jannik": race = 7950          # TE Race 23 Nov 2026 (2026 record frozen at his transfer)
    elif r26: race = r26["race_points"]
    else: race = te["race"][ten][1]
    if r26 and ten != "Sinner Jannik": w, l, titles, tev = r26["w"], r26["l"], r26["titles"], r26["title_events"]
    elif ten == "Sinner Jannik": w, l, titles, tev = r26["w"], r26["l"], r26["titles"], r26["title_events"]
    else:  # players unrostered in 2026: TE 2026 singles list to 23 Nov (all levels, walkovers,
           # exhibitions, UTS and Laver Cup excluded; same rule reproduces the approved Paul and Lehecka records)
        w, l, titles, tev = {"Auger Aliassime Felix": (37, 18, 1, "Montpellier"),
                             "Nakashima Brandon": (35, 23, 0, "")}[ten]
    team = team_of.get(ten, "")
    if team and ten in pick_of: status = "recrue"
    elif team: status = "conservé"
    else: status = "libre"
    pk = pick_of.get(ten)
    rows.append({
        "player": ten, "short": SHORT.get(ten, ten.split(" ")[0]), "full": full, "country": cty, "age": round(age, 1),
        "team": team, "status": status, "pick": pk[0] if pk else None, "pick_round": pk[1] if pk else None,
        "team_2026": TEAM_2026.get(ten, ""), "dropped_by": dropped_by.get(ten) or ("CHEF" if ten in CHEF_RELEASED else ""),
        "atp_rank": int(atp_rank), "atp_points": int(atp_pts), "race_2026": int(race),
        "w_2026": int(w), "l_2026": int(l), "titles_2026": int(titles), "title_events": tev,
        "elo": float(e.Elo), "elo_rank": int(e["Elo Rank"]), "hard_elo": float(e.hElo), "clay_elo": float(e.cElo),
        "grass_elo": float(e.gElo), "yelo": float(yv.yElo), "yelo_rank": int(yv.Rank),
        "elo_date": "2026-11-23", "rankings_date": "2026-11-23",
    })

draft = []
for t in ["JULES", "PAT", "CHAN", "DOC"]:
    for n in DROPS[t]:
        draft.append({"kind": "lâché", "team": t, "player": n, "n": None, "round": None, "note": ""})
for n in CHEF_RELEASED:
    draft.append({"kind": "libéré", "team": "CHEF", "player": n, "n": None, "round": None, "note": "CHEF se retire de la ligue"})
for n, rd, t, p, note in PICKS:
    draft.append({"kind": "choix", "team": t, "player": p, "n": n, "round": rd, "note": note})

OUT.mkdir(parents=True, exist_ok=True)
for name, obj in [("teams", TEAMS), ("players", rows), ("draft", draft)]:
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(rows), "players;", sum(1 for r in rows if r["team"]), "rostered;", len(draft), "draft rows")
for t in ["DOC", "CHAN", "PAT", "JULES"]:
    s = [r for r in rows if r["team"] == t]
    print(t, len(s), sum(r["race_2026"] for r in s), round(sum(r["elo"] for r in s) / 6, 1), round(sum(r["age"] for r in s) / 6, 1))
