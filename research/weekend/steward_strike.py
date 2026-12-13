"""The Steward's strike and premium floor (docs/STEWARD_STRIKE_PREREG.md, adopted 14 Nov 2026).

Four arms over one set of candidates per name-week, each N10 but for one rule:
    N10  his rules as they are      band -0.21 to -0.12, nearest -0.20, at least 0.15% of the strike
    D10  strike further out         band -0.11 to -0.06, nearest -0.10, the same floor
    D30  strike nearer the money    band -0.31 to -0.22, nearest -0.30, the same floor
    C30  a floor in cents           N10's band, the 0.15% and at least $0.30 a share
and, as a check, N10 on 0.88-1.03 of the reference price, the window the 12 Nov test fetched. (On
the four weeks whose reference day was a half-day, the reference here is the 12:00 close; the 12 Nov
fetch read the 15:00 bar, an after-hours price.) Built from the name arm of steward_index.py, which
stays as it ran: the same candidates, entry and exits.

    copy data/ aside first: the new fetch overwrites the 12 Nov files an N10 gap would be traced against
    fetch.py SYM 2024-03-04 2026-12-18 0.77 1.06     for each of his twelve names
    steward_strike.py COST --n10-only                N10 alone, on both windows: read before the rest
    steward_strike.py COST                           every arm; COST a share on every fill (0.01, 0.03)

Reads data/<SYM>_opt.pkl, data/<SYM>_stk.pkl and data/calendar.json from fetch.py. Before any replay
every name's earnings dates are fetched once and kept in data/earnings_<SYM>.json, so both costs read
the same ones; if Yahoo fails, nothing is replayed. The data is checked first (138 seen weeks split
69/69, 5 hold-out weeks, every name reaching the hold-out and the wider window) and the run stops if
it is not whole. Writes data/steward_strike_<cost>.json and data/steward_strike_<cost>_trades.csv and
prints the tables; once both costs have run on the same data it prints the verdict the
pre-registration fixes. The lines of the bar are judged on unrounded figures."""
import sys, json, math, datetime as dt
import numpy as np, pandas as pd
import bs
from alp import DATA

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
COST = float(ARGS[0]) if ARGS else 0.01           # per share, every fill
N10_ONLY = "--n10-only" in sys.argv
NAMES = ["XOM", "CVX", "KO", "WMT", "BAC", "DIS", "UBER", "PFE", "CSCO", "INTC", "T", "GM"]
R, Q = 0.045, 0.0
FLOOR = 0.0015                                    # rule 3: the premium is at least 0.15% of the strike
ARMS = {                                          # band (low, high), nearest delta, dollars a share at least
    "N10": ((-0.21, -0.12), -0.20, 0.0),
    "D10": ((-0.11, -0.06), -0.10, 0.0),
    "D30": ((-0.31, -0.22), -0.30, 0.0),
    "C30": ((-0.21, -0.12), -0.20, 0.30),
}
CANDIDATES = ("D10", "D30", "C30")
CHECK = "N10 on 0.88-1.03"                        # N10 on the window the 12 Nov test fetched
SEEN = (dt.date(2024, 3, 22), dt.date(2026, 11, 6))
HOLD = (dt.date(2026, 11, 20), dt.date(2026, 12, 18))
SKIP = {dt.date(2026, 11, 13)}                    # traded live, so in neither span
HALF = dt.date(2025, 7, 18)                       # the halves: expiries before it, and from it
YEARS = (SEEN[1] - SEEN[0]).days / 365.25         # "a year": the same divisor for every arm
FALL = (dt.date(2026, 10, 9), dt.date(2026, 11, 6))
WINDOW, OLD_WINDOW = (0.77, 1.06), (0.88, 1.03)
REF_DAYS = 14                                     # fetch.py's reference day: the last close 14 days out
EXPECTED_WEEKS = {"seen": 138, "first_half": 69, "hold": 5}
N10_12NOV = -546                                  # N10 at a cent on 12 Nov (STEWARD_INDEX_PREREG.md)
GAP_TO_TRACE = 150
LEAD_A_YEAR, T_MIN = 1_050.0, 2.15                # the bar, lines 2 and 3; lines 5-6 are 3 * stops < trades
DEFINITIONS = {
    "deepest_fall": "the deepest fall of the running total from its highest point, the start (0) "
                    "counted as a point; steward_index.py started from the first week",
    "worst_week": "over every week of the span, a week with no trade as 0; steward_index.py counted "
                  "only weeks with trades",
    "stops_under_a_third": "3 * stops < trades; an arm with no trades does not meet it",
    "no_trade reasons": "no_prints: no put printed that morning; printed_no_iv: puts printed but none "
                        "had an implied volatility (a print under intrinsic value); outside_window: "
                        "the band lies beyond the fetched strikes; refused_band / refused_floor: the rule",
}


def close_bar_hour(cal, d):
    """The hour of the bar whose close is the day's close, as fetch.py reads it: 15 on a full day,
    12 on a 13:00 half-day."""
    h = int(cal.get(str(d), "16:00")[:2])
    return 15 if h >= 16 else h - 1


def load(sym, cal):
    opt = pd.read_pickle(DATA / f"{sym}_opt.pkl"); stk = pd.read_pickle(DATA / f"{sym}_stk.pkl")
    L = len(sym)
    con = pd.DataFrame({"sym": opt.sym.unique() if len(opt) else []})
    con["exp"] = pd.to_datetime(con.sym.str[L:L + 6], format="%y%m%d").dt.date
    con["cp"] = np.where(con.sym.str[L + 6] == "C", 1, -1)
    con["K"] = con.sym.str[L + 7:].astype(int) / 1000
    opt = opt.merge(con[con.cp == -1], on="sym")
    opt["d"] = opt.t.dt.date; opt["h"] = opt.t.dt.hour
    stk["d"] = stk.t.dt.date; stk["h"] = stk.t.dt.hour
    days = sorted(set(stk[stk.h == 9].d))
    last = {d: close_bar_hour(cal, d) for d in days}
    S_close = stk[stk.h == stk.d.map(last)].drop_duplicates("d").set_index("d").c
    S10 = stk[stk.h == 9].drop_duplicates("d").set_index("d").c
    # exits read hourly closes on trading days, from the 9:00 bar to the last one before the close
    hourly = opt[opt.d.isin(set(days)) & (opt.h >= 9) & (opt.h <= opt.d.map(last))].sort_values("t")
    by_sym = {s: g[["t", "c", "n"]] for s, g in hourly.groupby("sym")}
    expiries = sorted(e for e in con.exp.unique()
                      if (SEEN[0] <= e <= SEEN[1] or HOLD[0] <= e <= HOLD[1]) and e not in SKIP)
    return opt, days, S10, S_close, by_sym, expiries


def window(days, S_close, exp, lo, hi):
    """The put strikes fetch.py asks for, as (lowest, highest): fractions of the close on the last
    trading day at least 14 days before the expiry, on the name's strike step."""
    ref = [d for d in days if d <= exp - dt.timedelta(days=REF_DAYS)] or days[:1]
    s = S_close.get(ref[-1]) if ref else None
    if s is None or np.isnan(s):
        return None
    st = 1.0 if s >= 100 else 0.5
    k0 = math.floor(s * lo / st) * st
    return k0, k0 + math.floor((s * hi + 1e-9 - k0) / st) * st


def candidates(opt, exp, day, S):
    """steward_index.py's, with no dividend yield: the puts printed in the first hour, priced off the
    9:30-10:00 bar's last trade, with a Black-Scholes delta from that price. Also how many printed at
    $0.05 or more, priced or not."""
    r = opt[(opt.exp == exp) & (opt.d == day) & (opt.h == 9) & (opt.n >= 1)].drop_duplicates("sym")
    if r.empty or S is None or np.isnan(S):
        return r.iloc[0:0], 0
    T = ((exp - day).days * 24 + 6) / 24 / 365
    if T <= 0:
        return r.iloc[0:0], 0
    r = r.rename(columns={"c": "O"}).copy()
    r = r[r.O >= 0.05]
    printed = len(r)
    r["iv"] = bs.iv(r.O.values, S, r.K.values, T, R, Q, -1)
    r = r[r.iv.notna()].copy()
    r["dl"] = bs.delta(S, r.K.values, T, R, Q, r.iv.values, -1)
    r["S"], r["T"] = S, T
    return r, printed


def pick(c, printed, arm, edges):
    """(the put, "traded") or (None, why not). A week with no put in the band is the window's fault,
    not the rule's, when every priced put lies on one side of the band and, at the implied volatility
    of the one nearest it, even the window's last strike on that side falls short of the band (a
    strike that did not print that morning has no price of its own)."""
    (lo, hi), target, cents = ARMS[arm]
    if c.empty or "dl" not in c:
        return None, ("printed_no_iv" if printed else "no_prints")
    inb = c[(c.dl >= lo) & (c.dl <= hi)]
    if inb.empty:
        if edges is not None and (c.dl < lo).all():          # the band lies below every priced strike
            near = c.loc[c.K.idxmin()]
            if float(bs.delta(near.S, edges[0], near["T"], R, Q, near.iv, -1)) < lo:
                return None, "outside_window"
        if edges is not None and (c.dl > hi).all():          # the band lies above every priced strike
            near = c.loc[c.K.idxmax()]
            if float(bs.delta(near.S, edges[1], near["T"], R, Q, near.iv, -1)) > hi:
                return None, "outside_window"
        return None, "refused_band"
    ok = inb[(inb.O / inb.K >= FLOOR) & (inb.O >= cents)]
    if ok.empty:
        return None, "refused_floor"
    return ok.iloc[(ok.dl - target).abs().argsort().iloc[0]], "traded"


def run_put(c, entry_t, by_sym, sE):
    """steward_index.py's, unchanged: one cash-secured put, dollars a contract."""
    credit = c.O - COST
    p = by_sym[c.sym]
    for t, px, n in p[p.t > entry_t].itertuples(index=False):
        if n < 2:
            continue
        if px <= 0.35 * c.O:
            return (credit - (px + COST)) * 100, "take_profit"
        if px >= 2.0 * c.O:
            return (credit - (px + COST)) * 100, "stop"
    return (credit - max(c.K - sE, 0.0)) * 100, ("assigned" if sE < c.K else "expired")


def earnings_all(names):
    """Every name's Yahoo earnings dates, fetched once and kept before anything is replayed, so both
    costs read the same. A Yahoo error stops the run: it is not "no history". A name Yahoo has no
    dates for leaves every arm (rule 10 cannot be applied to it)."""
    out = {}
    for sym in names:
        path = DATA / f"earnings_{sym}.json"
        if not path.exists():
            import yfinance as yf
            try:
                df = yf.Ticker(sym).get_earnings_dates(limit=24)
            except Exception as e:
                sys.exit(f"{sym}: Yahoo's earnings dates could not be read ({str(e)[:120]}). Nothing is "
                         "replayed until every name's dates are kept; run it again.")
            json.dump(sorted({str(d.date()) for d in df.index}) if df is not None and len(df) else [],
                      open(path, "w"))
        out[sym] = [dt.date.fromisoformat(d) for d in json.load(open(path))] or None
    return out


def span_of(exp):
    return "seen" if SEEN[0] <= exp <= SEEN[1] else "hold" if HOLD[0] <= exp <= HOLD[1] else None


def replay(arms):
    cal = json.load(open(DATA / "calendar.json"))
    have = [s for s in NAMES if (DATA / f"{s}_opt.pkl").exists() and (DATA / f"{s}_stk.pkl").exists()]
    earn = earnings_all(have)
    rows, why = [], []
    meta = {"missing_data": [s for s in NAMES if s not in have], "no_yahoo_history": [],
            "earnings_weeks": 0, "expiries": {}, "data_problems": [], "name_weeks": {}}
    for sym in have:
        if earn[sym] is None:
            meta["no_yahoo_history"].append(sym); continue
        opt, days, S10, S_close, by_sym, expiries = load(sym, cal)
        if not any(span_of(e) == "hold" for e in expiries) or opt.d.max() < HOLD[1] - dt.timedelta(days=4):
            meta["data_problems"].append(f"{sym}: its option prints do not reach the last hold-out week "
                                         f"(they end {opt.d.max() if len(opt) else 'nowhere'})")
        reach = [e for e in expiries if span_of(e) == "seen"
                 and (w := window(days, S_close, e, *OLD_WINDOW)) is not None
                 and (opt[opt.exp == e].K < w[0] - 1e-9).any()]
        if expiries and not reach:
            meta["data_problems"].append(f"{sym}: no strike below the 0.88 window in any seen week "
                                         "(the 0.77-1.06 fetch is not in data/)")
        meta["name_weeks"][sym] = 0
        for exp in expiries:
            span = span_of(exp)
            meta["expiries"].setdefault(span, set()).add(exp)
            wk = [d for d in days if exp - dt.timedelta(days=exp.weekday()) <= d <= exp]
            if not wk or exp not in S_close.index:
                for arm in arms:
                    why.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "why": "no_week_data"})
                continue
            mon = wk[0]
            if any(mon <= e <= exp for e in earn[sym]):      # rule 10: no put through a report
                meta["earnings_weeks"] += 1
                continue
            meta["name_weeks"][sym] += 1
            cands, printed = candidates(opt, exp, mon, S10.get(mon))
            edges = window(days, S_close, exp, *WINDOW)
            old = window(days, S_close, exp, *OLD_WINDOW)
            entry_t = pd.Timestamp(dt.datetime.combine(mon, dt.time(9, 59)), tz="America/New_York")
            for arm in arms:
                if arm == CHECK:
                    arm_edges = old
                    c = cands if cands.empty or old is None else cands[(cands.K >= old[0] - 1e-9) & (cands.K <= old[1] + 1e-9)]
                    put, how = (None, "outside_window") if c.empty and not cands.empty else pick(c, printed, "N10", old)
                else:
                    arm_edges = edges
                    put, how = pick(cands, printed, arm, edges)
                if put is None:
                    why.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "why": how})
                    continue
                pnl, exit_ = run_put(put, entry_t, by_sym, S_close.get(exp))
                at_edge = arm_edges is not None and (put.K <= arm_edges[0] + 1e-9 or put.K >= arm_edges[1] - 1e-9)
                rows.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "pnl": pnl, "how": exit_,
                             "credit": float(put.O), "K": float(put.K), "delta": float(put.dl),
                             "contract": put.sym, "at_window_edge": bool(at_edge)})
    meta["expiries"] = {k: sorted(v) for k, v in meta["expiries"].items()}
    seen, hold = meta["expiries"].get("seen", []), meta["expiries"].get("hold", [])
    got = {"seen": len(seen), "first_half": sum(e < HALF for e in seen), "hold": len(hold)}
    if got != EXPECTED_WEEKS:
        meta["data_problems"].append(f"weeks found {got}, the pre-registration's are {EXPECTED_WEEKS}")
    meta["names_with_no_weeks"] = [s for s, n in meta["name_weeks"].items() if n == 0]
    return pd.DataFrame(rows), pd.DataFrame(why), meta


def weekly(df, arm, weeks):
    """An arm as one book: dollars by expiry week, a week with no trade as nought."""
    sub = df[df.arm == arm] if not df.empty else df
    w = sub.groupby("exp").pnl.sum() if not sub.empty else pd.Series(dtype=float)
    return w.reindex(weeks, fill_value=0.0).astype(float)


def book(df, why, arm, span, weeks):
    """Unrounded: the bar reads these figures; only the printout rounds."""
    sub = df[(df.arm == arm) & (df.span == span)] if not df.empty else df
    w = weekly(df[df.span == span] if not df.empty else df, arm, weeks)
    run = np.concatenate([[0.0], w.cumsum().values])            # the start counts as a peak
    n = len(sub)
    exits = {k: int(v) for k, v in sub.how.value_counts().items()} if n else {}
    reasons = ({k: int(v) for k, v in why[(why.arm == arm) & (why.span == span)].why.value_counts().items()}
               if not why.empty else {})
    out = {"arm": arm, "span": span, "trades": n, "stops": exits.get("stop", 0), "weeks": len(weeks),
           "exits": exits, "stop_share": exits.get("stop", 0) / n if n else None,
           "total": float(w.sum()), "worst_week": float(w.min()) if len(w) else 0.0,
           "deepest_fall": float((run - np.maximum.accumulate(run)).min()),
           "median_credit": float(sub.credit.median()) if n else None,
           "by_name": {s: float(g.pnl.sum()) for s, g in sub.groupby("sym")} if n else {},
           "no_trade": reasons, "picks_at_window_edge": int(sub.at_window_edge.sum()) if n else 0}
    if span == "seen":
        out["a_year"] = float(w.sum()) / YEARS
        out["first_half"] = float(w[w.index < HALF].sum())
        out["second_half"] = float(w[w.index >= HALF].sum())
        out["oct_nov_2026"] = float(w[(w.index >= FALL[0]) & (w.index <= FALL[1])].sum())
    return out


def against_n10(df, arm, weeks, span="seen"):
    """The candidate's weekly difference from N10, and (seen span) its lead with the name that adds
    most to it left out of both."""
    sp = df[df.span == span] if not df.empty else df
    d = weekly(sp, arm, weeks) - weekly(sp, "N10", weeks)
    sd = float(d.std(ddof=1)) if len(d) > 1 else 0.0
    t = float(d.mean()) / (sd / math.sqrt(len(d))) if sd > 0 else 0.0
    out = {"total": float(d.sum()), "t": t}
    if span == "seen":
        by = lambda a: sp[sp.arm == a].groupby("sym").pnl.sum() if not sp.empty else pd.Series(dtype=float)
        lead = by(arm).sub(by("N10"), fill_value=0.0)
        out.update({"lead_a_year": float(d.sum()) / YEARS, "top_name": lead.idxmax() if len(lead) else None,
                    "lead_a_year_without_top_name": float(lead.sum() - lead.max()) / YEARS if len(lead) else 0.0})
    return out


def lines(b, n10, vs):
    """The bar, lines 1 to 6, at this cost, on unrounded figures."""
    s, h, ns, nh = b["seen"], b["hold"], n10["seen"], n10["hold"]
    under_a_third = lambda x: x["trades"] > 0 and 3 * x["stops"] < x["trades"]
    return {
        "1 above zero, whole span and each half": bool(s["total"] > 0 and s["first_half"] > 0 and s["second_half"] > 0),
        "2 at least $1,050 a year ahead of N10, also without its top name":
            bool(vs["lead_a_year"] >= LEAD_A_YEAR and vs["lead_a_year_without_top_name"] >= LEAD_A_YEAR),
        "3 weekly difference t at least 2.15": bool(vs["t"] >= T_MIN),
        "4 no deeper fall; the fall weeks above zero or a smaller loss":
            bool(s["deepest_fall"] >= ns["deepest_fall"]
                 and (s["oct_nov_2026"] > 0 or (ns["oct_nov_2026"] < 0 and s["oct_nov_2026"] > ns["oct_nov_2026"]))),
        "5 stops under a third of trades": bool(under_a_third(s)),
        "6 hold-out: not behind N10, stops under a third": bool(h["total"] >= nh["total"] and under_a_third(h)),
    }


def verdict():
    """Once both costs have run on the same data: a candidate passes only if every line holds at both;
    of several, the higher line-3 t at three cents (then at a cent); never a blend."""
    runs = {}
    for c in (0.01, 0.03):
        p = DATA / f"steward_strike_{c:.2f}.json"
        if not p.exists():
            return None
        runs[c] = json.load(open(p))
    same = ("missing_data", "no_yahoo_history", "expiries", "name_weeks", "earnings_weeks")
    if any(runs[0.01][k] != runs[0.03][k] for k in same):
        return {"adopted": None, "error": "the two costs did not run on the same names and weeks; run both again"}
    passed = [a for a in CANDIDATES if all(all(runs[c]["lines"][a].values()) for c in runs)]
    key = lambda a: (runs[0.03]["vs_n10"][a]["t"], runs[0.01]["vs_n10"][a]["t"])
    passed.sort(key=key, reverse=True)
    if len(passed) > 1 and key(passed[0]) == key(passed[1]):
        return {"adopted": None, "passed": passed,
                "reads": "two candidates passed with the same t at both costs; the pre-registration orders them no further"}
    if passed:
        return {"adopted": passed[0], "passed": passed}
    return {"adopted": None, "reads": "moved one at a time, no strike or floor met all six lines of the bar",
            "by_candidate": {a: {f"{c:.2f}": runs[c]["lines"][a] for c in runs} for a in CANDIDATES}}


def show(x):
    """The printout's rounding; the saved files keep every figure as computed."""
    if isinstance(x, float):
        return round(x, 3) if abs(x) < 10 else round(x)
    if isinstance(x, dict):
        return {k: show(v) for k, v in x.items()}
    return x


if __name__ == "__main__":
    arms = ["N10", CHECK] if N10_ONLY else ["N10", CHECK, *CANDIDATES]
    df, why, meta = replay(arms)
    if meta["data_problems"]:
        sys.exit("The data is not whole, so nothing is read:\n  " + "\n  ".join(meta["data_problems"]))
    weeks = {span: meta["expiries"].get(span, []) for span in ("seen", "hold")}
    out = {"cost": COST, "years": YEARS, "half_split": str(HALF), "definitions": DEFINITIONS, **meta,
           "books": {a: {span: book(df, why, a, span, weeks[span]) for span in weeks} for a in arms}}
    n10, chk = out["books"]["N10"]["seen"], out["books"][CHECK]["seen"]
    out["n10_check"] = {"wide_window": n10["total"], "old_window": chk["total"],
                        "difference": n10["total"] - chk["total"]}
    if COST == 0.01:
        gap = n10["total"] - N10_12NOV
        out["n10_check"].update({"12_nov": N10_12NOV, "gap": gap, "trace_first": abs(gap) > GAP_TO_TRACE})
    if not N10_ONLY:
        out["vs_n10"] = {a: against_n10(df, a, weeks["seen"]) for a in CANDIDATES}
        out["vs_n10_hold"] = {a: against_n10(df, a, weeks["hold"], "hold") for a in CANDIDATES}
        out["lines"] = {a: lines(out["books"][a], out["books"]["N10"], out["vs_n10"][a]) for a in CANDIDATES}
    name = f"steward_strike_n10_{COST:.2f}" if N10_ONLY else f"steward_strike_{COST:.2f}"
    json.dump(out, open(DATA / f"{name}.json", "w"), indent=1, default=str)
    if not df.empty:
        df.to_csv(DATA / f"{name}_trades.csv", index=False)
    print("n10_check", json.dumps(show(out["n10_check"])))
    for k in ("missing_data", "no_yahoo_history", "names_with_no_weeks", "earnings_weeks"):
        print(k, json.dumps(out[k]))
    for a in arms:
        for span in ("seen", "hold"):
            b = dict(out["books"][a][span]); b.pop("by_name")
            print(json.dumps(show(b), default=str))
    if not N10_ONLY:
        for a in CANDIDATES:
            print(a, json.dumps(show(out["vs_n10"][a])), json.dumps(out["lines"][a]))
        v = verdict()
        if v:
            json.dump(v, open(DATA / "steward_strike_verdict.json", "w"), indent=1)
            print("verdict", json.dumps(v))
