"""The Steward's strike and premium floor (docs/STEWARD_STRIKE_PREREG.md, adopted 14 Nov 2026).

Four arms over one set of candidates per name-week, each N10 but for one rule:
    N10  his rules as they are      band -0.21 to -0.12, nearest -0.20, at least 0.15% of the strike
    D10  strike further out         band -0.11 to -0.06, nearest -0.10, the same floor
    D30  strike nearer the money    band -0.31 to -0.22, nearest -0.30, the same floor
    C30  a floor in cents           N10's band, the 0.15% and at least $0.30 a share
and, as a check, N10 on the 0.88-1.03 strikes the 12 Nov test fetched. Built from the name arm of
steward_index.py, which stays as it ran: the same candidates, entry and exits.

    fetch.py SYM 2024-03-04 2026-12-18 0.77 1.06     for each of his twelve names, first
    steward_strike.py COST --n10-only                N10 alone, on both windows: read before the rest
    steward_strike.py COST                           every arm; COST a share on every fill (0.01, 0.03)

Reads data/<SYM>_opt.pkl, data/<SYM>_stk.pkl and data/calendar.json from fetch.py. Each name's
earnings dates are kept in data/earnings_<SYM>.json, so both costs read the same ones. Writes
data/steward_strike_<cost>.json and data/steward_strike_<cost>_trades.csv and prints the tables;
once both costs have run it prints the verdict the pre-registration fixes."""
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
CHECK = "N10 on 0.88-1.03"                        # N10 on the strikes the 12 Nov test fetched
SEEN = (dt.date(2024, 3, 22), dt.date(2026, 11, 6))
HOLD = (dt.date(2026, 11, 20), dt.date(2026, 12, 18))
SKIP = {dt.date(2026, 11, 13)}                    # traded live, so in neither span
HALF = dt.date(2025, 7, 18)                       # the halves: expiries before it, and from it
YEARS = (SEEN[1] - SEEN[0]).days / 365.25         # "a year": the same divisor for every arm
FALL = (dt.date(2026, 10, 9), dt.date(2026, 11, 6))
WINDOW, OLD_WINDOW = (0.77, 1.06), (0.88, 1.03)
REF_DAYS = 14                                     # fetch.py's reference day: the last close 14 days out
N10_12NOV = -546                                  # N10 at a cent on 12 Nov (STEWARD_INDEX_PREREG.md)
GAP_TO_TRACE = 150
LEAD_A_YEAR, T_MIN, STOP_SHARE = 1_050.0, 2.15, 1 / 3     # the bar, lines 2, 3 and 5-6


def close_bar_hour(cal, d):
    """The hour of the bar whose close is the day's close, as fetch.py reads it: 15 on a full day,
    12 on a 13:00 half-day."""
    h = int(cal.get(str(d), "16:00")[:2])
    return 15 if h >= 16 else h - 1


def load(sym, cal):
    opt = pd.read_pickle(DATA / f"{sym}_opt.pkl"); stk = pd.read_pickle(DATA / f"{sym}_stk.pkl")
    L = len(sym)
    con = pd.DataFrame({"sym": opt.sym.unique()})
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
    s = S_close.get(ref[-1])
    if s is None or np.isnan(s):
        return None
    st = 1.0 if s >= 100 else 0.5
    k0 = math.floor(s * lo / st) * st
    return k0, k0 + math.floor((s * hi + 1e-9 - k0) / st) * st


def candidates(opt, exp, day, S):
    """steward_index.py's, with no dividend yield: the puts printed in the first hour, priced off the
    9:30-10:00 bar's last trade, with a Black-Scholes delta from that price."""
    r = opt[(opt.exp == exp) & (opt.d == day) & (opt.h == 9) & (opt.n >= 1)].drop_duplicates("sym")
    if r.empty or S is None or np.isnan(S):
        return r.iloc[0:0]
    T = ((exp - day).days * 24 + 6) / 24 / 365
    if T <= 0:
        return r.iloc[0:0]
    r = r.rename(columns={"c": "O"}).copy()
    r = r[r.O >= 0.05]
    r["iv"] = bs.iv(r.O.values, S, r.K.values, T, R, Q, -1)
    r = r[r.iv.notna()].copy()
    r["dl"] = bs.delta(S, r.K.values, T, R, Q, r.iv.values, -1)
    r["S"], r["T"] = S, T
    return r


def pick(c, arm, edges):
    """(the put, "traded") or (None, why not). A week with no put in the band is the window's fault,
    not the rule's, when every priced put lies on one side of the band and, at the implied volatility
    of the one nearest it, even the window's last strike on that side falls short of the band (a
    strike that did not print that morning has no price of its own)."""
    (lo, hi), target, cents = ARMS[arm]
    if c.empty or "dl" not in c:
        return None, "no_prices"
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


def earnings_dates(sym):
    """Yahoo's earnings dates for a name, fetched once and kept, so both costs read the same ones.
    None when Yahoo has none: the name then leaves every arm."""
    path = DATA / f"earnings_{sym}.json"
    if path.exists():
        dates = json.load(open(path))
    else:
        import yfinance as yf
        try:
            df = yf.Ticker(sym).get_earnings_dates(limit=24)
        except Exception as e:
            print(f"{sym}: no earnings history ({str(e)[:80]})")
            return None
        dates = sorted({str(d.date()) for d in df.index}) if df is not None and len(df) else []
        json.dump(dates, open(path, "w"))
    return [dt.date.fromisoformat(d) for d in dates] or None


def span_of(exp):
    return "seen" if SEEN[0] <= exp <= SEEN[1] else "hold" if HOLD[0] <= exp <= HOLD[1] else None


def replay(arms):
    cal = json.load(open(DATA / "calendar.json"))
    rows, why, meta = [], [], {"missing_data": [], "no_yahoo_history": [], "earnings_weeks": 0, "expiries": {}}
    for sym in NAMES:
        try:
            opt, days, S10, S_close, by_sym, expiries = load(sym, cal)
        except FileNotFoundError:
            meta["missing_data"].append(sym); continue
        earn = earnings_dates(sym)
        if earn is None:
            meta["no_yahoo_history"].append(sym); continue
        for exp in expiries:
            span = span_of(exp)
            meta["expiries"].setdefault(span, set()).add(exp)
            wk = [d for d in days if exp - dt.timedelta(days=exp.weekday()) <= d <= exp]
            if not wk or exp not in S_close.index:
                for arm in arms:
                    why.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "why": "no_week_data"})
                continue
            mon = wk[0]
            if any(mon <= e <= exp for e in earn):           # rule 10: no put through a report
                meta["earnings_weeks"] += 1
                continue
            cands = candidates(opt, exp, mon, S10.get(mon))
            edges = window(days, S_close, exp, *WINDOW)
            old = window(days, S_close, exp, *OLD_WINDOW)
            entry_t = pd.Timestamp(dt.datetime.combine(mon, dt.time(9, 59)), tz="America/New_York")
            for arm in arms:
                if arm == CHECK:
                    c = cands if cands.empty or old is None else cands[(cands.K >= old[0] - 1e-9) & (cands.K <= old[1] + 1e-9)]
                    put, how = pick(c, "N10", old)
                else:
                    put, how = pick(cands, arm, edges)
                if put is None:
                    why.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "why": how})
                    continue
                pnl, exit_ = run_put(put, entry_t, by_sym, S_close.get(exp))
                at_edge = edges is not None and (put.K <= edges[0] + 1e-9 or put.K >= edges[1] - 1e-9)
                rows.append({"arm": arm, "span": span, "sym": sym, "exp": exp, "pnl": pnl, "how": exit_,
                             "credit": float(put.O), "K": float(put.K), "delta": round(float(put.dl), 3),
                             "contract": put.sym, "at_window_edge": bool(at_edge)})
    meta["expiries"] = {k: sorted(v) for k, v in meta["expiries"].items()}
    return pd.DataFrame(rows), pd.DataFrame(why), meta


def weekly(df, arm, weeks):
    """An arm as one book: dollars by expiry week, a week with no trade as nought."""
    sub = df[df.arm == arm] if not df.empty else df
    w = sub.groupby("exp").pnl.sum() if not sub.empty else pd.Series(dtype=float)
    return w.reindex(weeks, fill_value=0.0).astype(float)


def book(df, why, arm, span, weeks):
    sub = df[(df.arm == arm) & (df.span == span)] if not df.empty else df
    w = weekly(df[df.span == span] if not df.empty else df, arm, weeks)
    run = np.concatenate([[0.0], w.cumsum().values])            # the start counts as a peak
    n = len(sub)
    exits = sub.how.value_counts().to_dict() if n else {}
    reasons = why[(why.arm == arm) & (why.span == span)].why.value_counts().to_dict() if not why.empty else {}
    out = {"arm": arm, "span": span, "trades": n, "weeks": len(weeks), "exits": exits,
           "stop_share": round(exits.get("stop", 0) / n, 3) if n else None,
           "total": round(float(w.sum())), "worst_week": round(float(w.min())) if len(w) else 0,
           "deepest_fall": round(float((run - np.maximum.accumulate(run)).min())),
           "median_credit": round(float(sub.credit.median()), 2) if n else None,
           "by_name": {s: round(float(g.pnl.sum())) for s, g in sub.groupby("sym")} if n else {},
           "no_trade": reasons, "picks_at_window_edge": int(sub.at_window_edge.sum()) if n else 0}
    if span == "seen":
        out["a_year"] = round(float(w.sum()) / YEARS)
        out["first_half"] = round(float(w[w.index < HALF].sum()))
        out["second_half"] = round(float(w[w.index >= HALF].sum()))
        out["oct_nov_2026"] = round(float(w[(w.index >= FALL[0]) & (w.index <= FALL[1])].sum()))
    return out


def against_n10(df, arm, weeks):
    """The candidate's weekly difference from N10 over the seen span, and its lead with the name that
    adds most to it left out of both."""
    seen = df[df.span == "seen"]
    d = weekly(seen, arm, weeks) - weekly(seen, "N10", weeks)
    t = float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if len(d) > 1 and d.std(ddof=1) > 0 else 0.0
    by = lambda a: seen[seen.arm == a].groupby("sym").pnl.sum()
    lead = by(arm).sub(by("N10"), fill_value=0.0)
    top = lead.idxmax() if len(lead) else None
    without = float(lead.sum() - lead.max()) if len(lead) else 0.0
    return {"total": round(float(d.sum())), "t": round(t, 2), "lead_a_year": round(float(d.sum()) / YEARS),
            "top_name": top, "lead_a_year_without_top_name": round(without / YEARS)}


def lines(b, n10, vs):
    """The bar, lines 1 to 6, at this cost. A share of stops needs trades: with none the line is not met."""
    s, h, ns, nh = b["seen"], b["hold"], n10["seen"], n10["hold"]
    return {
        "1 above zero, whole span and each half": s["total"] > 0 and s["first_half"] > 0 and s["second_half"] > 0,
        "2 at least $1,050 a year ahead of N10, also without its top name":
            vs["lead_a_year"] >= LEAD_A_YEAR and vs["lead_a_year_without_top_name"] >= LEAD_A_YEAR,
        "3 weekly difference t at least 2.15": vs["t"] >= T_MIN,
        "4 no deeper fall; the fall weeks above zero or a smaller loss":
            s["deepest_fall"] >= ns["deepest_fall"]
            and (s["oct_nov_2026"] > 0 or (ns["oct_nov_2026"] < 0 and s["oct_nov_2026"] > ns["oct_nov_2026"])),
        "5 stops under a third of trades": s["stop_share"] is not None and s["stop_share"] < STOP_SHARE,
        "6 hold-out: not behind N10, stops under a third":
            h["total"] >= nh["total"] and h["stop_share"] is not None and h["stop_share"] < STOP_SHARE,
    }


def verdict():
    """Once both costs have run: a candidate passes only if every line holds at both; of several, the
    higher line-3 t at three cents (then at a cent); never a blend."""
    runs = {}
    for c in (0.01, 0.03):
        p = DATA / f"steward_strike_{c:.2f}.json"
        if not p.exists():
            return None
        runs[c] = json.load(open(p))
    passed = [a for a in CANDIDATES if all(all(runs[c]["lines"][a].values()) for c in runs)]
    passed.sort(key=lambda a: (runs[0.03]["vs_n10"][a]["t"], runs[0.01]["vs_n10"][a]["t"]), reverse=True)
    if passed:
        return {"adopted": passed[0], "passed": passed}
    return {"adopted": None, "reads": "moved one at a time, no strike or floor met all six lines of the bar",
            "by_candidate": {a: {f"{c:.2f}": runs[c]["lines"][a] for c in runs} for a in CANDIDATES}}


if __name__ == "__main__":
    arms = ["N10", CHECK] if N10_ONLY else ["N10", CHECK, *CANDIDATES]
    df, why, meta = replay(arms)
    weeks = {span: meta["expiries"].get(span, []) for span in ("seen", "hold")}
    out = {"cost": COST, "years": round(YEARS, 4), "half_split": str(HALF), **meta,
           "books": {a: {span: book(df, why, a, span, weeks[span]) for span in weeks} for a in arms}}
    n10, chk = out["books"]["N10"]["seen"], out["books"][CHECK]["seen"]
    out["n10_check"] = {"wide_window": n10["total"], "old_window": chk["total"],
                        "difference": n10["total"] - chk["total"]}
    if COST == 0.01:
        gap = n10["total"] - N10_12NOV
        out["n10_check"].update({"12_nov": N10_12NOV, "gap": gap, "trace_first": abs(gap) > GAP_TO_TRACE})
    if not N10_ONLY:
        out["vs_n10"] = {a: against_n10(df, a, weeks["seen"]) for a in CANDIDATES}
        out["lines"] = {a: lines(out["books"][a], out["books"]["N10"], out["vs_n10"][a]) for a in CANDIDATES}
    name = f"steward_strike_n10_{COST:.2f}" if N10_ONLY else f"steward_strike_{COST:.2f}"
    json.dump(out, open(DATA / f"{name}.json", "w"), indent=1, default=str)
    if not df.empty:
        df.to_csv(DATA / f"{name}_trades.csv", index=False)
    print("n10_check", json.dumps(out["n10_check"]))
    for k in ("missing_data", "no_yahoo_history", "earnings_weeks"):
        print(k, json.dumps(out[k]))
    for a in arms:
        for span in ("seen", "hold"):
            b = dict(out["books"][a][span]); b.pop("by_name")
            print(json.dumps(b, default=str))
    if not N10_ONLY:
        for a in CANDIDATES:
            print(a, json.dumps(out["vs_n10"][a]), json.dumps(out["lines"][a]))
        v = verdict()
        if v:
            json.dump(v, open(DATA / "steward_strike_verdict.json", "w"), indent=1)
            print("verdict", json.dumps(v))
