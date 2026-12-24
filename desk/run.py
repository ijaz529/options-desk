"""The desk's sessions — where the agents actually meet the market.

`python -m desk.run steward`  — the income round: pick, gate, place, log.
`python -m desk.run sweep`    — the exit round: apply the mechanical exits.
`python -m desk.run status`   — account, sleeves, positions, no side effects.

Sleeve accounting is derived from the broker's own positions every run (an OCC
symbol carries its underlying, expiry and strike), so there is no state file
to drift from the truth.
"""
from __future__ import annotations

import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

from desk import broker, cli, gates, hunter, log, steward, weekend

# Liquid, boring — and PRICED so one contract fits the gates. The first live
# session vetoed 9 of 10 mega-caps: one 20-delta CSP on SPY is a $76,500
# obligation, one MSFT contract $50k — untradeable under a $20k-per-name cap.
# The sleeve trades names where a contract obliges roughly $8-19k.
UNIVERSE = ["XOM", "CVX", "KO", "WMT", "BAC", "DIS", "UBER", "PFE", "CSCO", "INTC", "T", "GM"]
# The contest ended 4 Sep 2026; the desk now runs open-ended on the same paper
# account (STRATEGY.md "Post-contest operation"). Everything that used to count
# down to a fixed date now counts down to the COMING weekly expiry: its day and its close come
# from the broker's calendar (weekly_expiry), not from a fixed Friday at 20:00 UTC (14 Nov 2026).

OCC = re.compile(r"^([A-Z]+)(\d{6})([CP])(\d{8})$")


def read_positions() -> list[dict]:
    """Positions via the official Alpaca CLI when present (structured JSON,
    env auth — built for agent loops), the SDK as fallback. Same shape either
    way, so every consumer is door-agnostic."""
    if cli.available():
        try:
            return cli.positions()
        except Exception as e:
            log.record("desk", "note", f"CLI read failed ({str(e)[:80]}) — using the SDK door.")
    return broker.positions()


def parse_occ(symbol: str | None) -> tuple[str, date, str, float] | None:
    m = OCC.match(symbol or "")          # a multi-leg order has no symbol of its own
    if not m:
        return None
    u, ymd, cp, strike = m.groups()
    return u, datetime.strptime(ymd, "%y%m%d").date(), cp, int(strike) / 1000


def order_symbols(o: dict) -> list[str]:
    """The contracts a working order names: its own symbol, or a multi-leg order's legs."""
    return [s for s in [o.get("symbol"), *(o.get("legs") or [])] if s]


def steward_spreads(positions: list[dict]) -> dict[tuple[str, date], tuple[dict, dict]]:
    """The Steward's put spreads in the book, (underlying, expiry) -> (short leg, long leg): a short
    put with one long put below it, same name, expiry and size. Both agents keep one position per
    name across the whole book, so a long put beside a short put is the spread's wing, never the
    Hunter's (STRATEGY.md "Built 10 Oct 2026")."""
    shorts: dict = {}
    longs: dict = {}
    for p in positions:
        o = parse_occ(p["symbol"])
        if o and o[2] == "P":
            (shorts if p["qty"] < 0 else longs).setdefault((o[0], o[1]), []).append((p, o[3]))
    out = {}
    for key, ss in shorts.items():
        ls = longs.get(key, [])
        if (len(ss) == 1 and len(ls) == 1 and ls[0][1] < ss[0][1]
                and abs(ls[0][0]["qty"]) == abs(ss[0][0]["qty"])):
            out[key] = (ss[0][0], ls[0][0])
    return out


def _booked_qty(positions: list[dict]) -> dict[str, float]:
    """Signed booked quantity per contract: long > 0, short < 0."""
    out: dict[str, float] = {}
    for p in positions:
        out[p["symbol"]] = out.get(p["symbol"], 0.0) + float(p["qty"])
    return out


def _closes(o: dict, held: dict[str, float]) -> bool:
    """A working order closes a booked position when it trades against its sign."""
    q = held.get(o.get("symbol"), 0.0)
    return (o["side"] == "sell" and q > 0) or (o["side"] == "buy" and q < 0)


def _unfilled(o: dict) -> float:
    return max(float(o["qty"]) - float(o.get("filled_qty", 0.0)), 0.0)


def desk_state(expiry: date | None = None) -> tuple[gates.AccountState, dict]:
    """AccountState for the Risk Officer, derived live from the broker. `expiry` is the
    expiry the proposal would trade into, for the time gate; the coming one by default.

    OPEN ORDERS count like positions: a working short put is an obligation the
    account has already promised, a working buy the premium it has promised.
    Counting only booked positions let three XOM puts stack up in the first live
    hour — each run saw $0 deployed because nothing had filled yet (bug #4,
    28 Aug). A working order that REDUCES a booked position (a sell against a
    long, a buy against a short) closes it and adds nothing; any other order
    counts only its unfilled part (24 Oct 2026)."""
    acct = broker.account_state()
    pos = read_positions()
    booked = {p["symbol"] for p in pos}
    held = _booked_qty(pos)
    spread_risk: list[tuple[str, float]] = []
    for o in broker.open_orders():
        legs = o.get("legs") or []
        if len(legs) == 2:
            # a working two-leg order is a Steward spread: an opening one risks its width; a closing
            # one names contracts already booked, and those are counted below
            a, b = parse_occ(legs[0]), parse_occ(legs[1])
            if a and b and not set(legs) & booked:
                spread_risk.append((a[0], abs(a[3] - b[3]) * 100 * o["qty"]))
            continue
        occ = parse_occ(o["symbol"])
        if not occ:
            continue
        _, _, cp, strike = occ
        if _closes(o, held):
            # the Hunter selling a long put, the Steward buying back a short one: the booked
            # position already carries the risk, and counting the order too would invent one
            continue
        left = _unfilled(o)      # a part-filled order's filled part is already in the book
        if left <= 0:
            continue
        if o["side"] == "sell" and cp == "P":
            pos.append({"symbol": o["symbol"], "qty": -left, "market_value": 0.0,
                        "cost_basis": 0.0, "unrealized_pl": 0.0, "asset_class": "us_option"})
        elif o["side"] == "buy":
            # the premium promised counts against the Hunter's sleeve and the name, as a fill would
            promised = left * o.get("limit_price", 0.0) * 100
            pos.append({"symbol": o["symbol"], "qty": left, "market_value": promised,
                        "cost_basis": promised, "unrealized_pl": 0.0, "asset_class": "us_option"})
    sleeve = {"steward": 0.0, "hunter": 0.0}
    under: dict[str, float] = {}
    # a put spread risks its width, not the short put's whole strike; its wing is not a Hunter long
    spreads = steward_spreads(pos)
    in_spread = {p["symbol"] for pair in spreads.values() for p in pair}
    for (u, _e), (sp, lp) in spreads.items():
        spread_risk.append((u, (parse_occ(sp["symbol"])[3] - parse_occ(lp["symbol"])[3]) * 100 * abs(sp["qty"])))
    for u, notional in spread_risk:
        sleeve["steward"] += notional
        under[u] = under.get(u, 0.0) + notional
    for p in pos:
        if p["symbol"] in in_spread:
            continue
        occ = parse_occ(p["symbol"])
        if occ:
            u, _, cp, strike = occ
            if p["qty"] < 0 and cp == "P":       # short put: the obligation is the risk
                notional = strike * 100 * abs(p["qty"])
                sleeve["steward"] += notional
            elif p["qty"] < 0 and cp == "C":     # covered call: the shares already carry the risk
                continue
            else:                                 # long options: premium is the risk
                notional = abs(p["market_value"])
                sleeve["hunter"] += notional
            under[u] = under.get(u, 0.0) + notional
        elif p["asset_class"] == "us_equity":     # assigned stock counts against its name
            notional = abs(p["market_value"])
            under[p["symbol"]] = under.get(p["symbol"], 0.0) + notional
            # ...and against the Steward's sleeve: the put's obligation, now taken up
            sleeve["steward"] += notional
    minutes = minutes_to_expiry(expiry=expiry)
    today = datetime.now(timezone.utc).date().isoformat()
    tripped = any(r.get("agent") == "risk" and r.get("action") == "veto"
                  and r.get("gate") == "daily-drawdown" and r.get("ts", "")[:10] == today
                  for r in log.rows())
    return gates.AccountState(
        equity=acct["equity"],
        day_start_equity=acct.get("last_equity", acct["equity"]),
        sleeve_used=sleeve, underlying_notional=under,
        minutes_to_expiry=minutes,
        hunter_trial_pnl=hunter_trial_pnl(),
        drawdown_tripped_today=tripped,
    ), acct


def hunter_trial_pnl() -> float:
    """The Hunter's P&L since his trial began (STRATEGY.md "Re-based 30 Sep 2026"): every
    symbol he bought since then, from the log, priced from the broker's fills and marks."""
    syms = {r["symbol"] for r in log.rows()
            if r["agent"] == "hunter" and r["action"].startswith("buy_")
            and r["ts"] >= gates.HUNTER_TRIAL_START and r.get("symbol")}
    return broker.pnl_since(syms, gates.HUNTER_TRIAL_START + "T00:00:00Z")


def next_weekly_friday(today: date | None = None) -> date:
    """The Friday this week's options are written against. Friday itself counts
    until the close — a Friday-morning session still trades that day's expiry —
    and the weekend rolls to the next one."""
    d = today or datetime.now(timezone.utc).date()
    if d.weekday() == 4:                     # Friday
        return d
    return d + timedelta(days=(4 - d.weekday()) % 7)


def weekly_expiry(friday: date) -> tuple[date, datetime]:
    """The weekly expiry of the week that ends on `friday`, and the moment it closes (UTC), from the
    broker's calendar: the week's last trading day, which is the Thursday when the Friday is a
    market holiday (25 Dec 2026, 1 Jan 2027), with that day's own close, early on a half-day
    (27 Nov and 24 Dec 2026). Until 14 Nov 2026 every expiry was taken to be the Friday at
    20:00 UTC: the Steward would have looked for 25 Dec puts that are never listed, and from
    1 Nov the time gate shut an hour early (STRATEGY.md rule 6)."""
    days = broker.trading_days(friday - timedelta(days=4), friday)
    if not days:
        raise RuntimeError(f"the broker's calendar has no trading day in the week to {friday:%d %b %Y}")
    return days[-1]


def minutes_to_expiry(now: datetime | None = None, expiry: date | None = None) -> float:
    """Minutes until the given expiry closes (the coming weekly one by default) — what the time
    gate reads. The close is the calendar's, so a half-day or winter time moves it."""
    now = now or datetime.now(timezone.utc)
    friday = next_weekly_friday(expiry or now.date())
    _, close = weekly_expiry(friday)
    if close <= now:                         # after that expiry's bell — next week's
        _, close = weekly_expiry(friday + timedelta(days=7))
    return (close - now).total_seconds() / 60


def _entries_blocked(agent: str) -> bool:
    """Rule 9: log and stand down when the broker's clock leaves no live session to fill in."""
    is_open, minutes_to_close = broker.market_clock()
    why = gates.session_open_for_entries(is_open, minutes_to_close)
    if why:
        log.record(agent, "hold", why)
        return True
    return False


def stopped_names(rows: list[dict], expiry: date) -> set[str]:
    """Names the Steward was stopped out of on a put (or a put spread) of this expiry: he sells
    nothing more on them until the next one (STRATEGY.md rule 11, 12 Nov 2026). The diary is
    the state, as it is for the Hunter's take-half."""
    out = set()
    for r in rows:
        if r.get("agent") != "steward" or r.get("action") != "stop":
            continue
        for s in [r.get("symbol"), *(r.get("symbols") or [])]:
            occ = parse_occ(s)
            if occ and occ[1] == expiry:
                out.add(occ[0])
    return out


# The owner's decision of 24 Dec 2026 (STRATEGY.md "Judged 23 Dec 2026"): after 60 sessions his bar was
# missed on all three lines and the strike test found nothing to mend, so the Steward is stood down.
# Reopening him is a dated decision written there first; then this is set to "".
STEWARD_STOOD_DOWN = "2026-12-24"


def steward_session() -> None:
    if STEWARD_STOOD_DOWN:
        log.record("steward", "hold",
                   "Stood down by the owner's decision of 24 Dec 2026 (STRATEGY.md \"Judged 23 Dec 2026\"): "
                   "after 60 sessions his bar was missed on all three lines and the strike test found "
                   "nothing to mend, so no put, spread or covered call is sold.")
        return
    # a slot GitHub delivers hours late must not place puts on a shut market (28 Sep 2026)
    if _entries_blocked("steward"):
        return
    state, acct = desk_state()
    positions = read_positions()
    held_unders = {parse_occ(p["symbol"])[0] for p in positions if parse_occ(p["symbol"])}
    # a WORKING order claims its name too — "one position per name" must count
    # promises, not just fills (three stacked XOM puts taught us that)
    orders = broker.open_orders()
    held_unders |= {parse_occ(s)[0] for o in orders for s in order_symbols(o) if parse_occ(s)}
    # ASSIGNED STOCK claims its name as well. Shares carry no OCC symbol, so the KO 88 put
    # assigned on 25 Sep 2026 left 100 shares this check could not see — a second KO put
    # on top would have cleared the concentration gate by $223.
    assigned = {p["symbol"]: p for p in positions
                if p.get("asset_class") == "us_equity" and float(p["qty"]) > 0}
    held_unders |= set(assigned)
    expiry, _ = weekly_expiry(next_weekly_friday())
    stopped = stopped_names(log.rows(), expiry)
    today = datetime.now(timezone.utc).date()
    for u in UNIVERSE:
      try:
        if u in assigned:
            # the wheel's second half: the shares are covered with a call, never added to
            covered_call_round(u, assigned[u], positions, orders, expiry, state)
            continue
        if u in held_unders:
            log.record("steward", "hold", f"Already carrying {u} risk — one position per name.")
            continue
        if u in stopped:
            log.record("steward", "hold",
                       f"Stopped out of a {u} {expiry:%d %b} put already: nothing more is sold on it "
                       "for this expiry (rule 11).", symbol=u)
            continue
        try:
            block = steward.earnings_block(broker.earnings_dates(u), today, expiry)
        except Exception as e:
            block = f"its earnings date could not be read ({str(e)[:80]}), and a put is not sold blind (rule 10)"
        if block:
            log.record("steward", "hold", f"No {u} put this round: {block}.", symbol=u)
            continue
        quotes = broker.weekly_puts(u, expiry)
        p = steward.pick(quotes)
        if p is None:
            # no cash-secured put qualifies: the defined-risk put spread is the fallback
            if put_spread_round(u, quotes, state):
                state, acct = desk_state()
            continue
        proposal = gates.Proposal(agent="steward", symbol=u, kind="csp",
                                  notional=p.strike * 100)
        verdict = gates.review(proposal, state)
        if not verdict.approved:
            log.record("risk", "veto", verdict.because, gate=verdict.gate, symbol=u)
            continue
        order_id = broker.sell_put(p.symbol, p.mid)
        log.record("steward", "sell_put", steward.entry_because(p),
                   symbol=p.symbol, credit=p.mid, order_id=order_id)
        # refresh the sleeve picture so the NEXT name is judged against reality
        state, acct = desk_state()
      except Exception as e:
        # one name's API hiccup must not kill the session — a transient 403
        # mid-run threw away five placements' diary rows on launch day
        # 240, not 110: the broker's buying-power refusal reads "required: X, available: Y"
        # and the old cut fell between them — 51 skips were logged without the one figure
        # that explained them (13–24 Sep 2026)
        log.record("desk", "note", f"{u}: skipped this round — {str(e)[:240]}")
        continue


def put_spread_round(u: str, quotes: list[broker.PutQuote], state: gates.AccountState) -> bool:
    """The fallback when no cash-secured put qualifies (STRATEGY.md "Built 10 Oct 2026"): the
    20/10 put spread, if it pays a tenth of its width. True when an order went in."""
    s = steward.pick_spread(quotes)
    if s is None:
        log.record("steward", "hold",
                   f"No {u} put earns its keep today: nothing in the delta band paid the premium "
                   "floor with a market tight enough to trust, and no 20/10 put spread paid a tenth "
                   "of its width.")
        return False
    verdict = gates.review(gates.Proposal(agent="steward", symbol=u, kind="spread",
                                          notional=s.width * 100), state)
    if not verdict.approved:
        log.record("risk", "veto", verdict.because, gate=verdict.gate, symbol=u)
        return False
    order_id = broker.mleg([(s.long.symbol, "buy", "buy_to_open"),
                            (s.short.symbol, "sell", "sell_to_open")], -s.credit)
    log.record("steward", "sell_spread", steward.spread_because(s), symbol=s.short.symbol,
               symbols=[s.short.symbol, s.long.symbol], credit=s.credit, max_loss=s.max_loss,
               order_id=order_id)
    return True


def covered_call_round(u: str, stock: dict, positions: list[dict], orders: list[dict],
                       expiry: date, state: gates.AccountState) -> None:
    """The wheel's second half (STRATEGY.md "Built 10 Oct 2026"): one call per 100 shares held,
    the coming Friday's, never struck below what the shares cost. A call already written —
    booked or still working — covers its 100 shares."""
    shares = float(stock["qty"])
    written = sum(abs(float(p["qty"])) for p in positions
                  if (o := parse_occ(p["symbol"])) and o[0] == u and o[2] == "C" and float(p["qty"]) < 0)
    held = _booked_qty(positions)      # a sell against a booked LONG call closes it: not a call written
    written += sum(_unfilled(o) for o in orders
                   if (x := parse_occ(o["symbol"])) and x[0] == u and x[2] == "C" and o["side"] == "sell"
                   and not _closes(o, held))
    free = int(shares // 100) - int(written)
    if free < 1:
        log.record("steward", "hold",
                   f"Holding {shares:g} {u} shares, covered by the call already written — the "
                   "wheel's second half is in place.")
        return
    cost = abs(float(stock["cost_basis"])) / shares
    c = steward.pick_call(broker.weekly_calls(u, expiry), cost)
    if c is None:
        log.record("steward", "hold",
                   f"Holding {shares:g} {u} shares uncovered this round: no call in the delta band, "
                   f"struck at or above the ${cost:.2f} they cost, paid the premium floor with a "
                   "market tight enough to trust.")
        return
    proposal = gates.Proposal(agent="steward", symbol=u, kind="covered_call", notional=0.0,
                              short_uncovered=(written + free) * 100 > shares)
    verdict = gates.review(proposal, state)
    if not verdict.approved:
        log.record("risk", "veto", verdict.because, gate=verdict.gate, symbol=u)
        return
    order_id = broker.sell_call(c.symbol, free, c.mid)
    log.record("steward", "sell_call", steward.call_because(c, cost, shares),
               symbol=c.symbol, credit=c.mid, qty=free, order_id=order_id)


HUNTER_COOLDOWN_MIN = 90


def read_failure_because(e: BaseException) -> str:
    """The plain-English diary line for a Hunter session that could not read the tape."""
    text = str(e)
    subs = getattr(e, "exceptions", None)
    while subs:                                   # unwrap ExceptionGroups to the real cause
        e = subs[0]
        text = str(e)
        subs = getattr(e, "exceptions", None)
    if "credit balance is too low" in text:
        why = "the Anthropic API refused the call — the account's credit balance is too low"
    else:
        why = f"the model call failed ({type(e).__name__}: {text[:160]})"
    return (f"The Hunter could not read the tape: {why}. No research, no proposal, nothing "
            "placed. The next session tries again.")


def hunter_session() -> None:
    """Twice a day: Claude reads the tape (and researches it through Alpaca's
    MCP server when available), the desk trades what survives.

    The redundant cron triggers exist so a DROPPED slot retries — not so the
    sleeve doubles. A buy inside the cooldown means this is the retry of a slot
    that already ran, so the session stands down. The two genuine sessions
    (14:xx and 18:xx) are hours apart and unaffected."""
    # The kill switch is deterministic and vetoes every Hunter opening, so ask it BEFORE
    # reading the tape. From 21 to 25 Sep 2026 the desk ran a full Claude + Alpaca-MCP
    # research pass twice a session to propose PYPL and TSLA, then vetoed both on equity
    # every time. Same verdict, none of the spend, and one honest row instead of three.
    if _entries_blocked("hunter"):
        return
    state, _ = desk_state()
    if state.hunter_trial_pnl <= -gates.HUNTER_TRIAL_BUDGET:
        log.record("hunter", "hold",
                   f"Trial budget spent: the Hunter is ${-state.hunter_trial_pnl:,.0f} down since "
                   f"{gates.HUNTER_TRIAL_START}, past his ${gates.HUNTER_TRIAL_BUDGET:,.0f} budget, "
                   "so he stands down without reading the tape.")
        return
    if state.equity < gates.KILL_SWITCH_EQUITY:
        log.record("hunter", "hold",
                   f"Income-only: equity ${state.equity:,.0f} is below the "
                   f"${gates.KILL_SWITCH_EQUITY:,.0f} kill switch, so the Hunter stands down "
                   "without reading the tape.")
        return
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=HUNTER_COOLDOWN_MIN)
    recent = [r for r in log.rows()
              if r["agent"] == "hunter" and r["action"].startswith("buy_")
              and r["ts"] >= cutoff.isoformat()]
    if recent:
        log.record("hunter", "hold",
                   f"Stood down: this sleeve already traded {len(recent)} time(s) within "
                   f"{HUNTER_COOLDOWN_MIN} minutes. The duplicate cron slots are a retry "
                   "for dropped runs, not a licence to double the position.")
        return
    rows = hunter.tape()
    import shutil
    # A failed read is a row too (STRATEGY.md, 2 Oct 2026): on 30 Sep–1 Oct an empty API
    # credit balance crashed every in-session Hunter run and the diary said nothing.
    try:
        if shutil.which("uvx") and os.environ.get("ANTHROPIC_API_KEY"):
            from desk import mcp_bridge
            theses, rejected, trail = mcp_bridge.propose_via_mcp(rows)
            if trail:
                log.record("hunter", "research",
                           f"Worked the tape through Alpaca's MCP server: {len(trail)} read-only "
                           f"tool calls before concluding. Trail: {'; '.join(trail[:6])}")
        else:
            theses, rejected = hunter.propose(rows)
    except BaseException as e:            # ExceptionGroup from the MCP task group included
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        log.record("hunter", "error", read_failure_because(e))
        return
    for why in rejected:
        log.record("hunter", "veto", f"Proposal discarded before the gates: {why}")
    if not theses:
        log.record("hunter", "hold", "Claude read the tape and proposed nothing — "
                   "premium spent on a weak thesis is the only way this sleeve dies.")
        return
    # one position per name — the broker's book, fills and working orders alike,
    # is the truth the diary-based cooldown is not (GS 975 put, bought twice 14 Sep)
    held_unders = {parse_occ(p["symbol"])[0] for p in read_positions() if parse_occ(p["symbol"])}
    held_unders |= {parse_occ(s)[0] for o in broker.open_orders() for s in order_symbols(o) if parse_occ(s)}
    theses, already = hunter.drop_held(theses, held_unders)
    for t in already:
        log.record("hunter", "hold", f"Already carrying {t.symbol} risk — one position per name.")
    # The Hunter's Friday is not always the Steward's: inside three days of the coming
    # expiry it buys the one after (STRATEGY.md, 20 Sep 2026), and the time gate is
    # measured against the Friday it would actually trade into.
    today = datetime.now(timezone.utc).date()
    # In a week whose Friday is a holiday the contracts expire on the Thursday; the three-day
    # floor is still counted to the Friday, a day long (STRATEGY.md rule 6, 14 Nov 2026).
    expiry, _ = weekly_expiry(hunter.target_expiry(today, next_weekly_friday(today)))
    state, _ = desk_state(expiry=expiry)
    for t in theses:
        picked = hunter.contract_for(t, expiry)
        if picked is None:
            log.record("hunter", "hold",
                       f"{t.symbol} thesis approved but no {t.direction} in the delta band "
                       "with a believable market — the idea dies at the chain, not at the desk.")
            continue
        q, qty = picked
        premium = qty * q.mid * 100
        verdict = gates.review(gates.Proposal(agent="hunter", symbol=t.symbol,
                                              kind="long_option", notional=premium), state)
        if not verdict.approved:
            log.record("risk", "veto", verdict.because, gate=verdict.gate, symbol=t.symbol)
            continue
        try:
            order_id = broker.buy_option(q.symbol, qty, q.mid)
        except Exception as e:
            # A broker refusal is a decision too — log it and stand down on this
            # ticket. First seen 1 Sep: options buying power read 0 minutes after
            # the steward reserved cash for four fresh puts; the ticket died at
            # the broker and took the whole session (and its diary) with it.
            log.record("hunter", "hold",
                       f"{t.symbol}: the broker refused the ticket — {str(e)[:160]}. "
                       "Stood down on this thesis; the later slot retries with fresh buying power.")
            continue
        log.record("hunter", f"buy_{t.direction}",
                   f"{t.thesis} — {qty}× {q.symbol} at ~{q.mid:.2f} (${premium:,.0f} premium, "
                   f"the whole downside). Invalidation: {t.invalidation}",
                   symbol=q.symbol, qty=qty, premium=premium, order_id=order_id)
        state, _ = desk_state(expiry=expiry)


def weekend_session() -> None:
    """Saturday: the crypto sleeve decides. Long the mover or stay in cash."""
    held = {p["symbol"] for p in read_positions() if p["asset_class"] == "crypto"}
    if held:
        log.record("hunter", "hold", f"Weekend sleeve already deployed ({', '.join(sorted(held))}) "
                   "— one decision per weekend; the exits do the rest.")
        return
    state, _ = desk_state()
    for pair, notional, because in weekend.entries(weekend.momentum_24h()):
        if not pair:
            log.record("hunter", "hold", because)
            continue
        verdict = gates.review(gates.Proposal(agent="hunter", symbol=pair,
                                              kind="crypto_spot", notional=notional), state)
        if not verdict.approved:
            log.record("risk", "veto", verdict.because, gate=verdict.gate, symbol=pair)
            continue
        order_id = broker.crypto_notional(pair, "buy", notional)
        log.record("hunter", "buy_crypto", because, symbol=pair, notional=notional, order_id=order_id)


def derisk() -> None:
    """Flatten the book: everything to cash, P&L marked. Was the contest's final
    scheduled session; post-contest it is MANUAL ONLY (workflow_dispatch), because
    an open-ended desk has no last day and nothing should flatten it on a clock."""
    state, _ = desk_state()
    for p in read_positions():
        occ = parse_occ(p["symbol"])
        if occ:
            qty = int(abs(p["qty"]))
            per = abs(p["market_value"]) / (100 * max(qty, 1))
            if p["qty"] < 0:
                order_id = broker.buy_to_close(p["symbol"], round(per * 1.03, 2))
                log.record("steward", "close", "De-risk: buying back the short leg — flat is the trade.",
                           symbol=p["symbol"], order_id=order_id)
            else:
                order_id = broker.sell_option(p["symbol"], qty, round(per * 0.97, 2))
                log.record("hunter", "close", "De-risk: selling the long leg — flat is the trade.",
                           symbol=p["symbol"], order_id=order_id)
        elif p["asset_class"] == "crypto" and p["qty"] > 0:
            order_id = broker.crypto_notional(p["symbol"], "sell", abs(p["market_value"]))
            log.record("hunter", "close", "De-risk: weekend sleeve to cash.",
                       symbol=p["symbol"], order_id=order_id)


def sweep() -> None:
    """Mechanical exits, both sleeves; closing risk is always allowed."""
    # No order outlives its session (STRATEGY.md rule 8): a limit that survived
    # overnight was priced off a dead session and only fills adversely.
    today = datetime.now(timezone.utc).date()
    working = set()
    for o in broker.open_orders():
        if datetime.fromisoformat(o["created_at"]).date() < today:
            broker.cancel_order(o["id"])
            log.record("desk", "cancel",
                       f"Cancelled the overnight order on {', '.join(order_symbols(o))}: its limit was "
                       "priced off yesterday's session, and a stale limit only fills when the market "
                       "has moved against it. The next session re-prices from a live chain.",
                       symbol=o["symbol"])
        else:
            working.update(order_symbols(o))
    positions = read_positions()
    # The Steward's put spreads close as one two-leg order, on the put's own exits
    # (STRATEGY.md "Built 10 Oct 2026"); their legs are never swept one by one below.
    spreads = steward_spreads(positions)
    in_spread = {p["symbol"] for pair in spreads.values() for p in pair}
    for (u, exp), (sp, lp) in spreads.items():
        if sp["symbol"] in working or lp["symbol"] in working:
            continue
        qty = int(abs(sp["qty"]))
        credit = (abs(sp["cost_basis"]) - abs(lp["cost_basis"])) / (100 * qty)
        cost = (abs(sp["market_value"]) - abs(lp["market_value"])) / (100 * qty)
        fire = steward.exit_action(entry_credit=credit, current_mid=cost)
        if fire:
            kind, because = fire
            order_id = broker.mleg([(sp["symbol"], "buy", "buy_to_close"),
                                    (lp["symbol"], "sell", "sell_to_close")],
                                   round(max(cost, 0.01) * 1.05, 2), qty=qty)
            log.record("steward", kind, f"{u} {exp:%d %b} put spread: {because}",
                       symbols=[sp["symbol"], lp["symbol"]], order_id=order_id)
    for p in positions:
        # A contract with a close already working is spoken for: a second close order is
        # refused by the broker ("insufficient qty available") and, uncaught, it ended the
        # whole sweep — every later position went unchecked (5 Oct 2026, four sweeps lost).
        if p["symbol"] in working or p["symbol"] in in_spread:
            continue
        if p["asset_class"] == "crypto" and p["qty"] > 0:
            fire = weekend.exit_action(entry_cost=abs(p["cost_basis"]), market_value=abs(p["market_value"]))
            if fire:
                kind, because = fire
                order_id = broker.crypto_notional(p["symbol"], "sell", abs(p["market_value"]))
                log.record("hunter", kind, because, symbol=p["symbol"], order_id=order_id)
            continue
        occ = parse_occ(p["symbol"])
        if not occ:
            continue
        if p["qty"] > 0:      # hunter long options
            qty = int(p["qty"])
            entry = abs(p["cost_basis"]) / (100 * qty)
            current = abs(p["market_value"]) / (100 * qty)
            # The session before expiry is the last one this book is allowed to see.
            because = hunter.expiry_exit(occ[1], today)
            if because:
                order_id = broker.sell_option(p["symbol"], qty, round(current * 0.98, 2))
                log.record("hunter", "expiry_exit", because, symbol=p["symbol"], qty=qty, order_id=order_id)
                continue
            # The diary is the state: a take_half row on this contract means the
            # remainder is a runner, whose stop sits at entry rather than half.
            took_half = any(r.get("symbol") == p["symbol"] and r["action"] == "take_half"
                            for r in log.rows())
            fire = hunter.exit_action(entry=entry, current=current, qty=qty, took_half=took_half)
            if fire:
                kind, close_qty, because = fire
                order_id = broker.sell_option(p["symbol"], close_qty, round(current * 0.98, 2))
                log.record("hunter", kind, because, symbol=p["symbol"], qty=close_qty, order_id=order_id)
            continue
        u, _, cp, strike = occ
        credit = abs(p["cost_basis"]) / (100 * abs(p["qty"]))
        current = abs(p["market_value"]) / (100 * abs(p["qty"]))
        # a short call is the Steward's covered call: it takes profit and has no stop
        # (STRATEGY.md "Built 10 Oct 2026"); a short put keeps both exits
        fire = (steward.call_exit_action if cp == "C" else steward.exit_action)(
            entry_credit=credit, current_mid=current)
        if fire:
            kind, because = fire
            if kind == "stop" and cp == "P":
                # a stop is not placed on a price a put cannot have (rule 12, the PFE 29 put of 29 Oct 2026)
                try:
                    spot = broker.spot_price(u)
                except Exception:
                    spot = None            # no share price: the stop goes in as it always did
                if spot is not None and not steward.believable_put_mark(strike, spot, current):
                    log.record("steward", "hold",
                               f"{u} {strike:g} put: the broker marks it at {current:.2f} with the shares at "
                               f"{spot:.2f}, more than a put at that strike can be worth. No stop is placed "
                               "on a price like that (rule 12); the next sweep reads it again.",
                               symbol=p["symbol"])
                    continue
            order_id = broker.buy_to_close(p["symbol"], round(current * 1.02, 2), qty=int(abs(p["qty"])))
            log.record("steward", kind, because, symbol=p["symbol"], order_id=order_id)


def status() -> None:
    state, acct = desk_state()
    print(f"equity ${state.equity:,.2f} · steward ${state.sleeve_used['steward']:,.0f} deployed "
          f"· hunter ${state.sleeve_used['hunter']:,.0f} · "
          # the date the countdown runs to: after Friday's bell that is next week's expiry
          f"expiry {(datetime.now(timezone.utc) + timedelta(minutes=state.minutes_to_expiry)).date()} "
          f"in {state.minutes_to_expiry / 1440:.1f} days "
          f"· kill switch ${gates.KILL_SWITCH_EQUITY:,.0f}")
    for p in read_positions():
        print(f"  {p['symbol']:>22} qty {p['qty']:>10} mv ${p['market_value']:>10,.2f} "
              f"pl ${p['unrealized_pl']:>8,.2f}")
    # The Hunter's trial (STRATEGY.md "Re-based 30 Sep 2026"): his P&L from the broker's own
    # fills and marks, and how many buys the diary holds. The verdict (24 Oct 2026) kept him with
    # the $2,000 budget permanent, still counted from 30 Sep.
    buys = sum(1 for r in log.rows() if r["agent"] == "hunter" and r["action"].startswith("buy_")
               and r["ts"] >= gates.HUNTER_TRIAL_START)
    print(f"  hunter trial since {gates.HUNTER_TRIAL_START}: ${state.hunter_trial_pnl:+,.0f} "
          f"of the ${gates.HUNTER_TRIAL_BUDGET:,.0f} budget · {buys} buy(s) logged")
    # one diary row per status, so the weekly slots leave a record (16 Oct 2026)
    from desk import team
    log.record("desk", "status",
               f"{team.config()['name']}: equity ${state.equity:,.2f} · "
               f"{state.equity / gates.BASELINE_EQUITY - 1:+.2%} on the ${gates.BASELINE_EQUITY:,.0f} "
               f"baseline · hunter trial ${state.hunter_trial_pnl:+,.0f} after {buys} buy(s)",
               equity=round(state.equity, 2), baseline=gates.BASELINE_EQUITY,
               hunter_trial_pnl=round(state.hunter_trial_pnl, 2), hunter_buys=buys)


# Which sessions belong to which team (STRATEGY.md "How teams are kept apart").
def orders(days: int = 14) -> None:
    """The broker's closed orders of the last `days` days, one line each, oldest first. Read-only:
    nothing is placed and no diary row is written. It is how the diary is checked against what the
    broker did (5 Dec 2026: the 2 Dec 14:55 sweep's two rows were never pushed)."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    def val(x):
        return getattr(x, "value", x)
    for o in sorted(broker.closed_orders_since(since), key=lambda o: str(o.submitted_at)):
        legs = ",".join(l.symbol for l in (getattr(o, "legs", None) or []))
        print(f"{o.submitted_at} filled {o.filled_at} {o.symbol or legs} {val(o.side)} qty {o.qty} "
              f"filled {o.filled_qty} limit {o.limit_price} avg {o.filled_avg_price} "
              f"{val(o.status)} id {o.id}")


WHEELHOUSE_SESSIONS = {"steward": steward_session, "hunter": hunter_session, "sweep": sweep,
                       "weekend": weekend_session, "derisk": derisk, "status": status,
                       "orders": orders}


def main(cmd: str) -> int:
    from desk import team, teams_run
    sessions = {"wheelhouse": WHEELHOUSE_SESSIONS,
                "collar": {"collar": teams_run.collar_session, "status": teams_run.team_status},
                "condor": {"condor": teams_run.condor_session, "status": teams_run.team_status}}[team.TEAM]
    if cmd not in sessions:
        print(f"'{cmd}' is not a {team.TEAM} session (known: {', '.join(sorted(sessions))}).")
        return 2
    # The wall between teams: the keys in hand must open THIS team's account, or nothing runs.
    if team.config()["account"] is None:
        problem = team.account_problem(None)
    elif not broker._KEY or not broker._SECRET:
        problem = (f"No API keys are set for {team.config()['name']} "
                   f"(ALPACA_API_KEY_ID{team.KEY_SUFFIX}) — nothing is read and nothing is placed.")
    else:
        actual = broker.account_number()
        problem = team.account_problem(actual)
        if not problem:
            # the log of a public repo is public: the account is named by its tail only
            print(f"{team.config()['name']}: keys open …{actual[-4:]}, this team's own account.")
    if problem:
        print(problem)
        if cmd != "status":
            log.record("desk", "refuse", problem)
        return 0
    sessions[cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "status"))
