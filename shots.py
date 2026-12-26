"""Football ratings from shots as well as goals (26 Dec 2026, Douglas: "I want
as many optimisations as possible without bookies odds").

A goal is a rare, noisy event; a side's shots say sooner how good it is. For
the divisions football-data.co.uk covers with shot counts, a side's goals for
and against become

    0.50 x goals + 0.35 x all shots + 0.15 x shots on target

(MIX; each kind of shot at what the division scored from one last season)

in last season's table and in this one's, for the ratings alone: results,
points, form, the table a reader sees and every graded score stay as played.
The files also hold bookmaker prices; no such column is read here.

A league uses it only when its shot rows pair with the results the build holds
(odds.match: same day or one either side, both names alike, one candidate) for
PRIOR_SHARE of last season and CURRENT_SHARE of this one. Anything less and the
league keeps its goals rating, whole. A single game with no shots counts its
goals. Evidence: tools/shots_rating_eval.py, claude/shots-rating-2026-12-26.md.
"""
import csv
import io

import odds as O

ON = True
# Chosen on four pooled past seasons (27,271 fixtures), the curve refitted beside
# every candidate; judged on 2026-27: -0.0082 log loss, p(worse) 0.00, 3,022
# fixtures, and better in each of the five seasons.
KINDS = {"all": ("HS", "AS"), "target": ("HST", "AST")}
MIX = {"all": 0.35, "target": 0.15}
SHRINK = 1.0               # engine.SHRINK_FULL_SEASON is 4 on goals alone: shots settle sooner
CALIBRATION = {"a": 1.0, "b": -0.35}    # this rating's own curve; calibration.json stays the goals model's
PRIOR_SHARE = 0.90
CURRENT_SHARE = 0.60       # the files are posted twice a week, so the last round may lag
MIN_CURRENT = 10           # fewer results than this say nothing about the pairing
CODES = {code: div for div, code in O.DIVS.items()}
ACTIVE = set()             # leagues this build rates on shots (build.py)


def parse(text, code):
    """[{"code", "date", "home", "away", "hg", "ag", "all", "target"}] for each
    finished match with every shot count; a kind is (home, away)."""
    out = []
    for r in csv.DictReader(io.StringIO((text or "").lstrip("\ufeff"))):
        d = O._date(r.get("Date") or "")
        h, a = (r.get("HomeTeam") or "").strip(), (r.get("AwayTeam") or "").strip()
        try:
            row = {"code": code, "date": d, "home": h, "away": a, "hg": int(r["FTHG"]), "ag": int(r["FTAG"]),
                   **{k: (int(r[c[0]]), int(r[c[1]])) for k, c in KINDS.items()}}
        except (KeyError, TypeError, ValueError):
            continue
        if d and h and a:
            out.append(row)
    return out


def fetch(code, season, log=None):
    """The season's shot rows, [] when the file is not there."""
    if code not in CODES or len(season) != 7:
        return []
    return parse(O._get(O.HIST_URL.format(yy=O._yy(season), div=CODES[code]), log=log), code)


def conversion(rows):
    """{kind: goals a shot} over a season's rows, None without any."""
    g = sum(r["hg"] + r["ag"] for r in rows)
    n = {k: sum(sum(r[k]) for r in rows) for k in KINDS}
    return {k: g / v for k, v in n.items()} if g and all(n.values()) else None


def paired(code, matches, rows):
    """{index of match: shot row}, only where the score agrees too: a pair
    whose score differs is another match or a bad line."""
    got = O.match(rows, [(i, code, m[0], m[1], m[2]) for i, m in enumerate(matches)])
    return {i: r for i, r in got.items() if (r["hg"], r["ag"]) == (matches[i][3], matches[i][4])}


def add(table, matches, pairs, conv, mix=None):
    """Put each side's blended goals on its table row ("xGF", "xGA"), which
    engine.strength_from_table(shots=True) reads. Everything else on the row
    is left alone."""
    mix = MIX if mix is None else mix
    for row in table.values():
        row["xGF"] = row["xGA"] = 0.0
    for i, (_, h, a, hg, ag) in enumerate(matches):
        s = pairs.get(i)
        xh, xa = (((1 - sum(mix.values())) * g + sum(m * s[k][side] * conv[k] for k, m in mix.items())) if s else g
                  for side, g in enumerate((hg, ag)))
        table[h]["xGF"] += xh
        table[h]["xGA"] += xa
        table[a]["xGF"] += xa
        table[a]["xGA"] += xh
    return table


def league(code, prior, current, prior_rows, current_rows):
    """(prior pairs, current pairs, conversion, why not). `prior` and
    `current` are the build's own played matches, (date, home, away, hg, ag)."""
    conv = conversion(prior_rows)
    if not prior or not conv:
        return {}, {}, None, "no shots on file for last season"
    pp, cp = paired(code, prior, prior_rows), paired(code, current, current_rows)
    if len(pp) < PRIOR_SHARE * len(prior):
        return {}, {}, None, f"last season {len(pp)} of {len(prior)} paired"
    if len(current) >= MIN_CURRENT and len(cp) < CURRENT_SHARE * len(current):
        return {}, {}, None, f"this season {len(cp)} of {len(current)} paired"
    return pp, cp, conv, None
