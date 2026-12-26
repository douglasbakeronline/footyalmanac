#!/usr/bin/env python3
"""
Surface-aware Elo ratings for ATP and WTA singles, built and validated the
same way as every other rating system in this project: real historical data,
constants chosen on one holdout and never touched again, a final check on
data neither the fit nor the constant search ever saw.

    python3 tune_tennis.py --report        fit, validate, print, write nothing
    python3 tune_tennis.py --fit            as above, write tennis.json if it PASSES
    python3 tune_tennis.py --boundary       record where the archive stops in tennis.json
                                            (ratings untouched), for build_tennis.py
    python3 tune_tennis.py --fit --dry-run  fit and print the verdict, write nothing regardless

Why Elo and not the Dixon-Coles Poisson model everywhere else in this project
-------------------------------------------------------------------------
Every other sport here is a team scoring goals against another team, which a
shared-average attack/defence model fits naturally. Tennis is one player
against another with no draws and no "goals" — the natural unit of evidence
is just "this player beat that player", which is exactly what Elo was built
for. It's also the standard the tennis analytics community already
converged on (this is the same shape of model FiveThirtyEight and Jeff
Sackmann's own published tennis Elo use), so this isn't a novel design,
just one tested here against this project's own data rather than assumed.

Data
----
A maintained mirror of Jeff Sackmann's ATP/WTA match files (the originals
moved), match-level, back to 2000, current through 2026. Walkovers are
dropped outright (no tennis was played); retirements are kept but
down-weighted, a choice that is swept below rather than assumed, the same
as every other weighting decision in this project.

Method
------
Two Elo ratings per player: an overall rating and a per-surface rating
(Hard / Clay / Grass), blended for the surface the match is actually on.
K-factor shrinks as a player accumulates matches (Sackmann's own dynamic-K
shape: K = k_base / (matches_played + 5)^0.4), so a newcomer's rating moves
fast and an established player's moves slowly. Because Elo only ever uses
information strictly before the match it's predicting, there's no separate
"fit" step to leak future information — the walk-forward discipline is
built into the model itself. What still needs a genuine held-out check is
the CONSTANTS (surface_weight, k_base, retirement_weight): those are swept
against 2025 only, then locked and checked once, cleanly, against 2026 —
data the constant search never saw.

Standard library only, like the rest of the project.
"""
import argparse, csv, io, json, math, os, random, re, sys, urllib.request
from datetime import date as _date, datetime as _dt, timedelta as _td

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = "https://raw.githubusercontent.com/Aneeshers/tennis-sackmann-archive/main"
YEARS = list(range(2019, 2027))
TUNE_YEAR = "2025"
CHECK_YEAR = "2026"

MIN_HOLDOUT = 500
MAX_P_WORSE = 0.05   # the strictest bar of any tool this project has built —
                      # a brand new sport, brand new model, deserves it
MIN_GAIN = 0.005

SWEEP = {"surface_weight": [0.3, 0.5, 0.7],
         "k_base": [150, 250],
         "retirement_weight": [0.5, 1.0]}


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------

def fetch(path, cache_dir):
    fp = os.path.join(cache_dir, path.replace("/", "_"))
    if os.path.exists(fp):
        return open(fp, encoding="utf-8", errors="replace").read()
    req = urllib.request.Request(f"{RAW}/{path}", headers={"User-Agent": "footyalmanac-tune"})
    text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    os.makedirs(cache_dir, exist_ok=True)
    open(fp, "w", encoding="utf-8").write(text)
    return text


# Qualifying and Challenger / ITF matches (7 Oct 2026). Tour-level files
# alone left ~45% of the week's ESPN matches unpriced (82 ATP fetched, 37
# dropped; 45 WTA, 21 dropped: "no rating on file for a side"), mostly
# qualifiers and players who live below the tour. These files rate them.
# They feed the Elo walk only: tuning and the check are still scored on
# tour-level matches alone, so the test is the same set as before.
EXTRA = {"atp": "qual_chall", "wta": "qual_itf"}


def load_tour(tour, cache_dir, extra=True):
    rows = []
    files = [(f"{tour}/{tour}_matches_{y}.csv", False) for y in YEARS]
    if extra and tour in EXTRA:
        files += [(f"{tour}/{tour}_matches_{EXTRA[tour]}_{y}.csv", True) for y in YEARS]
    for path, below in files:
        try:
            text = fetch(path, cache_dir)
        except Exception:
            continue
        for r in csv.DictReader(io.StringIO(text)):
            score = r.get("score") or ""
            if not score or "W/O" in score or "Walkover" in score:
                continue
            if not r.get("winner_name") or not r.get("loser_name"):
                continue
            try:
                int(r["best_of"])
            except (KeyError, ValueError):
                continue
            rows.append({
                "date": r["tourney_date"], "surface": r["surface"] or "Hard",
                "level": r["tourney_level"], "winner": r["winner_name"],
                "loser": r["loser_name"], "retired": " RET" in score,
                "w_rank": r.get("winner_rank"), "l_rank": r.get("loser_rank"),
                "below": below, "games": games_won(score), "bestOf": int(r["best_of"]),
            })
    rows.sort(key=lambda x: (x["date"], not x["below"]))   # a week's qualifying before its main draw
    return rows


# ---------------------------------------------------------------------------
# Elo
# ---------------------------------------------------------------------------

# How clearly a match was won moves the ratings too (26 Dec 2026, Douglas: "work
# within the variables of each sport"): 6-1 6-1 says more than 7-6 6-7 7-6. The
# update is scaled by the winner's share of the games around the usual 58%,
# DOMINANCE setting how strongly, between DOM_BOUNDS. The ratings then spread
# further, so each tour carries the slope that brings its numbers back
# (`slope`, on the log-odds, in place of the old pull towards a coin flip).
# Chosen on 2023-25 (the women's 1.0 over 1.5, level there within 0.0002, as
# the gentler of the two), then judged on 2026, the archive to June and ESPN's
# results since: ATP -0.0015 log loss, p(worse) 0.09 (2,730 matches), WTA
# -0.0039, 0.02 (3,797). tools/tennis_dominance_eval.py,
# claude/tennis-dominance-2026-12-26.md.
DOMINANCE = {"atp": 0.5, "wta": 1.0}
SLOPE = {"atp": 0.85, "wta": 0.95}
DOM_BOUNDS = (0.3, 2.0)
USUAL_SHARE = 0.58


def games_won(score):
    """(the winner's games, the loser's) from a score with the winner first,
    tie-break points left out; None when there is no score to read."""
    sets = re.findall(r"(\d+)-(\d+)", re.sub(r"\([^)]*\)|\[[^\]]*\]", "", score or ""))
    w, l = sum(int(a) for a, _ in sets), sum(int(b) for _, b in sets)
    return (w, l) if w + l else None


def dominance(games, strength, retired=False):
    """What a result's rating update is multiplied by; 1.0 without a score or
    for a match that was not finished."""
    if not strength or not games or retired:
        return 1.0
    share = (games[0] + 3) / (games[0] + games[1] + 6)
    return min(max(1 + strength * (share - USUAL_SHARE) / 0.1, DOM_BOUNDS[0]), DOM_BOUNDS[1])


def dynamic_k(matches_played, k_base):
    return k_base / ((matches_played + 5) ** 0.4)


def run_elo(matches, surface_weight, k_base, retirement_weight, start=1500.0, dom=0.0):
    """Returns per-match pre-match log-loss (the winner's predicted
    probability, log-scored) plus the final overall/surface ratings."""
    overall, surf, n_matches = {}, {}, {}
    losses = []
    for m in matches:
        w, l, s = m["winner"], m["loser"], m["surface"]
        ow, ol = overall.setdefault(w, start), overall.setdefault(l, start)
        sw, sl = surf.setdefault((w, s), start), surf.setdefault((l, s), start)

        bw = (1 - surface_weight) * ow + surface_weight * sw
        bl = (1 - surface_weight) * ol + surface_weight * sl
        p_w = 1.0 / (1.0 + 10 ** ((bl - bw) / 400.0))
        losses.append(-math.log(max(p_w, 1e-12)))

        nw, nl = n_matches.get(w, 0), n_matches.get(l, 0)
        kw, kl = dynamic_k(nw, k_base), dynamic_k(nl, k_base)
        wt = (retirement_weight if m["retired"] else 1.0) * dominance(m.get("games"), dom, m["retired"])

        e_ow = 1.0 / (1.0 + 10 ** ((ol - ow) / 400.0))
        overall[w] = ow + kw * wt * (1 - e_ow)
        overall[l] = ol + kl * wt * (0 - (1 - e_ow))
        e_sw = 1.0 / (1.0 + 10 ** ((sl - sw) / 400.0))
        surf[(w, s)] = sw + kw * wt * (1 - e_sw)
        surf[(l, s)] = sl + kl * wt * (0 - (1 - e_sw))
        n_matches[w], n_matches[l] = nw + 1, nl + 1

    return losses, overall, surf, n_matches


def sloped(p, slope):
    """A chance with its log-odds multiplied by `slope`."""
    p = min(max(p, 1e-9), 1 - 1e-9)
    return 1.0 / (1.0 + ((1 - p) / p) ** slope)


def rank_baseline_loss(m, p_favorite=0.65):
    try:
        wr, lr = float(m["w_rank"]), float(m["l_rank"])
    except (TypeError, ValueError):
        return -math.log(0.5)
    if wr == lr:
        return -math.log(0.5)
    p = p_favorite if wr < lr else (1 - p_favorite)
    return -math.log(max(p, 1e-9))


def paired(a, b, reps=2000, seed=17):
    rng = random.Random(seed)
    diff = [x - y for x, y in zip(a, b)]
    n = len(diff)
    means = [sum(diff[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps)]
    mu = sum(diff) / n
    return mu, sum(1 for x in means if x > 0) / len(means)


def tune_and_validate(matches, verbose, label):
    tune_idx = [i for i, m in enumerate(matches) if m["date"].startswith(TUNE_YEAR) and not m.get("below")]
    final_idx = [i for i, m in enumerate(matches) if m["date"].startswith(CHECK_YEAR) and not m.get("below")]

    best = None
    for sw in SWEEP["surface_weight"]:
        for kb in SWEEP["k_base"]:
            for rw in SWEEP["retirement_weight"]:
                losses, *_ = run_elo(matches, sw, kb, rw)
                loss = sum(losses[i] for i in tune_idx) / len(tune_idx)
                if best is None or loss < best[0]:
                    best = (loss, sw, kb, rw)
    _, sw, kb, rw = best

    # the sweep above picks its constants on plain results, as it always has;
    # the ratings that ship also read how clearly each match was won
    dom, slope = DOMINANCE[label.lower()], SLOPE[label.lower()]
    losses, overall, surf, n_matches = run_elo(matches, sw, kb, rw, dom=dom)
    losses = [-math.log(max(sloped(math.exp(-x), slope), 1e-12)) for x in losses]
    check_losses = [losses[i] for i in final_idx]
    hit = sum(1 for i in final_idx if losses[i] < -math.log(0.5))
    base_losses = [rank_baseline_loss(matches[i]) for i in final_idx]
    m_delta, pw = paired(check_losses, base_losses)

    verdict = {
        "tour": label, "trainMatches": len(matches) - len(final_idx),
        "checkMatches": len(final_idx), "constants": {"surfaceWeight": sw, "kBase": kb, "retirementWeight": rw},
        "checkLogLoss": {"baseline": round(sum(base_losses)/len(base_losses), 4),
                          "elo": round(sum(check_losses)/len(check_losses), 4),
                          "delta": round(m_delta, 4), "pWorse": round(pw, 3)},
        "checkAccuracy": round(hit / len(final_idx), 4),
        "gates": {"enoughData": len(final_idx) >= MIN_HOLDOUT,
                  "notWorse": pw <= MAX_P_WORSE, "worthIt": -m_delta >= MIN_GAIN},
    }
    verdict["pass"] = all(verdict["gates"].values())

    if verbose:
        print(f"\n{label}: {len(matches)} matches, constants chosen on {TUNE_YEAR} "
              f"(surface_weight={sw}, k_base={kb}, retirement_weight={rw})")
        c = verdict["checkLogLoss"]
        print(f"  clean {CHECK_YEAR} check (n={verdict['checkMatches']}, never touched by tuning):")
        print(f"    log loss  rank-baseline {c['baseline']}  ->  Elo {c['elo']}  "
              f"({c['delta']:+.4f}, p(worse) {c['pWorse']:.1%})")
        print(f"    accuracy  {verdict['checkAccuracy']:.2%}")
        for k, v in verdict["gates"].items():
            print(f"    {'PASS' if v else 'FAIL'}  {k}")

    return verdict, ratings_of(overall, surf, n_matches), {"surfaceWeight": sw, "kBase": kb, "retirementWeight": rw, "dominance": dom, "slope": slope}


def ratings_of(overall, surf, n_matches):
    """run_elo's final ratings as tennis.json holds them."""
    out = {p: {"overall": round(e, 1)} for p, e in overall.items()}
    for (p, s), v in surf.items():
        out[p][f"surface_{s}"] = round(v, 1)
    for p in out:
        out[p]["matches"] = n_matches.get(p, 0)
    return out


def rerate(cache_dir, path=os.path.join(HERE, "tennis.json")):
    """tennis.json's ratings walked again with the fitted constants on file and
    today's DOMINANCE and SLOPE. No constant is swept."""
    with open(path) as f:
        doc = json.load(f)
    for t in ("atp", "wta"):
        rows, c = load_tour(t, cache_dir), doc[t]["constants"]
        c.update(dominance=DOMINANCE[t], slope=SLOPE[t])
        _, overall, surf, n = run_elo(rows, c["surfaceWeight"], c["kBase"], c["retirementWeight"], dom=c["dominance"])
        if archive_boundary(rows)["through"] != doc[t]["archive"]["through"] or set(overall) != set(doc[t]["ratings"]):
            sys.exit(f"{t}: the archive is not the one tennis.json was fitted on; run --fit")
        new = ratings_of(overall, surf, n)
        doc[t]["ratings"] = {p: new[p] for p in doc[t]["ratings"]}
        print(f"{t}: {len(new)} players rated again, constants {c}")
    with open(path, "w") as f:
        json.dump(doc, f, separators=(",", ":"))


def run(cache_dir, verbose=True):
    out = {}
    for tour, label in (("atp", "ATP"), ("wta", "WTA")):
        matches = load_tour(tour, cache_dir)
        verdict, ratings, constants = tune_and_validate(matches, verbose, label)
        out[tour] = {"verdict": verdict, "ratings": ratings, "constants": constants}
    return out


BOUNDARY_DAYS = 14   # as build_tennis.BOUNDARY_DAYS


def archive_boundary(rows):
    """Where the archive stops, so build_tennis.py can carry the ratings on
    from ESPN results without counting a match twice: the last tournament
    start date, and every pair of players who met in a tournament that began
    in the BOUNDARY_DAYS before it (those matches can run past that date)."""
    last = max(r["date"] for r in rows)
    lo = (_dt.strptime(last, "%Y%m%d") - _td(days=BOUNDARY_DAYS)).strftime("%Y%m%d")
    pairs = sorted({tuple(sorted((r["winner"], r["loser"]))) for r in rows if r["date"] >= lo})
    return {"through": _dt.strptime(last, "%Y%m%d").date().isoformat(),
            "pairs": [list(p) for p in pairs]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--boundary", action="store_true",
                    help="add the archive boundary to tennis.json without refitting")
    ap.add_argument("--rerate", action="store_true",
                    help="walk tennis.json's ratings again with the constants on file and today's DOMINANCE")
    ap.add_argument("--cache", default=os.path.join(HERE, ".tenniscache"))
    args = ap.parse_args()
    if args.rerate:
        rerate(args.cache)
        return
    if not (args.report or args.fit or args.boundary):
        ap.error("nothing to do: pass --report, --fit or --boundary")

    if args.boundary:
        out = os.path.join(HERE, "tennis.json")
        with open(out) as f:
            doc = json.load(f)
        for t in ("atp", "wta"):
            doc[t]["archive"] = archive_boundary(load_tour(t, args.cache))
            print(f"{t}: archive through {doc[t]['archive']['through']}, "
                  f"{len(doc[t]['archive']['pairs'])} boundary pairs")
        with open(out, "w") as f:
            json.dump(doc, f, separators=(",", ":"))
        return

    result = run(args.cache)
    both_pass = all(result[t]["verdict"]["pass"] for t in ("atp", "wta"))

    if args.fit:
        out = os.path.join(HERE, "tennis.json")
        if args.dry_run:
            print("\ndry run, nothing written")
        elif both_pass:
            payload = {"generated": _date.today().isoformat(),
                       "atp": {"constants": result["atp"]["constants"], "ratings": result["atp"]["ratings"],
                               "archive": archive_boundary(load_tour("atp", args.cache))},
                       "wta": {"constants": result["wta"]["constants"], "ratings": result["wta"]["ratings"],
                               "archive": archive_boundary(load_tour("wta", args.cache))}}
            json.dump(payload, open(out, "w"), separators=(",", ":"))
            print(f"\nwrote {os.path.basename(out)} — {len(result['atp']['ratings'])} ATP + "
                  f"{len(result['wta']['ratings'])} WTA players rated")
        else:
            failed = {t: [k for k, v in result[t]["verdict"]["gates"].items() if not v]
                      for t in ("atp", "wta") if not result[t]["verdict"]["pass"]}
            print(f"\nnot written: failed gates {failed}")
            json.dump({t: result[t]["verdict"] for t in result},
                      open(os.path.join(HERE, "tennis-report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
