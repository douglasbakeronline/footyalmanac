"""Football ratings from shots as well as goals (26 Dec 2026, Douglas: "I want
as many optimisations as possible without bookies odds").

A goal is a rare, noisy event; a side's shots say sooner how good it is. For
the divisions football-data.co.uk covers with shot counts, a side's goals for
and against become

    (1 - MIX) x goals + MIX x shots x the division's goals a shot last season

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
MIX = 0.5
COLS = ("HS", "AS")
PRIOR_SHARE = 0.90
CURRENT_SHARE = 0.60       # the files are posted twice a week, so the last round may lag
MIN_CURRENT = 10           # fewer results than this say nothing about the pairing
CODES = {code: div for div, code in O.DIVS.items()}


def parse(text, code, cols=COLS):
    """[{"code", "date", "home", "away", "hg", "ag", "sh", "sa"}] for each
    finished match with both shot counts."""
    out = []
    for r in csv.DictReader(io.StringIO((text or "").lstrip("\ufeff"))):
        d = O._date(r.get("Date") or "")
        h, a = (r.get("HomeTeam") or "").strip(), (r.get("AwayTeam") or "").strip()
        try:
            row = {"code": code, "date": d, "home": h, "away": a, "hg": int(r["FTHG"]), "ag": int(r["FTAG"]),
                   "sh": int(r[cols[0]]), "sa": int(r[cols[1]])}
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
    """Goals a shot over a season's rows, None without any."""
    n = sum(r["sh"] + r["sa"] for r in rows)
    g = sum(r["hg"] + r["ag"] for r in rows)
    return g / n if n and g else None


def paired(code, matches, rows):
    """{index of match: shot row}, only where the score agrees too: a pair
    whose score differs is another match or a bad line."""
    got = O.match(rows, [(i, code, m[0], m[1], m[2]) for i, m in enumerate(matches)])
    return {i: r for i, r in got.items() if (r["hg"], r["ag"]) == (matches[i][3], matches[i][4])}


def add(table, matches, pairs, conv, mix=MIX):
    """Put each side's blended goals on its table row ("xGF", "xGA"), which
    engine.strength_from_table(shots=True) reads. Everything else on the row
    is left alone."""
    for row in table.values():
        row["xGF"] = row["xGA"] = 0.0
    for i, (_, h, a, hg, ag) in enumerate(matches):
        s = pairs.get(i)
        xh = (1 - mix) * hg + mix * s["sh"] * conv if s else hg
        xa = (1 - mix) * ag + mix * s["sa"] * conv if s else ag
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
