"""
Ratings and match-outcome engine.

Two stages:
  1. Team strength  -> attack / defence multipliers relative to their own league.
  2. Match model    -> Dixon-Coles adjusted bivariate Poisson -> P(home) / P(draw) / P(away).

Everything here is deterministic and inspectable: no black boxes, every number a
row shows on the dashboard is produced by a function in this file.
"""
import json, os, re
from datetime import date, datetime
from math import exp, factorial, sqrt

try:
    from zoneinfo import ZoneInfo as _ZoneInfo          # Python 3.9+
except ImportError:                                      # the local Python 3.7 Mac
    _ZoneInfo = None


def uk_today(now=None):
    """Today's date in the UK, the day the site is anchored on (25 Oct 2026,
    bug 22 of claude/full-review-2026-10-25.md: date.today() on the CI runner
    is UTC, so the 00:10Z build in summer anchored on yesterday's UK date).
    Matches daylist.py and groupings.py. Without zoneinfo, falls back to the
    local date."""
    if _ZoneInfo is None:
        return date.today()
    now = now or datetime.now(_ZoneInfo("UTC"))
    return now.astimezone(_ZoneInfo("Europe/London")).date()

# ---------------------------------------------------------------------------
# League strength coefficients.
#
# Scale: expected goal-scoring quality of an average side in that competition,
# relative to the Premier League (1.00). Used for two things only:
#   - moving a promoted/relegated team's rating into its new division
#   - comparing teams across competitions
#
# THESE ARE HAND-SET PRIORS AND THEY ARE THE WEAKEST PART OF THE MODEL.
# See README "Calibrating league strength" for how to replace them with values
# fitted from European competition results.
# ---------------------------------------------------------------------------
LEAGUES = {
    "en.1": {"iso": "eng", "short": "EPL", "name": "Premier League",   "country": "England",     "tier": 1, "strength": 1.00, "order": 1},
    "en.2": {"iso": "eng", "short": "CHA", "name": "Championship",     "country": "England",     "tier": 2, "strength": 0.78, "order": 2},
    "en.3": {"iso": "eng", "short": "LG1", "name": "League One",       "country": "England",     "tier": 3, "strength": 0.66, "order": 3},
    "en.4": {"iso": "eng", "short": "LG2", "name": "League Two",       "country": "England",     "tier": 4, "strength": 0.58, "order": 4},
    "en.5": {"iso": "eng", "short": "NLG", "name": "National League", "country": "England", "tier": 5, "strength": 0.50, "order": 4.5},
    "en.6n": {"iso": "eng", "short": "NLN", "name": "National League North", "country": "England", "tier": 6, "strength": 0.42, "order": 174, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "en.6s": {"iso": "eng", "short": "NLS", "name": "National League South", "country": "England", "tier": 6, "strength": 0.42, "order": 175, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    # Step 3 of the National League System, from API-Football (sources.AF),
    # 30 Sep 2026. Strength 0.35 continues the step-down from NLN/NLS (0.42);
    # it only matters in cup ties and for a promoted or relegated club's
    # carried rating, and is a starting value, not a fitted one.
    "en.7sc": {"iso": "eng", "short": "SLC", "name": "Southern League Premier Central", "country": "England", "tier": 7, "strength": 0.35, "order": 176, "season": "2026-27", "prev": ["2025-26", "2024-25"]},
    "en.7ss": {"iso": "eng", "short": "SLS", "name": "Southern League Premier South", "country": "England", "tier": 7, "strength": 0.35, "order": 177, "season": "2026-27", "prev": ["2025-26", "2024-25"]},
    "en.7i": {"iso": "eng", "short": "ISP", "name": "Isthmian League Premier", "country": "England", "tier": 7, "strength": 0.35, "order": 178, "season": "2026-27", "prev": ["2025-26", "2024-25"]},
    "en.7n": {"iso": "eng", "short": "NPL", "name": "Northern Premier League", "country": "England", "tier": 7, "strength": 0.35, "order": 179, "season": "2026-27", "prev": ["2025-26", "2024-25"]},
    "sco.1": {"iso": "sct", "short": "SPL", "name": "Premiership",      "country": "Scotland",    "tier": 1, "strength": 0.76, "order": 5},
    "es.1": {"iso": "esp", "short": "LAL", "name": "La Liga",          "country": "Spain",       "tier": 1, "strength": 0.99, "order": 6},
    "es.2": {"iso": "esp", "short": "LA2", "name": "LaLiga 2",         "country": "Spain",       "tier": 2, "strength": 0.76, "order": 7},
    "es.3": {"iso": "esp", "short": "RFEF","name": "Primera RFEF",    "country": "Spain",       "tier": 3, "strength": 0.60, "order": 220, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "de.1": {"iso": "deu", "short": "BUN", "name": "Bundesliga",       "country": "Germany",     "tier": 1, "strength": 0.97, "order": 8},
    "de.2": {"iso": "deu", "short": "BU2", "name": "2. Bundesliga",    "country": "Germany",     "tier": 2, "strength": 0.76, "order": 9},
    "it.1": {"iso": "ita", "short": "SEA", "name": "Serie A",          "country": "Italy",       "tier": 1, "strength": 0.97, "order": 10},
    "it.2": {"iso": "ita", "short": "SEB", "name": "Serie B",          "country": "Italy",       "tier": 2, "strength": 0.75, "order": 11},
    "fr.1": {"iso": "fra", "short": "FR1", "name": "Ligue 1",          "country": "France",      "tier": 1, "strength": 0.93, "order": 12},
    "fr.2": {"iso": "fra", "short": "FR2", "name": "Ligue 2",          "country": "France",      "tier": 2, "strength": 0.73, "order": 13},
    "nl.1": {"iso": "nld", "short": "ERE", "name": "Eredivisie",       "country": "Netherlands", "tier": 1, "strength": 0.86, "order": 14},
    "pt.1": {"iso": "prt", "short": "PRI", "name": "Primeira Liga",    "country": "Portugal",    "tier": 1, "strength": 0.87, "order": 15},
    "be.1": {"iso": "bel", "short": "BEL", "name": "Pro League",       "country": "Belgium",     "tier": 1, "strength": 0.82, "order": 16},
    "tr.1": {"iso": "tur", "short": "SUP", "name": "Super Lig",        "country": "Turkey",      "tier": 1, "strength": 0.82, "order": 17},
    "at.1": {"iso": "aut", "short": "AUT", "name": "Bundesliga",       "country": "Austria",     "tier": 1, "strength": 0.78, "order": 18},
    "gr.1": {"iso": "grc", "short": "GRE", "name": "Super League",     "country": "Greece",      "tier": 1, "strength": 0.78, "order": 19},
    # Calendar-year season, so it carries its own season strings. It is also the
    # only competition here that is mid-campaign, which makes it the one place
    # you can watch the current-season blend actually doing something.
    "br.1": {"iso": "bra", "short": "BRA", "name": "Serie A",          "country": "Brazil",      "tier": 1, "strength": 0.84, "order": 20,
             "season": "2026", "prev": ["2025", "2024"]},

    # Cup competitions. A cup has no league table of its own, so it has no
    # strength of its own either: every side is rated from its own division and
    # the two are converted into a shared frame (see cup_match). "cup": True is
    # what tells the builder to do that.
    #
    # openfootball has not published 2026/27 cup schedules yet, so these resolve
    # to nothing today and the competitions simply do not appear. They will
    # switch themselves on the first day a schedule lands, with no code change.
    "en.fa":  {"iso": "eng", "short": "FAC", "name": "FA Cup",           "country": "England", "tier": 1, "strength": 0.92, "order": 21, "cup": True},
    "en.lc":  {"iso": "eng", "short": "EFL", "name": "League Cup",       "country": "England", "tier": 1, "strength": 0.90, "order": 22, "cup": True},
    "es.cup": {"iso": "esp", "short": "CDR", "name": "Copa del Rey",     "country": "Spain",   "tier": 1, "strength": 0.92, "order": 23, "cup": True},
    "de.cup": {"iso": "deu", "short": "DFB", "name": "DFB-Pokal",        "country": "Germany", "tier": 1, "strength": 0.91, "order": 24, "cup": True},
    "it.cup": {"iso": "ita", "short": "CIT", "name": "Coppa Italia",     "country": "Italy",   "tier": 1, "strength": 0.91, "order": 25, "cup": True},
    "eu.clq": {"iso": "eur", "short": "UCLQ","name": "Champions League qualifying", "country": "Europe", "tier": 1, "strength": 0.88, "order": 26, "cup": True},
    "eu.cl":  {"iso": "eur", "short": "UCL", "name": "Champions League", "country": "Europe",  "tier": 1, "strength": 1.05, "order": 27, "cup": True},
    "eu.elq": {"iso": "eur", "short": "UELQ","name": "Europa League qualifying",     "country": "Europe", "tier": 1, "strength": 0.82, "order": 28, "cup": True},
    "eu.el":  {"iso": "eur", "short": "UEL", "name": "Europa League",    "country": "Europe",  "tier": 1, "strength": 0.95, "order": 29, "cup": True},
    "eu.ecq": {"iso": "eur", "short": "UECQ","name": "Conference qualifying",        "country": "Europe", "tier": 1, "strength": 0.76, "order": 30, "cup": True},
    "eu.ec":  {"iso": "eur", "short": "UECL","name": "Conference League","country": "Europe",  "tier": 1, "strength": 0.84, "order": 31, "cup": True},

    # More domestic cups, same shared-frame mechanism as the five above: no
    # rating of their own, each side priced from its own division. These are
    # the safest possible additions — every club in them is already rated
    # from a league this build has covered for months — and only need a
    # fixture source. "por.cup" fills the one Douglas asked for by name.
    "fr.cup": {"iso": "fra", "short": "CDF", "name": "Coupe de France",  "country": "France",  "tier": 1, "strength": 0.89, "order": 32, "cup": True, "live": True},
    "nl.cup": {"iso": "nld", "short": "KNV", "name": "KNVB Beker",       "country": "Netherlands", "tier": 1, "strength": 0.83, "order": 33, "cup": True, "live": True},
    "pt.cup": {"iso": "prt", "short": "TDP", "name": "Taça de Portugal", "country": "Portugal", "tier": 1, "strength": 0.84, "order": 34, "cup": True, "live": True},
    "be.cup": {"iso": "bel", "short": "BCP", "name": "Belgian Cup",      "country": "Belgium",  "tier": 1, "strength": 0.79, "order": 35, "cup": True, "live": True},
    "tr.cup": {"iso": "tur", "short": "TKP", "name": "Türkiye Kupası",   "country": "Turkey",   "tier": 1, "strength": 0.79, "order": 36, "cup": True, "live": True},
    "sco.cup":{"iso": "sct", "short": "SCP", "name": "Scottish Cup",     "country": "Scotland", "tier": 1, "strength": 0.73, "order": 37, "cup": True, "live": True},
    "at.cup": {"iso": "aut", "short": "OFB", "name": "ÖFB-Cup",          "country": "Austria",  "tier": 1, "strength": 0.75, "order": 38, "cup": True, "live": True},
    "gr.cup": {"iso": "grc", "short": "GRC", "name": "Greek Cup",        "country": "Greece",   "tier": 1, "strength": 0.75, "order": 39, "cup": True, "live": True},
    "es.copafed": {"iso": "esp", "short": "CDF", "name": "Copa Federación", "country": "Spain", "tier": 1, "strength": 0.52, "order": 221, "cup": True, "live": True},
    "cze.cup": {"iso": "cze", "short": "MOL", "name": "Czech Cup", "country": "Czechia", "tier": 1, "strength": 0.66, "order": 222, "cup": True, "live": True},

    # ---------------------------------------------------------------------
    # Competitions openfootball does not publish at all.
    #
    # Its current-season coverage stops at ten European leagues plus Brazil.
    # Everything below is fetched from the live source instead, for fixtures
    # AND for the past season that produces the ratings — see backfill.py,
    # which walks the live scoreboard date by date and caches a season into
    # history/ so the daily build never has to.
    #
    # A competition here with no cached history and no live answer resolves to
    # nothing and simply does not appear, exactly as an unpublished cup does.
    # That is deliberate: an unverified slug must never break the board.
    #
    # "live": True marks a competition with no openfootball path at all.
    # ---------------------------------------------------------------------

    # North and Central America. MLS runs a calendar year; Liga MX splits its
    # year into Apertura and Clausura, which the live source reports as one
    # season, so it is treated as a split-year league.
    "us.1":  {"iso": "usa", "short": "MLS", "name": "Major League Soccer", "country": "USA", "tier": 1, "strength": 0.72, "order": 80, "season": "2026", "prev": ["2025", "2024"], "live": True, "games": 34},
    "us.2":  {"iso": "usa", "short": "USL", "name": "USL Championship", "country": "USA", "tier": 2, "strength": 0.60, "order": 81, "season": "2026", "prev": ["2025", "2024"], "live": True, "games": 30},
    "mx.1":  {"iso": "mex", "short": "MEX", "name": "Liga MX", "country": "Mexico", "tier": 1, "strength": 0.76, "order": 82, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},

    # South America. Every one of these runs a calendar year.
    "ar.1":  {"iso": "arg", "short": "ARG", "name": "Liga Profesional", "country": "Argentina", "tier": 1, "strength": 0.82, "order": 83, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "br.2":  {"iso": "bra", "short": "BR2", "name": "Serie B", "country": "Brazil", "tier": 2, "strength": 0.66, "order": 84, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "co.1":  {"iso": "col", "short": "COL", "name": "Primera A", "country": "Colombia", "tier": 1, "strength": 0.72, "order": 85, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "cl.1":  {"iso": "chl", "short": "CHI", "name": "Primera División", "country": "Chile", "tier": 1, "strength": 0.68, "order": 86, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "uy.1":  {"iso": "ury", "short": "URU", "name": "Primera División", "country": "Uruguay", "tier": 1, "strength": 0.68, "order": 87, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "pe.1":  {"iso": "per", "short": "PER", "name": "Liga 1", "country": "Peru", "tier": 1, "strength": 0.62, "order": 88, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "ec.1":  {"iso": "ecu", "short": "ECU", "name": "Liga Pro", "country": "Ecuador", "tier": 1, "strength": 0.66, "order": 89, "season": "2026", "prev": ["2025", "2024"], "live": True},

    # Continental cups. Same cross-competition problem as the UEFA ties: both
    # sides are rated against different averages, so these are priced through
    # the shared-frame conversion and flagged.
    "sa.lib": {"iso": "sam", "short": "LIB", "name": "Copa Libertadores", "country": "South America", "tier": 1, "strength": 0.84, "order": 90, "cup": True, "live": True},
    "sa.sud": {"iso": "sam", "short": "SUD", "name": "Copa Sudamericana", "country": "South America", "tier": 1, "strength": 0.74, "order": 91, "cup": True, "live": True},
    "na.ccc": {"iso": "ccf", "short": "CCC", "name": "Champions Cup", "country": "CONCACAF", "tier": 1, "strength": 0.74, "order": 92, "cup": True, "live": True},

    # Asia and the Pacific. Japan, Korea and China run calendar years; the
    # A-League and the Gulf leagues run October to May.
    "jp.1":  {"iso": "jpn", "short": "J1", "name": "J1 League", "country": "Japan", "tier": 1, "strength": 0.74, "order": 93, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "kr.1":  {"iso": "kor", "short": "KL1", "name": "K League 1", "country": "South Korea", "tier": 1, "strength": 0.72, "order": 94, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "cn.1":  {"iso": "chn", "short": "CSL", "name": "Super League", "country": "China", "tier": 1, "strength": 0.66, "order": 95, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "au.1":  {"iso": "aus", "short": "ALG", "name": "A-League", "country": "Australia", "tier": 1, "strength": 0.68, "order": 96, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "sa.1":  {"iso": "sau", "short": "SPL", "name": "Pro League", "country": "Saudi Arabia", "tier": 1, "strength": 0.78, "order": 97, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "ae.1":  {"iso": "are", "short": "UAE", "name": "Pro League", "country": "UAE", "tier": 1, "strength": 0.64, "order": 98, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "in.1":  {"iso": "ind", "short": "ISL", "name": "Super League", "country": "India", "tier": 1, "strength": 0.54, "order": 99, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},

    # Europe, the ones openfootball never had a current-season file for.
    "ch.1":  {"iso": "che", "short": "SUI", "name": "Super League", "country": "Switzerland", "tier": 1, "strength": 0.78, "order": 100, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "ru.1":  {"iso": "rus", "short": "RUS", "name": "Premier League", "country": "Russia", "tier": 1, "strength": 0.76, "order": 101, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "pt.2":  {"iso": "prt", "short": "PR2", "name": "Liga Portugal 2", "country": "Portugal", "tier": 2, "strength": 0.62, "order": 102, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "nl.2":  {"iso": "nld", "short": "ER2", "name": "Eerste Divisie", "country": "Netherlands", "tier": 2, "strength": 0.62, "order": 103, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "de.3":  {"iso": "deu", "short": "BU3", "name": "3. Liga", "country": "Germany", "tier": 3, "strength": 0.62, "order": 104, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "sco.2": {"iso": "sct", "short": "SC2", "name": "Championship", "country": "Scotland", "tier": 2, "strength": 0.58, "order": 105, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},

    # Rating sources. These leagues carry a rating so their clubs can be priced
    # in Europe. Those with a live slug also show their own fixtures; the rest
    # stay history-only because nothing publishes their schedule.
    "nor.1": {"iso": "nor", "short": "NOR", "name": "Eliteserien", "country": "Norway", "tier": 1, "strength": 0.74, "order": 40, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "cze.1": {"iso": "cze", "short": "CZE", "name": "First League", "country": "Czechia", "tier": 1, "strength": 0.75, "order": 41, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "pol.1": {"iso": "pol", "short": "POL", "name": "Ekstraklasa", "country": "Poland", "tier": 1, "strength": 0.72, "order": 42, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "dnk.1": {"iso": "dnk", "short": "DEN", "name": "Superliga", "country": "Denmark", "tier": 1, "strength": 0.76, "order": 43, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "swe.1": {"iso": "swe", "short": "SWE", "name": "Allsvenskan", "country": "Sweden", "tier": 1, "strength": 0.72, "order": 44, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "ukr.1": {"iso": "ukr", "short": "UKR", "name": "Premier League", "country": "Ukraine", "tier": 1, "strength": 0.73, "order": 45, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "srb.1": {"iso": "srb", "short": "SRB", "name": "SuperLiga", "country": "Serbia", "tier": 1, "strength": 0.7, "order": 46, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "hrv.1": {"iso": "hrv", "short": "CRO", "name": "HNL", "country": "Croatia", "tier": 1, "strength": 0.73, "order": 47, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "rou.1": {"iso": "rou", "short": "ROU", "name": "Liga I", "country": "Romania", "tier": 1, "strength": 0.68, "order": 48, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "cyp.1": {"iso": "cyp", "short": "CYP", "name": "First Division", "country": "Cyprus", "tier": 1, "strength": 0.7, "order": 49, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "hun.1": {"iso": "hun", "short": "HUN", "name": "NB I", "country": "Hungary", "tier": 1, "strength": 0.65, "order": 50, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "bgr.1": {"iso": "bgr", "short": "BUL", "name": "First League", "country": "Bulgaria", "tier": 1, "strength": 0.65, "order": 51, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "svk.1": {"iso": "svk", "short": "SVK", "name": "Super Liga", "country": "Slovakia", "tier": 1, "strength": 0.64, "order": 52, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "svn.1": {"iso": "svn", "short": "SVN", "name": "PrvaLiga", "country": "Slovenia", "tier": 1, "strength": 0.64, "order": 53, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "isr.1": {"iso": "isr", "short": "ISR", "name": "Ligat ha'Al", "country": "Israel", "tier": 1, "strength": 0.7, "order": 54, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "fin.1": {"iso": "fin", "short": "FIN", "name": "Veikkausliiga", "country": "Finland", "tier": 1, "strength": 0.6, "order": 55, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "irl.1": {"iso": "irl", "short": "IRL", "name": "Premier Division", "country": "Ireland", "tier": 1, "strength": 0.58, "order": 56, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "isl.1": {"iso": "isl", "short": "ISL", "name": "Besta deild", "country": "Iceland", "tier": 1, "strength": 0.56, "order": 57, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "bih.1": {"iso": "bih", "short": "BIH", "name": "Premijer Liga", "country": "Bosnia", "tier": 1, "strength": 0.58, "order": 58, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "alb.1": {"iso": "alb", "short": "ALB", "name": "Kategoria Superiore", "country": "Albania", "tier": 1, "strength": 0.56, "order": 59, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "arm.1": {"iso": "arm", "short": "ARM", "name": "Premier League", "country": "Armenia", "tier": 1, "strength": 0.54, "order": 60, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "geo.1": {"iso": "geo", "short": "GEO", "name": "Erovnuli Liga", "country": "Georgia", "tier": 1, "strength": 0.56, "order": 61, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "ltu.1": {"iso": "ltu", "short": "LTU", "name": "A Lyga", "country": "Lithuania", "tier": 1, "strength": 0.52, "order": 62, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "lva.1": {"iso": "lva", "short": "LVA", "name": "Virsliga", "country": "Latvia", "tier": 1, "strength": 0.5, "order": 63, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "est.1": {"iso": "est", "short": "EST", "name": "Meistriliiga", "country": "Estonia", "tier": 1, "strength": 0.5, "order": 64, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "mkd.1": {"iso": "mkd", "short": "MKD", "name": "First League", "country": "North Macedonia", "tier": 1, "strength": 0.54, "order": 65, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "mne.1": {"iso": "mne", "short": "MNE", "name": "First League", "country": "Montenegro", "tier": 1, "strength": 0.52, "order": 66, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "aze.1": {"iso": "aze", "short": "AZE", "name": "Premyer Liqa", "country": "Azerbaijan", "tier": 1, "strength": 0.6, "order": 67, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "blr.1": {"iso": "blr", "short": "BLR", "name": "Vysshaya Liga", "country": "Belarus", "tier": 1, "strength": 0.56, "order": 68, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "mda.1": {"iso": "mda", "short": "MDA", "name": "Super Liga", "country": "Moldova", "tier": 1, "strength": 0.52, "order": 69, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "nir.1": {"iso": "nir", "short": "NIR", "name": "Premiership", "country": "Northern Ireland", "tier": 1, "strength": 0.5, "order": 70, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "wal.1": {"iso": "wal", "short": "WAL", "name": "Cymru Premier", "country": "Wales", "tier": 1, "strength": 0.46, "order": 71, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "fro.1": {"iso": "fro", "short": "FRO", "name": "Betrideildin", "country": "Faroe Islands", "tier": 1, "strength": 0.44, "order": 72, "season": "2026", "prev": ['2025', '2024'], "live": True},
    "lux.1": {"iso": "lux", "short": "LUX", "name": "National Division", "country": "Luxembourg", "tier": 1, "strength": 0.46, "order": 73, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},
    "mlt.1": {"iso": "mlt", "short": "MLT", "name": "Premier League", "country": "Malta", "tier": 1, "strength": 0.46, "order": 74, "season": "2026-27", "prev": ['2025-26', '2024-25'], "live": True},

    # New countries. Strengths are estimates in the same spirit as every
    # other hand-set coefficient here (see the note at the top of this
    # file) — a starting point, not a measurement, until enough
    # cross-competition ties exist to fit them properly.
    "and.1": {"iso": "and", "short": "AND", "name": "Primera Divisió", "country": "Andorra", "tier": 1, "strength": 0.38, "order": 150, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "ago.1": {"iso": "ago", "short": "ANG", "name": "Girabola", "country": "Angola", "tier": 1, "strength": 0.55, "order": 151, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "eg.1":  {"iso": "egy", "short": "EGY", "name": "Premier League", "country": "Egypt", "tier": 1, "strength": 0.62, "order": 152, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "ma.1":  {"iso": "mar", "short": "MAR", "name": "Botola Pro", "country": "Morocco", "tier": 1, "strength": 0.60, "order": 153, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "tn.1":  {"iso": "tun", "short": "TUN", "name": "Ligue Professionnelle 1", "country": "Tunisia", "tier": 1, "strength": 0.56, "order": 154, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "za.1":  {"iso": "zaf", "short": "RSA", "name": "Premiership", "country": "South Africa", "tier": 1, "strength": 0.58, "order": 155, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "qa.1":  {"iso": "qat", "short": "QAT", "name": "Stars League", "country": "Qatar", "tier": 1, "strength": 0.66, "order": 156, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "th.1":  {"iso": "tha", "short": "THA", "name": "Thai League 1", "country": "Thailand", "tier": 1, "strength": 0.60, "order": 157, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "py.1":  {"iso": "pry", "short": "PAR", "name": "División Profesional", "country": "Paraguay", "tier": 1, "strength": 0.64, "order": 158, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "bo.1":  {"iso": "bol", "short": "BOL", "name": "División Profesional", "country": "Bolivia", "tier": 1, "strength": 0.56, "order": 159, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "ve.1":  {"iso": "ven", "short": "VEN", "name": "Primera División", "country": "Venezuela", "tier": 1, "strength": 0.58, "order": 160, "season": "2026", "prev": ["2025", "2024"], "live": True},
    "cr.1":  {"iso": "crc", "short": "CRC", "name": "Primera División", "country": "Costa Rica", "tier": 1, "strength": 0.62, "order": 161, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "hn.1":  {"iso": "hnd", "short": "HON", "name": "Liga Nacional", "country": "Honduras", "tier": 1, "strength": 0.58, "order": 162, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},

    # Women's football. Started with the two competitions with the deepest,
    # most consistent ESPN coverage rather than every one that exists — a
    # thin, gappy source produces confident-looking numbers off nothing,
    # which is the exact failure mode data-integrity.md is written about.
    # Say the word and Liga F, the Frauen-Bundesliga, D1 Arkema or the
    # Women's Champions League can go in the same way.
    "en.w1": {"iso": "eng", "short": "WSL", "name": "Women's Super League", "country": "England", "tier": 1, "strength": 0.70, "order": 163, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "us.w1": {"iso": "usa", "short": "NWS", "name": "NWSL", "country": "USA", "tier": 1, "strength": 0.72, "order": 164, "season": "2026", "prev": ["2025", "2024"], "live": True},

    # More women's leagues, added so the Women's Champions League (uwcl,
    # below) has more than two countries' worth of clubs to actually rate —
    # otherwise most of its ties would come back unrated.
    "de.w1": {"iso": "deu", "short": "FBL", "name": "Frauen-Bundesliga", "country": "Germany", "tier": 1, "strength": 0.68, "order": 165, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "es.w1": {"iso": "esp", "short": "LGF", "name": "Liga F", "country": "Spain", "tier": 1, "strength": 0.70, "order": 166, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "it.w1": {"iso": "ita", "short": "SAF", "name": "Serie A Femminile", "country": "Italy", "tier": 1, "strength": 0.62, "order": 167, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "fr.w1": {"iso": "fra", "short": "D1A", "name": "D1 Arkema", "country": "France", "tier": 1, "strength": 0.64, "order": 168, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "se.w1": {"iso": "swe", "short": "DAM", "name": "Damallsvenskan", "country": "Sweden", "tier": 1, "strength": 0.60, "order": 169, "season": "2026", "prev": ["2025", "2024"], "live": True},

    "uwcl": {"iso": "eur", "short": "UWCL", "name": "Women's Champions League", "country": "Europe", "tier": 1, "strength": 0.80, "order": 170, "cup": True, "live": True},
    "en.w2": {"iso": "eng", "short": "WCH", "name": "Women's Championship", "country": "England", "tier": 2, "strength": 0.55, "order": 171, "season": "2026-27", "prev": ["2025-26", "2024-25"], "live": True},
    "en.w.cup": {"iso": "eng", "short": "WLC", "name": "Women's League Cup", "country": "England", "tier": 1, "strength": 0.66, "order": 172, "cup": True, "live": True},
    "sco.challenge": {"iso": "sct", "short": "SCC", "name": "Scottish Challenge Cup", "country": "Scotland", "tier": 1, "strength": 0.55, "order": 173, "cup": True, "live": True},
    "afc.cl":  {"iso": "fifa", "short": "ACL", "name": "AFC Champions League Elite", "country": "Asia", "tier": 1, "strength": 0.62, "order": 210, "cup": True, "live": True},
    "caf.cl":  {"iso": "fifa", "short": "CCL", "name": "CAF Champions League", "country": "Africa", "tier": 1, "strength": 0.58, "order": 211, "cup": True, "live": True},
    "br.cup":  {"iso": "bra", "short": "CDB", "name": "Copa do Brasil", "country": "Brazil", "tier": 1, "strength": 0.84, "order": 212, "cup": True, "live": True},
    "efl.trophy": {"iso": "eng", "short": "EFT", "name": "EFL Trophy", "country": "England", "tier": 3, "strength": 0.62, "order": 223, "cup": True, "live": True},
    # FA Cup qualifying rounds (6 Oct 2026, Douglas). Entrants run from step 1
    # (National League, joining at the fourth qualifying round) down to step 6;
    # the frame sits at steps 1-2. Steps 4 and below have no rating here, so
    # their ties are dropped at the unrated gate rather than guessed.
    "en.faq": {"iso": "eng", "short": "FAQ", "name": "FA Cup qualifying", "country": "England", "tier": 6, "strength": 0.42, "order": 224, "cup": True, "live": True},
    "cl.cup":  {"iso": "chi", "short": "CDC", "name": "Copa Chile", "country": "Chile", "tier": 1, "strength": 0.68, "order": 224, "cup": True, "live": True},
    "py.cup":  {"iso": "par", "short": "CDP", "name": "Copa Paraguay", "country": "Paraguay", "tier": 1, "strength": 0.64, "order": 225, "cup": True, "live": True},
    "dk.w1":   {"iso": "dnk", "short": "DEL", "name": "Elitedivisionen", "country": "Denmark", "tier": 1, "strength": 0.58, "order": 226, "live": True},
    "ar.cup":  {"iso": "arg", "short": "CDA", "name": "Copa Argentina", "country": "Argentina", "tier": 1, "strength": 0.82, "order": 213, "cup": True, "live": True},

    # International football. No single country to hang a competition flag
    # on — both sides bring their own — which the site's row template
    # doesn't yet have a slot for; see the note where fixtures get priced in
    # build.py. Ratings come from international.json (tune_international.py),
    # not from a domestic table, so these carry "international": True instead
    # of "cup" and skip team_block entirely.
    "wc.q.uefa":    {"name": "World Cup qualifying (UEFA)",     "short": "WCQU", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 200, "international": True, "live": True},
    "wc.q.conmebol":{"name": "World Cup qualifying (CONMEBOL)", "short": "WCQS", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 201, "international": True, "live": True},
    "wc.q.concacaf":{"name": "World Cup qualifying (CONCACAF)", "short": "WCQC", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 202, "international": True, "live": True},
    "wc.q.caf":     {"name": "World Cup qualifying (CAF)",      "short": "WCQA", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 203, "international": True, "live": True},
    "wc.q.afc":     {"name": "World Cup qualifying (AFC)",      "short": "WCQF", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 204, "international": True, "live": True},
    "wc.q.ofc":     {"name": "World Cup qualifying (OFC)",      "short": "WCQO", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 214, "international": True, "live": True},
    "afc.q":        {"name": "AFC Asian Cup qualifying",        "short": "ACQ",  "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 215, "international": True, "live": True},
    "concacaf.gold.q": {"name": "Gold Cup qualifying",          "short": "GLDQ", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 216, "international": True, "live": True},
    "afcon.q":      {"name": "Africa Cup of Nations qualifying","short": "ACNQ", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 208, "international": True, "live": True},
    "u21.uefa.q":   {"name": "UEFA U21 Championship qualifying","short": "U21Q", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 209, "international": True, "ageProxy": True, "live": True},
    "uefa.nations": {"name": "UEFA Nations League",             "short": "UNL",  "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 205, "international": True, "live": True},
    "concacaf.nations": {"name": "CONCACAF Nations League",     "short": "CNL",  "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 206, "international": True, "live": True},
    "friendly":     {"name": "International friendly",          "short": "FR",   "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 207, "international": True, "live": True},

    # Youth internationals — priced only when the senior-rating gap is wide
    # enough to trust (see engine.age_power_gap), same mechanism as the U21
    # entry above, just generalised to work for any age band and either
    # gender now that women=True is a real option.
    "cosafa.u20":   {"name": "COSAFA U20 Cup",                   "short": "CU20", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 217, "international": True, "ageProxy": True, "live": True},
    "fifa.wwc.u20": {"name": "FIFA Women's U20 World Cup",       "short": "WU20", "iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 218, "international": True, "ageProxy": True, "women": True, "live": True},
    "asiangames":   {"name": "Asian Games football (U23)",       "short": "AGU23","iso": "fifa", "country": "International", "tier": 1, "strength": 1.0, "order": 219, "international": True, "ageProxy": True, "live": True},
}

# Which pool a club may be looked up in (build.domestic_of). Until 30 Sep 2026
# every club name resolved through one shared pool, so a Women's Champions
# League "Barcelona" landed on Ecuador's men's Barcelona SC and Roma women on
# men's Serie A, and whichever league came last won any name clash. A club is
# now resolved only among leagues of the same gender, and for a cup, of the
# cup's own country or continent.
WOMEN_CODES = {c for c, m in LEAGUES.items()
               if m.get("women") or ".w" in c or "women" in m["name"].lower()}
_CONFED = {
    "Europe": {"eng", "sct", "esp", "deu", "ita", "fra", "nld", "prt", "bel", "tur", "aut", "grc",
               "che", "rus", "nor", "cze", "pol", "dnk", "swe", "ukr", "srb", "hrv", "rou", "cyp",
               "hun", "bgr", "svk", "svn", "isr", "fin", "irl", "isl", "bih", "alb", "arm", "geo",
               "ltu", "lva", "est", "mkd", "mne", "aze", "blr", "mda", "nir", "wal", "fro", "lux",
               "mlt", "and"},
    "South America": {"bra", "arg", "col", "chl", "ury", "per", "ecu", "pry", "bol", "ven"},
    "CONCACAF": {"usa", "mex", "crc", "hnd"},
    "Asia": {"jpn", "kor", "chn", "aus", "sau", "are", "ind", "qat", "tha"},
    "Africa": {"ago", "egy", "mar", "tun", "zaf"},
}


def eligible_league(src, comp):
    """Whether a club rated in league `src` can be the club of that name in
    competition `comp`: same gender, and for a cup the cup's own country or
    confederation."""
    if (src in WOMEN_CODES) != (comp in WOMEN_CODES):
        return False
    cm, sm = LEAGUES[comp], LEAGUES[src]
    if not cm.get("cup"):
        return True
    if cm["country"] in _CONFED:
        return src not in FLAG_ONLY and sm.get("iso") in _CONFED[cm["country"]]
    return canon_country(sm["country"]) == canon_country(cm["country"])

# API-Football's wider coverage (30 Sep 2026, claude/data-expansion-plan.md).
# af-leagues.json lists every league that passed the discovery replay: priced
# walk-forward with the live calibration curve, it beat a baseline on 2025,
# and as a group its win picks at 75%+ landed 82.3% of 2,236 (2025) and 80.0%
# of 765 (2026). Duplicates of leagues already covered were dropped. Tier 2 and
# strength 0.5 are what the replay used; a flag shows only where the country
# already has one.
def _af_extra():
    import json as _j, os as _o
    p = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "af-leagues.json")
    try:
        return _j.load(open(p))
    except Exception:
        return []

AF_EXTRA = _af_extra()
# API-Football leagues that repeat a league already fed natively. The live build
# skips them so a fixture is never priced twice (4 Oct 2026: af.203 Super Lig
# doubled tr.1, with different ratings for the same match). Kept in LEAGUES so
# archived af.203 rows still grade. af.144 (Belgium) joined on 20 Nov 2026: be.1
# carries fixtures again (openfootball / ESPN), so 9 Pro League games sat in
# the 20 Nov archive twice, under different spellings and ratings. af.202
# (Tunisia) stays: tn.1 has no fixtures, so it is the sole source.
AF_DUPLICATES = {"af.203": "tr.1", "af.144": "be.1"}
_ISO_BY_COUNTRY = {m["country"]: m["iso"] for m in LEAGUES.values()
                   if m.get("iso") and m["iso"] != "fifa"}

# API-Football spells a few countries differently from the rest of LEAGUES
# ("Macedonia" v "North Macedonia"). A cup only looks its clubs up in its own
# country (eligible_league), so both spellings must land on one name.
COUNTRY_ALIASES = {"Macedonia": "North Macedonia", "United Arab Emirates": "UAE",
                   "Czech Republic": "Czechia", "Korea Republic": "South Korea",
                   "Usa": "USA", "Bosnia And Herzegovina": "Bosnia",
                   "Bosnia and Herzegovina": "Bosnia", "Turkiye": "Turkey", "Türkiye": "Turkey"}


def canon_country(c):
    """One spelling per country: hyphens to spaces, then the alias table."""
    c = (c or "").replace("-", " ").strip()
    return COUNTRY_ALIASES.get(c, c)
# Flags for countries only API-Football covers (21 Nov 2026, Douglas: "Not all
# football games have the flag"): 82 wider leagues and their cups carried no
# iso, so their rows showed no flag. The sprite in index.html draws each of
# these (Guadeloupe as the French tricolour, under its own code). A country missing here (or a
# code the sprite lacks) still renders without a flag rather than an empty box,
# and tests/test_flags.py fails CI on either.
EXTRA_ISO = {
    "Algeria": "dza", "Antigua And Barbuda": "atg", "Burundi": "bdi", "Cambodia": "khm",
    "Cameroon": "cmr", "Canada": "can", "Eswatini": "swz", "Gabon": "gab", "Gambia": "gmb",
    "Guadeloupe": "glp", "Guinea": "gin", "Hong Kong": "hkg", "Indonesia": "idn", "Iran": "irn",
    "Iraq": "irq", "Jamaica": "jam", "Jordan": "jor", "Kazakhstan": "kaz", "Kenya": "ken",
    "Kuwait": "kwt", "Kyrgyzstan": "kgz", "Lebanon": "lbn", "Lesotho": "lso", "Malaysia": "mys",
    "Myanmar": "mmr", "New Zealand": "nzl", "Nicaragua": "nic", "Oman": "omn", "Palestine": "pse",
    "San Marino": "smr", "Senegal": "sen", "Somalia": "som", "Suriname": "sur", "Tajikistan": "tjk",
    "Tanzania": "tza", "Trinidad And Tobago": "tto", "Turkmenistan": "tkm", "Uganda": "uga",
    "Uzbekistan": "uzb", "Vietnam": "vnm", "Zambia": "zmb", "Zimbabwe": "zwe",
}


# Codes whose iso is for the flag only (21 Nov 2026): before then they carried
# none, and `eligible_league` reads iso for a continental cup's confederation,
# so a club rated in one of these leagues stays out of those cups as before.
FLAG_ONLY = set()


def iso_of(country, code=None, canon=False):
    """The flag code for a country, or "". `canon` (cups) reads the country
    under its canonical spelling, as cups always did; a code given a flag it
    would not have had before joins FLAG_ONLY."""
    c = canon_country(country)
    old = _ISO_CANON.get(c) if canon else _ISO_BY_COUNTRY.get(country)
    if old:
        return old
    new = _ISO_CANON.get(c) or EXTRA_ISO.get(c) or EXTRA_ISO.get(country) or ""
    if new and code:
        FLAG_ONLY.add(code)
    return new


_ISO_CANON = {canon_country(k): v for k, v in _ISO_BY_COUNTRY.items()}
for _i, _e in enumerate(AF_EXTRA):
    LEAGUES[_e["code"]] = {"iso": iso_of(_e["country"], _e["code"]), "short": _e["name"][:3].upper(),
                           "name": _e["name"], "country": _e["country"], "tier": 2, "strength": 0.5,
                           "order": 400 + _i, "season": _e["season"], "prev": _e["prev"], "afExtra": True}

# Domestic cups from API-Football (6 Oct 2026, Douglas: "all domestic cup
# competitions around the world"). The list is found by the build itself
# (sources.af_refresh_cups, one /leagues call) and kept in current/af-cups.json,
# which the deploy commits, so score.py can still name and grade an archived
# cup row after the cup has left the API's "current" list. Every cup here is
# board only (build.NO_LIST) until a replay earns it a Daily List place.
AF_CUPS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current", "af-cups.json")


def _cup_short(name):
    words = [w for w in re.split(r"[^\w]+", name) if w]
    s = "".join(w[0] for w in words if w[0].isalnum()).upper()
    return (s if len(s) >= 2 else name[:3].upper())[:4]


def cup_strength(country):
    """A cup is priced in a frame a little below its country's top flight,
    as the hand-set native cups are (FA Cup 0.92 v Premier League 1.0, Copa
    del Rey 0.92 v La Liga 0.99). A country with only API-Football leagues
    sits in their 0.5 frame."""
    tops = [m["strength"] for m in LEAGUES.values()
            if not m.get("cup") and not m.get("international") and not m.get("women")
            and m.get("tier") == 1 and not m.get("afExtra")
            and canon_country(m["country"]) == country]
    return round(max(tops) - 0.03, 2) if tops else 0.5


def register_cups(entries):
    """Add API-Football cups to LEAGUES. Idempotent; returns the codes added."""
    added = []
    for e in entries:
        code = e["code"]
        if code in LEAGUES:
            continue
        country = canon_country(e["country"])
        LEAGUES[code] = {"iso": iso_of(country, code, canon=True), "short": _cup_short(e["name"]),
                         "name": e["name"], "country": country, "tier": 1,
                         "strength": cup_strength(country), "order": 600 + int(e["id"]) % 10000,
                         "cup": True, "afCup": True, "season": str(e.get("season") or ""),
                         "afId": int(e["id"])}
        added.append(code)
    return added


def _af_cups():
    try:
        return json.load(open(AF_CUPS_FILE)).get("cups", [])
    except Exception:
        return []


AF_CUPS = register_cups(_af_cups())

# Premier League 2 (sources.af_refresh_u21, current/af-u21.json). Its strength
# against the senior game comes from current/u21-fit.json (build.fit_u21);
# with no passing fit, a U21 side is never priced against a senior club
# (build.u21_cup_ok) and its EFL Trophy ties stay off the board.
AF_U21_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current", "af-u21.json")
U21_FIT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current", "u21-fit.json")
U21_DEFAULT_STRENGTH = 0.35


def _season_label(year, split=True):
    return f"{year}-{str(year + 1)[2:]}" if split else str(year)


def u21_fit():
    try:
        with open(U21_FIT_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def register_u21(doc):
    fit = u21_fit()
    s_fit = fit.get("strength") if fit.get("pass") else None
    added = []
    for i, e in enumerate((doc or {}).get("leagues") or []):
        code = e["code"]
        if code in LEAGUES:
            continue
        cur = e.get("current") or (max(e["years"]) if e.get("years") else None)
        if not cur:
            continue
        prev = [_season_label(y) for y in sorted(e.get("years") or [], reverse=True) if y < cur][:2]
        LEAGUES[code] = {"iso": "eng", "short": "PL2", "name": e["name"], "country": "England",
                         "tier": 7, "strength": s_fit or U21_DEFAULT_STRENGTH, "order": 230 + i,
                         "season": _season_label(cur), "prev": prev, "afId": int(e["id"]),
                         "u21": True, "u21Fitted": s_fit is not None}
        added.append(code)
    return added


def _af_u21_doc():
    try:
        with open(AF_U21_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


AF_U21 = register_u21(_af_u21_doc())

# API-Football's own idea of each wider league's current season (25 Oct 2026,
# bug 5 of claude/full-review-2026-10-25.md). af-leagues.json was written once
# and 23 of its seasons had rolled: the finished season was fetched, nothing
# was flagged, the league just left the board. sources.af_refresh_seasons asks
# /leagues for seasons[].current (as af_refresh_cups does) and keeps the answer
# in current/af-seasons.json, which the deploy commits; apply_af_seasons sets
# each league's season and prev from it. The strings in af-leagues.json are
# the fallback when the API has not answered yet.
AF_SEASONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "current", "af-seasons.json")
AF_SEASON_CODES = set()      # codes whose season the API sets (AF_EXTRA and the AF_NEW top flights)


def season_label(year, split):
    return _season_label(int(year), split)


def season_prev(label, n=2):
    """The n seasons before a season string, in the same style."""
    y = int(label.split("-")[0])
    split = "-" in label
    return [season_label(y - k, split) for k in range(1, n + 1)]


def apply_af_seasons(doc):
    """Set season and prev on every league the document names, from the
    API's current season. Returns {code: (old season, new season)} for the
    ones that changed."""
    changed = {}
    for code, e in ((doc or {}).get("seasons") or {}).items():
        m = LEAGUES.get(code)
        if not m or m.get("cup") or m.get("u21") or not e.get("current"):
            continue
        split = e.get("split")
        if split is None:
            split = "-" in str(m.get("season", ""))
        new = season_label(e["current"], split)
        AF_SEASON_CODES.add(code)
        if new != m.get("season"):
            changed[code] = (m.get("season"), new)
        m["season"], m["prev"], m["seasonSource"] = new, season_prev(new), "api"
    return changed


def _af_seasons_doc():
    try:
        with open(AF_SEASONS_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


AF_SEASONS = _af_seasons_doc()
apply_af_seasons(AF_SEASONS)

# The season every competition is playing, derived from today's date
# (25 Oct 2026, bug 6 of claude/full-review-2026-10-25.md: 90 hand-written
# season strings, and the calendar-year leagues would have priced on last
# year's ratings from 1 Jan 2027 without a word). Split-year leagues roll on
# 1 July ("2026-27"); calendar-year leagues on 1 January ("2026"). The strings
# in LEAGUES now only say which kind a league is (a "season" with a hyphen is
# split-year, without one calendar-year, none at all is split-year like the
# global default); "calendar": True/False says it outright. Overrides, in
# order: a season the API set (seasonSource "api", apply_af_seasons), then
# "seasonFixed": True to keep a hand-written string as it is.
SPLIT_ROLL_MONTH = 7


def season_kind(code):
    """'split' or 'calendar'."""
    m = LEAGUES.get(code) or {}
    if "calendar" in m:
        return "calendar" if m["calendar"] else "split"
    s = str(m.get("season") or "")
    if re.fullmatch(r"\d{4}", s):
        return "calendar"
    return "split"


def current_season(code, today=None):
    """The season string competition `code` is playing on `today`."""
    today = today or date.today()
    m = LEAGUES.get(code) or {}
    if m.get("season") and (m.get("seasonSource") == "api" or m.get("seasonFixed")):
        return m["season"]
    if season_kind(code) == "calendar":
        return str(today.year)
    y = today.year if today.month >= SPLIT_ROLL_MONTH else today.year - 1
    return _season_label(y, True)


def prev_seasons(code, today=None):
    """The two seasons before the current one, in the same style."""
    return season_prev(current_season(code, today))


def roll_seasons(today=None):
    """Set season and prev on every league from today's date, honouring the
    overrides above. Cups and internationals carry no season of their own
    (the build gives them the global one). Returns {code: (old, new)}."""
    changed = {}
    for code, m in LEAGUES.items():
        if m.get("cup") or m.get("international") or m.get("u21") or m.get("ratingsOnly"):
            continue
        if "season" not in m and "calendar" not in m:
            continue                      # split-year on the global default
        new = current_season(code, today)
        if new != m.get("season"):
            changed[code] = (m.get("season"), new)
        m["season"] = new
        if m.get("seasonSource") != "api" and not m.get("seasonFixed"):
            m["prev"] = season_prev(new)
    return changed


SEASON_ROLLED = roll_seasons()

# Home advantage, expressed as multipliers on expected goals.
# Ratio HOME_MULT/AWAY_MULT ~ 1.33 reproduces the long-run English top-flight
# split of roughly 45% home / 26% draw / 29% away. Lower divisions run slightly
# higher (smaller crowds, worse pitches, but less travel-adjusted squad depth).
HOME_MULT = {1: 1.155, 2: 1.170, 3: 1.180, 4: 1.185, 5: 1.190, 6: 1.195, 7: 1.195}
AWAY_MULT = {1: 0.870, 2: 0.862, 3: 0.855, 4: 0.850, 5: 0.845, 6: 0.840, 7: 0.840}

# Pseudo-matches pulling a full season's rating toward league average. 6 until
# 29 Sep 2026; 4 lets this season's results count at face value sooner. Tested
# with the calibration curve refitted for each setting (the trap in
# claude/tuning-evidence.md): 2025/26 -0.0004 log loss, p(worse) 0.04;
# 2026/27 -0.0007, p(worse) 0.18 (789 fixtures; ESPN leagues not reachable
# from the session that ran it). A form-led model scored worse on both.
SHRINK_FULL_SEASON = 4.0

# Hard bounds on attack and defence. Across a completed season no side in any
# league covered here goes outside roughly 0.55-1.80, because a full campaign
# regresses everything. A one-match sample does not: a 5-0 win produced an
# attack rating of 4.10 and a defence rating of 0.00, which are not estimates
# of anything. The clamp is a backstop; the shrinkage below is the real fix.
ATT_BOUNDS = (0.45, 2.00)
DEF_BOUNDS = (0.50, 2.00)
SHRINK_ON_TRANSFER = 10.0  # extra pull applied when a team changes division
BLEND_K = 6.0              # current-season matches needed before new data outweighs the prior
FORM_MAX = 0.05            # hard cap on how much last-5 form may move expected goals
RHO = -0.06                # Dixon-Coles low-score correlation term
MAX_GOALS = 15   # was 10 until 25 Oct 2026: a 10x10 grid left up to 31% of the Poisson mass off it in lopsided ties (bug 21)

# Temperature. Raw Poisson output from season-aggregate ratings is measurably
# over-confident: in backtesting, matches priced at 90% came in around 77%.
# The ratings do not know about injuries, rotation, red cards or a keeper having
# the game of his life, so the true distribution is flatter than the model's.
# T > 1 flattens every probability toward the 1/3 line. Fitted on 2025-26; see
# backtest.py --tune. Re-fit whenever the league strength table changes.
TEMPERATURE = 1.15

# A single temperature applies the same correction to a 40% call and an 85% one,
# and measurement says those two need different corrections: the model is
# over-confident low down and under-confident at the top, so one constant
# flattens the confident calls it should be leaving alone.
#
# calibration.json, if present, replaces the constant with a straight line in
# raw confidence: T = a + b * (confidence - 0.45). Two parameters, because ten
# free per-band temperatures fit the training season better and generalise
# worse. It is written by tune.py and ONLY when the fit, made on the last
# completed season, also improves the current one, which tune.py has never
# fitted on. Delete the file and the shipped constant takes over again.
CALIBRATION = None
_cal_path = __import__("os").path.join(
    __import__("os").path.dirname(__import__("os").path.abspath(__file__)),
    "calibration.json")
if __import__("os").path.exists(_cal_path):
    try:
        _c = __import__("json").load(open(_cal_path))
        if isinstance(_c.get("a"), (int, float)) and isinstance(_c.get("b"), (int, float)):
            CALIBRATION = {"a": float(_c["a"]), "b": float(_c["b"])}
    except Exception:
        CALIBRATION = None

# home-advantage.json, if present, carries a home advantage for each league
# on top of its tier's (25 Oct 2026, Douglas: "home teams have an advantage
# ... set it up to learn from the results"). Each league's own home/away goal
# ratio in its last completed season, against its tier's default, raised to a
# strength k. Written by tools/model_ideas.py --fit-home in the weekly retune,
# like calibration.json, and ONLY when k fitted on the last completed season
# also improves the current one under the gates. Missing file or league: 1.0.
LEAGUE_HOME = {}
_ha_path = __import__("os").path.join(
    __import__("os").path.dirname(__import__("os").path.abspath(__file__)),
    "home-advantage.json")
if __import__("os").path.exists(_ha_path):
    try:
        _h = __import__("json").load(open(_ha_path))
        LEAGUE_HOME = {k: float(v) for k, v in (_h.get("leagues") or {}).items()
                       if isinstance(v, (int, float)) and 0.8 <= v <= 1.25}
    except Exception:
        LEAGUE_HOME = {}


def league_home(code):
    """(home, away) expected-goal factors for one league's own home advantage,
    (1.0, 1.0) unless home-advantage.json carries the league."""
    s = LEAGUE_HOME.get(code, 1.0)
    return s, 1.0 / s

# international.json / international-women.json, if present, carry
# attack/defence ratings for national teams — fitted by tune_international.py
# / tune_international_women.py from real match history the same way
# calibration.json is fitted by tune.py, and gated the same way: each only
# exists if a walk-forward check on matches never used to fit it actually
# passed. Missing file, or a team not in it, means "no rating" rather than a
# guess — build.py's international-fixture path treats that exactly like an
# unrated club: flagged, not invented.
def _load_international(filename):
    path = __import__("os").path.join(
        __import__("os").path.dirname(__import__("os").path.abspath(__file__)), filename)
    if not __import__("os").path.exists(path):
        return None
    try:
        d = __import__("json").load(open(path))
        if isinstance(d.get("ratings"), dict) and isinstance(d.get("mu"), (int, float)):
            return {"ratings": d["ratings"], "mu": float(d["mu"]),
                    "homeAdvantage": float(d["homeAdvantage"])}
    except Exception:
        pass
    return None

INTERNATIONAL = _load_international("international.json")
INTERNATIONAL_WOMEN = _load_international("international-women.json")


def international_rating(team, women=False):
    """A national team's (att, def) from international.json (or
    international-women.json), or None if the file is missing or the team
    isn't in it — same silent-if-absent contract as everything else that
    reads a tune-produced file."""
    pool = INTERNATIONAL_WOMEN if women else INTERNATIONAL
    if not pool:
        return None
    r = pool["ratings"].get(team)
    return (r["att"], r["def"]) if r else None


# Youth internationals (U20, U21, U23, whichever age band a competition
# uses) have no rating source of their own — no maintained public results
# dataset exists for youth football the way martj42's men's and women's
# senior datasets do, and a rating built without real match evidence behind
# it is exactly what this project doesn't ship (see tune_international.py's
# header). What senior ratings DO carry over, plausibly, is footballing
# infrastructure: a country with a much deeper playing base at senior level
# very likely has one at youth level too. That holds for a genuine gulf —
# Germany's set-up versus Malta's — and gets progressively less trustworthy
# as the gap narrows, since squad-by-squad variation at youth level can
# easily swamp a moderate senior-level edge.
#
# So: only surface a youth fixture where the senior gap is wide enough that
# the "different players, same footballing depth" argument is doing real
# work, not standing in for a genuine unknown. AGE_POWER_RATIO is a judgment
# call, not a fitted constant — there's no youth-level holdout to fit it
# against, for either gender. Real senior ratings for context (men's):
# Portugal v Wales sits at 2.4x, Malta v Northern Ireland at 2.8x — both
# held back deliberately; Germany v Malta at 7.8x, Latvia v Germany at 5.7x
# clear it easily. 3.0x draws the line somewhere defensible between those
# two clusters. Applied the same way regardless of age band or gender —
# there's no more evidence to calibrate one differently than another.
AGE_POWER_RATIO = 3.0

_AGE_TOKEN = __import__("re").compile(
    r"\s+(?:U-?\s?1[5-9]|U-?\s?2[0-9]|Under[\s-]?1[5-9]|Under[\s-]?2[0-9])$",
    __import__("re").IGNORECASE)
_WOMEN_TOKEN = __import__("re").compile(r"\s+Women$", __import__("re").IGNORECASE)


def senior_of(youth_name):
    """"Germany U21" -> "Germany"; "Spain U20 Women" -> "Spain" — the age
    marker and "Women" can appear in either order ("Italy U20 Women" is the
    real, observed naming; "Italy Women U20" is at least as plausible
    elsewhere), so both trailing tokens are stripped, repeatedly, regardless
    of which comes last, rather than assuming one fixed order. Trims first:
    the anchored match needs the stripped token to be the literal end of the
    string, and a trailing space from an upstream field — plausible from any
    scraped API — would otherwise defeat it silently, leaving the fixture
    looking merely unrated rather than visibly broken."""
    s = youth_name.strip()
    changed = True
    while changed:
        changed = False
        for pat in (_AGE_TOKEN, _WOMEN_TOKEN):
            new_s = pat.sub("", s)
            if new_s != s:
                s, changed = new_s, True
    return s.strip()


def age_power_gap(home_youth, away_youth, women=False):
    """(ratio, home_senior_rating, away_senior_rating) for a youth fixture,
    using each side's senior international rating. ratio is None if either
    senior team has no rating to compare — silently, the same as any other
    missing-rating case elsewhere."""
    hr = international_rating(senior_of(home_youth), women=women)
    ar = international_rating(senior_of(away_youth), women=women)
    if not hr or not ar:
        return None, hr, ar
    h_power, a_power = hr[0] / hr[1], ar[0] / ar[1]
    return max(h_power / a_power, a_power / h_power), hr, ar

# Both-teams-to-score and over-2.5 need heavy correction, and it is worth being
# blunt about why. Fitted on 2025/26, the raw grid claimed 64%+ for fixtures
# where both sides actually scored only 57.8% of the time. Shrinking 60% of the
# way back toward the league base rate was optimal:
#
#     k     log loss
#     0.0   0.6901     (ignore the model, always quote the base rate)
#     0.4   0.6880     <- fitted
#     1.0   0.6930     (trust the raw grid)
#
# The gap between using the model and ignoring it entirely is 0.002. That is
# almost nothing. Goals-based markets are far less predictable from season
# aggregates than the match result is, and the UI says so rather than dressing
# a coin flip up as a read.
BTTS_SHRINK = 0.4
BTTS_BASE = 0.539     # share of fixtures where both sides scored, 2025/26


def _shrink(p, base=BTTS_BASE, k=BTTS_SHRINK):
    """Pull a two-way probability back toward the observed base rate."""
    return min(max(base + k * (p - base), 0.02), 0.98)


# ---------------------------------------------------------------------------
# Stage 1: season tables and strength ratings
# ---------------------------------------------------------------------------

def blank_row(team):
    return {"team": team, "P": 0, "W": 0, "D": 0, "L": 0, "GF": 0, "GA": 0,
            "Pts": 0, "results": []}


def build_table(matches):
    """matches: list of (date, home, away, hg, ag). Returns dict team -> row."""
    tbl = {}
    for date, h, a, hg, ag in matches:
        for t in (h, a):
            tbl.setdefault(t, blank_row(t))
        rh, ra = tbl[h], tbl[a]
        rh["P"] += 1; ra["P"] += 1
        rh["GF"] += hg; rh["GA"] += ag
        ra["GF"] += ag; ra["GA"] += hg
        if hg > ag:
            rh["W"] += 1; ra["L"] += 1; rh["Pts"] += 3
            rh["results"].append((date, "W", 3)); ra["results"].append((date, "L", 0))
        elif hg < ag:
            ra["W"] += 1; rh["L"] += 1; ra["Pts"] += 3
            ra["results"].append((date, "W", 3)); rh["results"].append((date, "L", 0))
        else:
            rh["D"] += 1; ra["D"] += 1; rh["Pts"] += 1; ra["Pts"] += 1
            rh["results"].append((date, "D", 1)); ra["results"].append((date, "D", 1))
    for r in tbl.values():
        r["GD"] = r["GF"] - r["GA"]
        r["PPG"] = round(r["Pts"] / r["P"], 3) if r["P"] else 0.0
        r["results"].sort()
    return tbl


def league_goal_rate(table):
    """Average goals scored per team per match in this competition."""
    gf = sum(r["GF"] for r in table.values())
    p = sum(r["P"] for r in table.values())
    if not p or not gf:
        return 1.35   # a goalless opening weekend must not collapse the model
    return gf / p


def strength_from_table(table, k=None, shots=False):
    """Attack / defence multipliers relative to this competition's average.

    att > 1 means the side scores more than a league-average team.
    def < 1 means it concedes less. Both are shrunk toward 1.0 so that a
    team with few matches is not treated as though its record were settled.
    """
    k = SHRINK_FULL_SEASON if k is None else k
    if shots:
        # goals blended with shots (shots.add); the same sum on every row
        table = {t: dict(r, GF=r["xGF"], GA=r["xGA"]) for t, r in table.items()}
    mu = league_goal_rate(table)
    out = {}
    for t, r in table.items():
        p = r["P"]
        if p == 0:
            out[t] = {"att": 1.0, "def": 1.0}
            continue
        att_raw = (r["GF"] / p) / mu
        def_raw = (r["GA"] / p) / mu
        w = p / (p + k)
        att = w * att_raw + (1 - w) * 1.0
        dfn = w * def_raw + (1 - w) * 1.0
        out[t] = {"att": min(max(att, ATT_BOUNDS[0]), ATT_BOUNDS[1]),
                  "def": min(max(dfn, DEF_BOUNDS[0]), DEF_BOUNDS[1])}
    return out


def transfer_rating(rating, from_code, to_code, k=None):
    """Move a rating between divisions.

    A side's absolute quality is (rating relative to its league) x (league
    strength). Re-express that against the new league's average, then shrink
    hard toward 1.0 because promoted and relegated sides are the least
    predictable teams on any given weekend.
    """
    if from_code == to_code:
        return dict(rating)
    k = SHRINK_ON_TRANSFER if k is None else k
    s_from = LEAGUES[from_code]["strength"]
    s_to = LEAGUES[to_code]["strength"]
    att = rating["att"] * (s_from / s_to)
    dfn = rating["def"] * (s_to / s_from)
    w = 38 / (38 + k)
    return {"att": w * att + (1 - w) * 1.0,
            "def": w * dfn + (1 - w) * 1.0}


def blend(prior, current, played, k=None):
    """Weight this season's evidence against last season's rating.

    played=0 -> pure prior. played=6 -> 50/50. played=20 -> 77% current season.

    K was originally fitted at 12, but that fit was made while current-season
    ratings were being computed without shrinkage. One match could then produce
    an attack rating of 4.10, so new data genuinely was dangerous and the fit
    correctly pushed back against it. With the shrinkage bug fixed, re-fitting
    on the same 2025/26 walk-forward gives:

        K       log loss    accuracy
        3        1.0179      49.3%
        6        1.0169      49.7%   <- fitted
        8        1.0169      49.6%
        12       1.0173      49.7%   (the old value)
        20       1.0187      49.7%

    K=6 is both better and twice as responsive: this season's form reaches
    equal weight after six matches rather than twelve, and about three quarters
    of the rating by twenty. Last season still carries the opening weeks, which
    is right, because it beats having nothing.
    """
    if current is None or played == 0:
        return dict(prior)
    k = BLEND_K if k is None else k
    w = played / (played + k)
    return {"att": w * current["att"] + (1 - w) * prior["att"],
            "def": w * current["def"] + (1 - w) * prior["def"]}


def blend_prior_seasons(older_table, newer_table, k=None, shots=False):
    """Rating for a competition whose "last season" data is really two
    seasons stitched together: a complete older one plus a newer one
    openfootball has only partly backfilled (see build.pick_prior).

    Previously the two seasons were pooled into one table and averaged flat,
    so a match from fourteen months ago counted exactly the same as one from
    last week. Here the newer season is blended on top of the older one with
    the same recency weighting `blend()` already uses for in-season form:
    it reaches equal weight with the older season at BLEND_K matches played,
    and dominates well before the newer season is actually complete.
    """
    older_rating = strength_from_table(older_table, shots=shots)
    newer_rating = strength_from_table(newer_table, shots=shots)
    out = {}
    for team, base in older_rating.items():
        row = newer_table.get(team)
        played = row["P"] if row else 0
        cur = newer_rating.get(team) if played else None
        out[team] = blend(base, cur, played, k=k)
    for team, cur in newer_rating.items():
        if team not in out:
            out[team] = cur   # only in the newer season: promoted since, no older record
    return out


def form_points(row, n=5):
    """Points from the last n matches THIS SEASON. None if too few played."""
    res = row["results"] if row else []
    if len(res) == 0:
        return None
    last = res[-n:]
    return {"pts": sum(x[2] for x in last),
            "max": 3 * len(last),
            "seq": "".join(x[1] for x in last)}


def form_factor(fp, cap=None):
    """Small, capped nudge from recent form.

    Form is mostly already inside the season ratings. What it adds is the part
    the season total misses: injuries, a new manager, a squad that has stopped
    trying. Hence a nudge, not a driver.
    """
    if not fp or fp["max"] < 6:
        return 1.0
    ppg = fp["pts"] / (fp["max"] / 3)
    dev = (ppg - 1.35) / 1.65          # -0.82 .. +1.00 across the plausible range
    return 1.0 + max(-1.0, min(1.0, dev)) * (FORM_MAX if cap is None else cap)


# ---------------------------------------------------------------------------
# Stage 2: match model
# ---------------------------------------------------------------------------

def _pois(k, lam):
    return exp(-lam) * lam ** k / factorial(k)


def _tau(x, y, lh, la, rho=RHO):
    """Dixon-Coles correction. Low-scoring results are not independent:
    0-0 and 1-1 happen more often than a plain Poisson expects, 1-0 and 0-1
    slightly less. Without this the model systematically under-prices draws."""
    if x == 0 and y == 0:
        return 1 - lh * la * rho
    if x == 0 and y == 1:
        return 1 + lh * rho
    if x == 1 and y == 0:
        return 1 + la * rho
    if x == 1 and y == 1:
        return 1 - rho
    return 1.0


def temper(h, d, a, T=None, cal=None):
    """Flatten probabilities toward equal thirds by temperature T, then
    renormalise. T=1 leaves them untouched.

    With no T passed, a fitted calibration curve is used if one has been
    written, and the flat constant otherwise.
    """
    if T is None:
        cal = cal or CALIBRATION      # a rating with a curve of its own passes it (shots.py)
        if cal:
            c = max(h, d, a)
            T = min(max(cal["a"] + cal["b"] * (c - 0.45), 0.6), 2.0)
        else:
            T = TEMPERATURE
    if T == 1.0:
        return h, d, a
    p = [max(x, 1e-12) ** (1.0 / T) for x in (h, d, a)]
    s = sum(p)
    return p[0] / s, p[1] / s, p[2] / s


def venue_multipliers(tier, ha_scale=1.0):
    """(home, away) expected-goal multipliers for a tier. ha_scale moves the
    home/away tilt without touching the overall goal level (tune.py sweeps
    it); 1.0 is the shipped value."""
    hm = HOME_MULT.get(tier, 1.16)
    am = AWAY_MULT.get(tier, 0.87)
    if ha_scale != 1.0:
        mid = sqrt(hm * am)
        hm, am = mid * (hm / mid) ** ha_scale, mid * (am / mid) ** ha_scale
    return hm, am


def expected_goals(att_h, def_h, att_a, def_a, mu, tier=1,
                   form_h=1.0, form_a=1.0, adj_h=1.0, adj_a=1.0, ha_scale=1.0):
    """(lambda_home, lambda_away). The one place a fixture's expected goals are
    computed: the live build (via match_probabilities), backtest.py and
    tune.py (via replay.py) all come through here."""
    hm, am = venue_multipliers(tier, ha_scale)
    lh = max(0.15, att_h * def_a * mu * hm * form_h * adj_h)
    la = max(0.15, att_a * def_h * mu * am * form_a * adj_a)
    return lh, la


def match_probabilities(att_h, def_h, att_a, def_a, mu, tier=1,
                        form_h=1.0, form_a=1.0, adj_h=1.0, adj_a=1.0, cal=None):
    """Return probabilities, expected goals and the likeliest scoreline."""
    lh, la = expected_goals(att_h, def_h, att_a, def_a, mu, tier=tier,
                            form_h=form_h, form_a=form_a, adj_h=adj_h, adj_a=adj_a)
    return probabilities_from_xg(lh, la, cal=cal)


def probabilities_from_xg(lh, la, cal=None):
    """The Dixon-Coles grid and calibration for given expected goals."""
    ph = [_pois(i, lh) for i in range(MAX_GOALS + 1)]
    pa = [_pois(i, la) for i in range(MAX_GOALS + 1)]

    home = draw = away = 0.0
    btts = over25 = 0.0
    total = 0.0
    best, best_p = (0, 0), -1.0
    for x in range(MAX_GOALS + 1):
        for y in range(MAX_GOALS + 1):
            p = ph[x] * pa[y] * _tau(x, y, lh, la)
            total += p
            if p > best_p:
                best_p, best = p, (x, y)
            if x > y:
                home += p
            elif x == y:
                draw += p
            else:
                away += p
            # Both teams to score, and over 2.5 goals, fall out of the same
            # grid for free: they are just different cells summed.
            if x >= 1 and y >= 1:
                btts += p
            if x + y >= 3:
                over25 += p

    home, draw, away = home / total, draw / total, away / total
    home, draw, away = temper(home, draw, away, cal=cal)
    # Two-way markets get their own, milder temperature: the over-confidence
    # measured on the 1X2 grid does not transfer directly to a binary question.
    btts = _shrink(btts / total)
    over25 = _shrink(over25 / total, base=0.52)
    return {
        "home": home, "draw": draw, "away": away,
        "btts": btts, "over25": over25,
        "xg_home": lh, "xg_away": la,
        "likely_score": best,
        "confidence": max(home, draw, away),
    }


# ---------------------------------------------------------------------------
# Absences
#
# There is no free, open, machine-readable injury feed. Every source is either
# behind a paid API or on a site whose terms forbid scraping. So absences are
# entered by hand in absences.json and converted here, which at least means you
# name the players rather than guessing at a multiplier.
#
# The magnitudes below are deliberately modest. Published work on this puts even
# an outstanding player at something like a fifth to a third of a goal per game,
# because squads are deep and a replacement is rarely worthless. If a single
# injury moves a fixture by twenty points you have overstated it.
# ---------------------------------------------------------------------------

# how much of a player's effect lands on attack vs defence
ROLE_SPLIT = {
    "forward":    (1.00, 0.00),
    "attack":     (1.00, 0.00),
    "midfield":   (0.55, 0.45),
    "defence":    (0.10, 0.90),
    "defender":   (0.10, 0.90),
    "goalkeeper": (0.00, 1.00),
}

# full-strength effect on expected goals, before the role split
IMPORTANCE = {"star": 0.115, "key": 0.065, "squad": 0.022}

ABSENCE_ATT_FLOOR = 0.80   # a team without eleven stars is still a football team
ABSENCE_DEF_CEIL = 1.20


def absence_factors(players):
    """players: list of {"name", "role", "importance"} -> (att_mult, def_mult).

    Effects compound multiplicatively rather than adding, so the fifth absentee
    matters less than the first. That is closer to reality than a linear tally,
    where a long injury list quickly produces a nonsense rating.
    """
    att, dfn = 1.0, 1.0
    for p in players or []:
        w = IMPORTANCE.get(str(p.get("importance", "key")).lower(), IMPORTANCE["key"])
        a_share, d_share = ROLE_SPLIT.get(str(p.get("role", "midfield")).lower(),
                                          ROLE_SPLIT["midfield"])
        att *= (1.0 - w * a_share)
        dfn *= (1.0 + w * d_share)
    return max(ABSENCE_ATT_FLOOR, att), min(ABSENCE_DEF_CEIL, dfn)


# ---------------------------------------------------------------------------
# Cup ties
#
# League fixtures are easy: both sides are rated against the same average, so
# the ratings are directly comparable. A cup tie is not. Barnsley against
# Arsenal, or Bodo/Glimt against Real Madrid, pits ratings measured against two
# different yardsticks, and comparing them raw is meaningless.
#
# The fix is to convert both sides into one shared frame before pricing. The
# frame sits at the midpoint of the two competitions, which keeps the
# conversion symmetric: neither side is treated as the home standard.
#
# The honest caveat is that this leans entirely on the league strength
# coefficients, which are hand-set. In a league fixture they cancel out and do
# not matter. In a cup tie they are the whole answer, so a cup price is doing
# more guessing than a league price and is flagged accordingly.
# ---------------------------------------------------------------------------

def transfer_by_strength(rating, s_from, s_to, k=SHRINK_ON_TRANSFER, played=38):
    """Same idea as transfer_rating, but between raw strength values rather
    than named competitions, so it works for a one-off cup frame."""
    if s_from == s_to:
        return dict(rating)
    att = rating["att"] * (s_from / s_to)
    dfn = rating["def"] * (s_to / s_from)
    w = played / (played + k)
    return {"att": w * att + (1 - w) * 1.0,
            "def": w * dfn + (1 - w) * 1.0}


# ---------------------------------------------------------------------------
# Continental ties: what eurotest.py found
#
# Priced the way the build would have priced them on the morning, every
# European tie of 2024-25 (745) and 2025-26 (451) came out under-confident at
# every band: quoted 76%, landed 95%; quoted 58%, landed 68%. Two causes.
#
# 1. The frame shrink. SHRINK_ON_TRANSFER exists for clubs that have changed
#    division, and cup_match was applying it to both sides of every tie, a 21%
#    pull toward average for clubs that had moved nowhere. Removing it:
#    -0.0040 log loss on 2024-25 (p worse 0.04), -0.0044 on 2025-26 (0.09).
#    Only continental ties were tested, so domestic cups keep the old pull.
#
# 2. The coefficients. Hand-set, and too close together: the top leagues were
#    too low and the small ones too high. europe.json replaces them for
#    continental ties only, fitted on 2024-25 with a ridge back toward the
#    hand-set values (strength chosen by 5-fold CV inside the fit season) and
#    checked on 2025-26. Domestic transfers and domestic cups never read it:
#    en.2 is not in the fit, and moving en.1 alone would crush every promoted
#    side. A league with no European data keeps its hand-set value, which is
#    exactly what the ridge would have answered for it.
# ---------------------------------------------------------------------------
CONTINENTAL_FRAME_K = 0.0

CONTINENTAL = {}
CONTINENTAL_FITTED = set()   # every league the fit had ties for, moved or not
_eu_path = __import__("os").path.join(
    __import__("os").path.dirname(__import__("os").path.abspath(__file__)),
    "europe.json")
if __import__("os").path.exists(_eu_path):
    try:
        _eu = __import__("json").load(open(_eu_path))
        CONTINENTAL = {k: float(v) for k, v in (_eu.get("strength") or {}).items()
                       if isinstance(v, (int, float)) and v > 0 and k in LEAGUES}
        CONTINENTAL_FITTED = set(CONTINENTAL)
    except Exception:
        CONTINENTAL, CONTINENTAL_FITTED = {}, set()


def continental(code):
    """UEFA's club competitions and their qualifiers."""
    return str(code).startswith("eu.")


def tie_strength(league, cup_code):
    """The strength a side carries into a cup tie."""
    if continental(cup_code) and league in CONTINENTAL:
        return CONTINENTAL[league]
    return LEAGUES[league]["strength"]


# Domestic cup ties between divisions: the hand-set strengths have the gaps
# between a country's divisions too small. Priced as of their own morning, the
# higher division's side won 60% of 973 FA Cup, League Cup, DFB-Pokal, Copa del
# Rey and Coppa Italia ties to 2023-24 and was quoted 48%; one stretch of every
# gap, fitted there, holds on the seasons after
# (tools/domestic_strengths.py, claude/domestic-strengths-2026-12-22.md, 22 Dec
# 2026). Read by cup ties alone: league fixtures and a promoted or relegated
# side's carried rating keep the hand-set values, which the league replay was
# tuned on. A structural constant: refit by hand. 1.0 switches it off.
DOMESTIC_STRETCH = 1.7
# Only the divisions the fit had ties for: Dutch and French cups, never in it,
# were worse for the stretch this season (14 ties).
DOMESTIC_FITTED = frozenset(("en.1", "en.2", "en.3", "en.4", "en.5", "de.1", "de.2", "de.3",
                             "es.1", "es.2", "it.1", "it.2"))


def tie_strengths(h_league, a_league, cup_code):
    """Both sides' strengths for one cup tie. A tie between two fitted
    divisions of one country has its gap stretched (DOMESTIC_STRETCH); every
    other tie, continental ones included, is as tie_strength has it."""
    s_h, s_a = tie_strength(h_league, cup_code), tie_strength(a_league, cup_code)
    if (h_league == a_league or continental(cup_code)
            or h_league not in DOMESTIC_FITTED or a_league not in DOMESTIC_FITTED
            or LEAGUES[h_league]["country"] != LEAGUES[a_league]["country"]):
        return s_h, s_a
    top = max(s_h, s_a)
    return top * (s_h / top) ** DOMESTIC_STRETCH, top * (s_a / top) ** DOMESTIC_STRETCH


def cup_frame(s_home, s_away):
    """The shared yardstick for a tie between two competitions."""
    return (s_home + s_away) / 2.0


# Domestic cups (API-Football, LEAGUES "afCup"): a second calibration on top
# of the league curve. Cup favourites land far under their league-style
# quote (rotation, one-off ties, sides from lower divisions). Fitted 19 Oct
# 2026 by tools/cup_calibration.py on the cup replay (build.cup_replay rows):
# 747 ties before 1 Jul 2026, checked on 1,221 after, against no cup
# adjustment: -0.0047 log loss, p(worse) 0.164, tune.py's gates. Before it,
# Jul-Oct cup picks quoted 60%+ landed 62.0% against 69.9%; after, 66.7%
# against 63.9%. A single temperature (1.4) failed the check. A structural
# constant: refit by hand, never automatically. None switches it off.
CUP_CALIBRATION = {"a": 0.90, "b": 2.75}


def cup_temper(p, cal=None):
    """p (a match_probabilities dict) with home / draw / away softened by the
    cup curve T = a + b * (confidence - 0.45); everything else unchanged."""
    cal = CUP_CALIBRATION if cal is None else cal
    if not cal:
        return p
    trip = (p["home"], p["draw"], p["away"])
    t = min(max(cal["a"] + cal["b"] * (max(trip) - 0.45), 0.6), 3.0)
    q = [max(x, 1e-12) ** (1.0 / t) for x in trip]
    s = sum(q)
    out = {**p, "home": q[0] / s, "draw": q[1] / s, "away": q[2] / s}
    # 24 Oct 2026: "confidence" was carried over untempered, so a cup tie
    # showed its raw number (Berkhamsted 80%) beside a tempered 61% win
    # chance, and was ranked, tiered and banded on the raw one. It is the
    # largest of the three outcomes, as match_probabilities defines it.
    if "confidence" in p:
        out["confidence"] = max(out["home"], out["draw"], out["away"])
    return out


def cup_match(rating_h, s_h, rating_a, s_a, mu, tier=1, neutral=False,
              form_h=1.0, form_a=1.0, frame_k=None):
    """Price a tie between sides rated in different competitions.

    neutral=True removes home advantage, for finals and one-off venues.
    frame_k is the pull toward average on conversion into the shared frame;
    None keeps SHRINK_ON_TRANSFER, continental ties pass CONTINENTAL_FRAME_K.
    """
    k = SHRINK_ON_TRANSFER if frame_k is None else frame_k
    frame = cup_frame(s_h, s_a)
    rh = transfer_by_strength(rating_h, s_h, frame, k=k)
    ra = transfer_by_strength(rating_a, s_a, frame, k=k)
    if neutral:
        saved_h = HOME_MULT.get(tier, 1.16)
        saved_a = AWAY_MULT.get(tier, 0.87)
        mid = (saved_h + saved_a) / 2.0
        HOME_MULT[tier], AWAY_MULT[tier] = mid, mid
        try:
            return match_probabilities(rh["att"], rh["def"], ra["att"], ra["def"],
                                       mu, tier=tier, form_h=form_h, form_a=form_a)
        finally:
            HOME_MULT[tier], AWAY_MULT[tier] = saved_h, saved_a
    return match_probabilities(rh["att"], rh["def"], ra["att"], ra["def"],
                               mu, tier=tier, form_h=form_h, form_a=form_a)
