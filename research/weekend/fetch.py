"""Fetch hourly bars for weekly options around every weekly expiry, plus the underlying's hourly
bars. Read-only Alpaca market data (option history starts Feb 2024).

    fetch.py SYMBOL [START [END [PUT_LO PUT_HI]]]      dates as YYYY-MM-DD; END defaults to yesterday;
                                                     the put window defaults to 0.88 1.03 of the price

Output: data/<SYMBOL>_opt.pkl, data/<SYMBOL>_stk.pkl, and data/calendar.json (the market's closes).

The put window became two arguments on 13 Dec 2026: the Steward's strike test reads 0.77 to 1.06
(docs/STEWARD_STRIKE_PREREG.md). From the same date a half-day's close is the last hourly bar that
opens before the market's own close (13:00 New York), not the 15:00 bar, which is after hours or
missing then: until then the strikes of an expiry whose reference day was a half-day were built
around an after-hours price, or not fetched at all where that bar was missing."""
import datetime as dt, json, sys, math
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from zoneinfo import ZoneInfo
from alp import get, raw, DATA

NY = ZoneInfo("America/New_York")
OPT = "https://data.alpaca.markets/v1beta1/options/bars"
STK = "https://data.alpaca.markets/v2/stocks/bars"
SYM = sys.argv[1] if len(sys.argv) > 1 else "SPY"
START = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2024, 2, 5)
END = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else dt.date.today() - dt.timedelta(days=1)
PUT_LO = float(sys.argv[4]) if len(sys.argv) > 4 else 0.88     # the put window, as fractions of the
PUT_HI = float(sys.argv[5]) if len(sys.argv) > 5 else 1.03     # reference price
CAL = "https://paper-api.alpaca.markets/v2/calendar"            # the broker's calendar, as the desk reads it
WINDOW = 14                      # calendar days before expiry: covers the 14- and 7-day weekends
# the free data plan refuses share prices under 15 minutes old: stop well short of now
STK_END = min(dt.datetime.combine(END + dt.timedelta(days=1), dt.time(), dt.timezone.utc),
              dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20))
DATA.mkdir(exist_ok=True)

def frame(bars, sym):
    df = pd.DataFrame(bars.get(sym, []))
    if df.empty: return df
    df["t"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    return df[["t", "o", "c", "n", "v"]]

stk = frame(get(STK, {"symbols": SYM, "timeframe": "1Hour", "start": f"{START - dt.timedelta(days=20)}T00:00:00Z",
                      "end": STK_END.strftime("%Y-%m-%dT%H:%M:%SZ"), "feed": "sip", "adjustment": "raw",
                      "limit": 10000})["bars"], SYM)
# the market's closes, read before anything is written so a failed call leaves the old files whole,
# and kept beside the bars so a replay reads the same ones: "16:00", or "13:00" on a half-day
cal = {c["date"]: c["close"] for c in raw(CAL, {"start": str(START - dt.timedelta(days=20)), "end": str(END)})}
stk.to_pickle(DATA / f"{SYM}_stk.pkl")
if (DATA / "calendar.json").exists():
    cal = {**json.load(open(DATA / "calendar.json")), **cal}
json.dump(cal, open(DATA / "calendar.json", "w"), indent=0, sort_keys=True)

def close_bar_hour(d):
    """The hour of the bar whose close is the day's close: 15 on a full day, 12 on a 13:00 half-day."""
    h = int(cal.get(str(d), "16:00")[:2])
    return 15 if h >= 16 else h - 1

# trading days = days with a regular-session 9:00 ET bar
days = sorted({t.date() for t in stk["t"] if t.hour == 9})
close_px = {t.date(): c for t, c in zip(stk["t"], stk["c"]) if t.hour == close_bar_hour(t.date())}
# weekly expiry = last trading day of each Mon–Fri week
weeks = {}
for d in days:
    if d < START or d > END: continue
    k = d - dt.timedelta(days=d.weekday())
    weeks[k] = max(weeks.get(k, d), d)
expiries = sorted(weeks.values())

def step_for(px):
    return 1.0 if (SYM in ("SPY", "QQQ", "IWM") or px >= 100) else 0.5

def symbols(exp):
    ref_day = max([d for d in days if d <= exp - dt.timedelta(days=WINDOW)] or [days[0]])
    s = close_px.get(ref_day)
    if s is None: return [], None
    st = step_for(s)
    out = []
    for cp, lo, hi in (("P", PUT_LO, PUT_HI), ("C", 0.97, 1.12)):
        k = math.floor(s * lo / st) * st
        while k <= s * hi + 1e-9:
            out.append(f"{SYM}{exp:%y%m%d}{cp}{int(round(k * 1000)):08d}")
            k = round(k + st, 2)
    return out, s

def fetch(exp):
    syms, s = symbols(exp)
    rows = []
    for i in range(0, len(syms), 100):
        chunk = syms[i:i + 100]
        try:
            d = get(OPT, {"symbols": ",".join(chunk), "timeframe": "1Hour",
                          "start": f"{exp - dt.timedelta(days=WINDOW)}T00:00:00Z",
                          "end": f"{exp + dt.timedelta(days=1)}T00:00:00Z", "limit": 10000})
        except Exception as e:
            print("ERR", exp, e, flush=True); continue
        for sym, bars in d["bars"].items():
            for b in bars:
                rows.append((sym, b["t"], b["o"], b["c"], b["n"], b["v"]))
    return exp, rows

all_rows = []
with ThreadPoolExecutor(max_workers=4) as ex:
    for n, (exp, rows) in enumerate(ex.map(fetch, expiries), 1):
        all_rows.extend(rows)
        if n % 20 == 0 or n == len(expiries):
            print(f"{SYM}: {n}/{len(expiries)} expiries, {len(all_rows):,} bars", flush=True)
opt = pd.DataFrame(all_rows, columns=["sym", "t", "o", "c", "n", "v"])
opt["t"] = pd.to_datetime(opt["t"], utc=True).dt.tz_convert(NY)
opt.to_pickle(DATA / f"{SYM}_opt.pkl")
print(SYM, "done:", len(opt), "bars,", opt["sym"].nunique(), "contracts,", len(expiries), "expiries")
