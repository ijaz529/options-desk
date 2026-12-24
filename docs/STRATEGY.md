# Strategy specification

The contract for the week. Code implements this page; if the two diverge, this
page is amended first, then the code. (A habit imported from Alfred.)

**This page is the contract for Team 1, "The Wheelhouse"** (named 2 Oct 2026): the Steward,
the Hunter and the Risk Officer, sharing one account and one record. Other teams, each on
its own account, are researched in `docs/TEAMS.md`; none exists until its rules are written
here.

## Post-contest operation (amended 13 Sep 2026)

The hackathon ended Fri 4 Sep 2026 at 15:00 UTC with the account at **$93,630**
(−6.4% on the $100,000 start). The desk kept running on its schedule afterwards
and **traded nothing for nine days**, which was the contest scaffolding doing
exactly what it was written to do rather than a fault:

- `CONTEST_END` was a fixed date now in the past, so `minutes_to_contest_end`
  went negative and the **time gate vetoed every new position** as though the
  desk were permanently inside the last three hours.
- The steward also targeted the 4 Sep expiry — a date that no longer exists.
- The **kill switch was a fixed $96,000**, i.e. 4% below the contest's starting
  equity. At $93,630 it was tripped permanently, so the Hunter and the weekend
  sleeve were shut for good and only the Steward could ever have traded.

The desk now runs as an **open-ended paper desk** on the same account, under the
same strategy, so its behaviour can be watched over weeks rather than one week:

1. **No contest clock.** The Steward and Hunter target the **coming weekly
   Friday expiry**, rolling. The time gate is re-expressed against that expiry:
   no new position inside the final **3 hours before the expiry it would trade
   into** — a weekly opened three hours before it expires is a coin toss, which
   was the gate's real purpose.
2. **The kill switch is a fraction, not a figure.** It is **96% of a stated
   baseline**, preserving the original 4% meaning. The baseline is reset to the
   equity at the start of each monitoring period and is written in the code with
   its date; on 13 Sep 2026 it is **$93,630**, so the switch sits at ~$89,885.
   Resetting the baseline is an explicit, dated decision — never silent — because
   it forgives prior losses and must be visible when reading the record.
3. **De-risk is manual only.** It was scheduled for the contest's final session;
   with no final session it runs only on `workflow_dispatch`.

## Judged 23 Dec 2026 — the Steward after 60 sessions, and stood down *(drafted by Claude on 24 Dec; adopted by the owner the same day)*

**The record.** Sessions 1 to 60, from Wed 30 Sep to Wed 23 Dec 2026, from the diary (the two rows
the 2 Dec sweep lost are counted, rebuilt from the broker's orders) and the broker's equity.

| | Puts closed | Stopped | Net premium at the diary's exit prices |
|---|---|---|---|
| 30 Sep to 11 Nov, sessions 1 to 31, before rules 10 to 12 | 70 | 33 (47.1%) | −$3,024 |
| 12 Nov to 23 Dec, sessions 32 to 60, with rules 10 to 12 | 38 | 17 (44.7%) | −$344 |
| All 60 sessions | 108 | 50 (46.3%) | −$3,368 |

- The 58 puts that took profit kept $27.53 each on average; the 50 stopped cost $99.30 each.
- Intel was 26 of the puts and −$2,246 of the result.
- No put was assigned and no spread was sold. One covered call was written, on the KO shares
  assigned in September.
- **Equity at the close of 23 Dec: $83,986.26**, all cash, −$4,996.74 (−5.62%) on the $88,983
  baseline. The Hunter's trial is −$2,508 of the fall.
- The diary's exit prices are marks, not fills: for 30 Sep to 11 Nov the broker's fills came to
  −$2,808 ("Amended 12 Nov 2026") against the −$3,024 above. So the rows do not sum exactly to
  the equity.

**Against his bar** (Review goals):

| Bar | At 60 sessions | Met |
|---|---|---|
| Equity above the $88,983 baseline after costs | $83,986.26 | no |
| No kill-switch trip | tripped on 9 Nov, session 29 | no |
| Stops under a third of puts sold | 50 of 108, 46.3% | no |

**The row's remedy, spent.** As his row says for a miss, the strike and premium-floor rules went to
a pre-registered test (`docs/STEWARD_STRIKE_PREREG.md`, run on 24 Dec). Its result: moved one at a
time, no strike or floor met all six lines of the bar. Rules 2 and 3 stay as written.

Every history his rules have been replayed on says the same:
- his twelve names over 2.6 years, at a cent a share, came to about nothing: −$546 on 12 Nov, and
  +$227 on 24 Dec on the wider strikes;
- at three cents they lose about $1,730 a year;
- index funds as put spreads lost $16,579 (12 Nov).

**The decision the row leaves to the owner.** *(Owner.)* Whether he keeps running:

1. **Stand him down (recommended).**
   - From a stated session no put is sold. The Steward's round writes one hold row saying so.
   - The sweeps still close anything open (nothing is open), and the Wheelhouse holds cash.
   - The Hunter stays locked out, and the 60-session record stays as it is.
   - Why: the live record and both replays agree that these rules do not earn their costs, and no
     strike or floor tried did better. Selling them on records a loss already measured.
   - To build: a stand-down in `steward_session` with a test, and this page amended on the same date.
2. **Keep him running, unchanged, as a paper record.**
   - Before any further session, his review row is rewritten: a judgement date or trade count, a
     bar, a baseline ($88,983 kept or a re-base, saying which), and whether the 9 Nov trip still
     counts.
   - On the evidence above, he would earn about nothing at a cent a share and lose at real costs.
3. **Change him.** Only through a new pre-registered test on data not yet read.
   - This history is spent for the strike and the floor.
   - Index funds failed on 12 Nov.
   - The floor in cents (C30) did better than his rules on the replayed years but failed the bar,
     so it is a question for new data, not this history.
   - A test on new data would take months of sessions.

**The owner's decision, 24 Dec 2026: he is stood down.**
- From 24 Dec 2026 no put, put spread or covered call is sold. Every Steward round writes one hold
  row saying so before it reads anything (`run.STEWARD_STOOD_DOWN`).
- The sweeps keep closing anything open (nothing is). The Hunter stays locked out, so the
  Wheelhouse holds cash. Its Friday status row goes on.
- His 60-session record stays as it stands, read in its two parts.
- Reopening him is a dated decision written here, and only after a pre-registered test on data not
  yet read (choice 3 above).

## Amended 12 Nov 2026 — the Steward after six weeks: earnings, re-entry and a price check

**The reading that led here.** From the broker's own fills, 30 Sep to 11 Nov 2026, with the
account at **$84,325** (−5.2% on the $88,983 baseline, under the $85,424 switch). QQQ fell from
760 to 647 between 6 Oct and 5 Nov, and Intel from 112 to 52.

| | Trades | Winners | Result |
|---|---|---|---|
| The Steward's short puts | 70 | 38 | −$2,808 |
| The Hunter's long options | 48 | 12 | −$2,591 |

- **One name is two-thirds of the Steward's loss.** Intel: 17 puts, −$1,823. The 30 Oct 86 put
  was sold on 28 Oct, the company reported after the close on 29 Oct, the shares opened 29%
  lower, and the put was bought back at 17.95 against 1.31 collected: −$1,664. He then sold
  Intel puts at lower strikes again in the same week, and the week after, three times each.
- **One price was not a price.** On 29 Oct the Pfizer 30 Oct 29 put was bought back at **4.90**
  against 0.08 collected, −$482. Pfizer did not trade below 29.50 that week: a 29 put could not
  be worth 4.90. The sweep read the broker's mark, believed it, and paid it.
- **The stop is not the fault.** Of 31 losing puts that have since expired, 17 finished out of
  the money and would have kept their credit. Holding all 31 to expiry would still have lost
  more: $5,327 of intrinsic value against the $3,826 actually lost. The stop stays as written.
- **The wins are small.** The average winner kept $29 and the average loser cost $122. That is
  the universe and the one-contract size, and it is the subject of the index test below, not of
  a rule changed here.

**The owner's decision, 12 Nov 2026.** The review goals say a rule is changed by a
pre-registered test, never by hand after a bad week. Rules 10 and 11 below are changed by hand,
inside the Steward's 60-session record, on the owner's instruction, because each answers one
identified fault and neither moves a strike, a delta or a premium floor. The record carries the
date: the Steward's sessions from 12 Nov are read with these rules, the sessions before without.
His judgement day (about 24 Dec) and his bar are unchanged.

10. **No put through an earnings report.** No cash-secured put and no put spread is opened on a
    name that reports between today and the expiry, both days included. The date is Yahoo's
    (`broker.earnings_dates`). If the newest date Yahoo holds is more than 80 days before the
    expiry, the next report is due and not yet dated, and the name is also left alone. A fund
    has no report and is not affected. If the date cannot be read at all, no put is sold on
    that name that session: a put is not sold blind. Each case writes a `hold` row. The covered
    call is not affected: the shares carry the report whether or not a call is written.
11. **No second put on a name stopped out for the same expiry.** Once the Steward has been
    stopped out of a put (or a put spread) on a name, he sells nothing more on that name for
    that expiry. The next expiry starts clean. The state is the diary: a `stop` row whose
    contract carries the name and the expiry. A stop whose diary row has not yet been committed
    when the next session starts can be missed; the sweeps run twenty minutes apart and the
    Steward twice a day, so the window is small, and it is named here rather than hidden.
12. **A stop is not placed on a price a put cannot have.** Before a short put is bought back on
    its stop, the mark is checked against the shares: a put is worth at most its intrinsic
    value (strike less the share price, never below zero) plus time value, and for a contract
    with a week or less to run the time value is capped at 6% of the strike. A mark above that
    is not believed: no order goes in, a `hold` row says so, and the next sweep reads it again.
    If the share price cannot be read, the stop goes in as before. Take-profits are untouched
    (a mark that low costs nothing to act on). This is a check on an input, not a new exit.

**The Hunter is locked out, by his own rule, since 10 Nov 2026.** His trial figure reached
−$2,538 at 15:06 UTC that day after 52 buys, past the $2,000 budget made permanent on 24 Oct,
and −$2,508 at the 11 Nov close with nothing left open. Calls lost $3,212; puts made $621 in a
market that fell 15%. The 22 positions closed within a day of entry lost $9,835 between them
(3 winners); the 21 held longer made $7,318 (8 winners). That split is a lead and no more: a
position closed in a day is usually one that hit its stop. **He stays out.** Nothing reopens him
short of a dated decision written here, and the comparison against random picks pre-registered
on 14 Oct (`docs/HUNTER_NULL_PREREG.md`), still not run, comes before any such decision.

**A fault mended in passing: the trial figure read at most 500 orders.** `broker.pnl_since`
asked the broker for closed orders with a limit of 500 and no second page. 295 had been placed
since 30 Sep, so nothing was yet lost, and it would have gone wrong about mid-December by
dropping the oldest fills. It now reads every page.

**Still to be tested, not changed here: the Steward on index funds.** The replay of 10 Oct found
his rules earned about nothing on his twelve names over 136 weeks against +6.7% on SPY, as a
by-product nobody acted on. Moving him to index funds or to defined-risk spreads on them is a
change of universe and of structure, which the review goals reserve for a pre-registered test.
That test is written in `docs/STEWARD_INDEX_PREREG.md` before its data is read.

**Tested the same day, and not adopted.** Put spreads on SPY, QQQ and IWM, sized to a worst case
of $5,000 a fund, over 135 weeks from March 2024: **−$16,579** at a cent a share, against −$195
for his twelve names. All six lines of the bar failed; held to expiry with no exits the spreads
lost more. A spread that collects 12% of its width has to win nine times in ten. The names
themselves earned about nothing, and the weeks holding an earnings date made $351 between them,
so rule 10 is a guard against a gap and not a source of income. The full tables are in the
pre-registration. He stays on his twelve names; the question is closed until his review.

## Built 10 Oct 2026 — the put spread, for when a cash-secured put does not pay

"Defined-risk put spreads when IV is thin" has been in the capital plan since August, and the
26 Sep note admitted them under income-only, with no code. These are their terms, taken from the
Steward's put and the Tollgate's credit rule wherever one exists:

1. **When.** A name on which no cash-secured put qualifies this session — in thin volatility,
   nearly always because none pays the 0.15% floor. The spread is the fallback, never a
   replacement for a put that qualifies. Allowed under income-only.
2. **Short leg.** The put the cash-secured rule looks for — delta −0.21 to −0.12, nearest
   −0.20, a market no wider than 20% of its mid — expiring the coming Friday.
3. **Long leg.** The put nearest −0.10 delta below the short strike, same expiry (a 20/10
   spread), so the width follows each name's own strikes and volatility.
4. **Floor.** The net credit must be at least **10% of the width** — the Tollgate's standard
   for a credit structure.
5. **Size.** One spread per name, one position per name as ever. The risk the gates count is
   the width × 100.
6. **Exits.** The put's own, each as one two-leg closing order: take profit when it can be
   bought back for 35% of the credit, stop at twice the credit. Otherwise it is held to expiry.
   A short leg that finishes in the money is assigned like any put (and the shares are wheeled
   with covered calls); if both legs finish in the money the loss is the width less the credit.
7. **Telling it apart.** A long put beside a short put on the same name and expiry is the
   spread's wing, not a Hunter position: both agents keep one position per name across the
   whole book, so the two never share a name.

## Built 10 Oct 2026 — the wheel's second half: the covered call

"Assigned stock is sold with a covered call the next session" has been in the exit rules since
August with no code, and the KO shares assigned on 25 Sep sat uncovered for two weeks. The rule
had no strike, expiry or exits; these are its terms, the put's mirrored wherever they apply:

1. **When.** Every Steward session in which shares are held and not yet covered: the next one
   after an assignment, and again after a covered call expires or is bought back.
2. **What.** One call per 100 shares held (in practice one — one put is 100 shares), expiring
   the **coming Friday**, the same weekly cycle as the puts.
3. **Strike.** At or nearest *above* the 20-delta strike — delta 0.12 to 0.21, nearest 0.20 —
   and **never below what the shares cost** (the broker's cost basis per share). A called-away
   share is then always sold at or above its price, and the name goes back to puts at a profit.
   If nothing qualifies, the shares stay uncovered that session and the diary says why.
4. **Premium.** At least 0.15% of the strike (rule 3), in a market no wider than 20% of its mid.
5. **Exits.** Take profit at 65% of the premium (buy back; the shares are covered again next
   session). **No stop:** the call can only lose what the shares gain above the strike, so
   buying it back at double would sell the same upside twice. Otherwise it expires, or the
   shares are called away at the strike — the wheel turning.
6. **The Risk Officer.** A covered call opens no new risk, so it uses no sleeve and adds nothing
   to the name's concentration, and it is allowed under income-only (it is income on stock the
   account already holds). The no-naked-shorts gate refuses any call the shares do not fully
   cover; the time gate still applies.

Assigned stock is the one exception to "flat or defined-risk by each Friday's close": it is held,
and wheeled, until it is called away — the risk the put accepted when it was sold.

## Tested 10 Oct 2026 — the weekend, and not adopted

**Why.** A paper from the Omen exchange (9 Oct 2026) and two studies (Jones & Shemesh, *Journal
of Finance* 2018; Papagelis, *Journal of Futures Markets* 2025) say listed options lose more over
a weekend than over a weeknight, so a seller should hold through it and a buyer should not. The
Steward sells on Monday for that Friday and is flat every weekend; the Hunter can carry a bought
option over one. Measured before anything changes, as this page requires.

**How.** Alpaca's hourly option bars, February 2024 (March for single names) to 9 Oct 2026: SPY
and the Steward's twelve names, every weekly expiry, the two weeks before each. (1) Returns with
the stock move hedged out, weekend (Friday close → Monday close) against weeknights at similar
days to expiry. (2) The Steward's own rules replayed — the 20-delta band, the 0.15% floor, take
profit at 65%, stop at 2× — sold Monday ~10:00 for that Friday (today) against Friday's close
for the next Friday, $0.01 a share taken on every fill.

**What it found.**
- **Weekend against weeknight, hedged.** SPY options lose 2–4% more of their premium over a
  weekend, in all four groups, none significant on its own (t −1.0 to −1.5). On the twelve names
  the gap in puts disappears once days the stock moved more than 4% are left out (earnings fall on
  weeknights): −8.6% against −8.6%. Only out-of-the-money calls keep a weekend gap (−4.2 points,
  t −2.1), and the desk does not sell those.
- **The Steward's cycle.** SPY: +0.055% of cash a week today against +0.049% Friday-to-Friday
  (worst week −0.73% against −1.29%). The twelve names as one book: −0.004% against +0.006%
  (worst week −0.96% against −1.04%). Matched week by week the difference is noise (t 0.17 for
  both). The weekend itself added +0.02% a week on SPY and −0.01% on the names.
- **The Hunter.** Bought options near the money show no weekend gap on the twelve names; on SPY
  about 2–3% of premium (t −1.3 to −1.5).

**Decision.** No change. The Steward stays flat at weekends: it gives up nothing measurable, and it
keeps out the gap risk that the sample's worst Mondays (5 Aug 2024, 7 Apr 2025) carried. The
Hunter's rules stay as written; his verdict is still due 28 Oct. Test again when another year of
data exists: the scripts and how to run them are in `research/weekend/`.

**Found on the way.** Alpaca's option bars carry Saturday test-session prints (INTC and GM puts at
$9–10 on Saturday 1 Jun 2024): anything that reads bars must keep to trading days. And the replay
of the Steward's own rules on his twelve names earned about nothing over the period (−0.5% of cash
in total across 136 weeks), where the same rules on SPY earned +6.7% — a replay from trade prints,
not his record, read alongside the 26 Sep note on the low-premium universe; not acted on here.

## Re-based 30 Sep 2026 — the Hunter's trial after the 20 Sep fixes

**Why.** The kill switch tripped around 16 Sep, and the Hunter's three fixes (min 3
DTE, hard exit before expiry, breakeven stop — "The Hunter's first fortnight") went
in on 20 Sep. He has not traded since, so the fixes are untested and the switch
now blocks the one question he still has to answer. The desk is paper; the price
of the answer is paper. A plain reset would be moving the goalposts after a loss,
so the reset comes with a budget of its own.

1. **Baseline re-based to $88,983** (equity on 29 Sep 2026, the last session before
   the trial). The account-wide switch stays at 96% of it, **~$85,424**: a hard
   floor for the whole desk still exists. **The drawdown before this date is not
   erased** — from $93,630 (13 Sep) to $88,983 is −5.0%, almost all of it the
   Hunter's, and it stays in the log and the write-up.
2. **The Hunter's trial budget: $2,000.** From **30 Sep 2026** his profit and loss
   is tracked on its own — every Hunter buy logged since then (options and the
   weekend crypto sleeve), priced from the broker's own fills plus the market
   value of anything still open. If it reaches **−$2,000**, the Hunter is locked
   out on his own, even while the account is above its floor. The Steward is
   unaffected.
3. **The verdict comes after 20 Hunter trades or 4 weeks (28 Oct 2026), whichever
   is first.** Net positive or close to flat, inside the budget: the fixes work
   and the budget becomes a permanent Hunter rule. Otherwise the Hunter is retired
   and the desk runs the Steward alone. The verdict is written here, dated.

**Verdict, 24 Oct 2026 — the Hunter stays, and the $2,000 budget is now a permanent
Hunter rule.** The owner's decision, on the bar above as written.

- *When.* The 20th Hunter buy was logged on 14 Oct (ORCL 23 Oct 129 put, 14:07 UTC);
  the 20th to fill, on 15 Oct. The verdict was due at the next status, 16 Oct, and is
  written eight days late, after the 23 Oct status.
- *The figure.* Trial P&L from the broker's fills and marks since 30 Sep: +$4,905 on
  16 Oct at 13:41 UTC (23 buys), +$6,828 at the 16 Oct close (27), and **+$613 at the
  23 Oct close (37 buys logged, 32 of them filled)**. Net positive, $2,613 inside the
  budget; the lockout never fired.
- *What the figure is made of.* About −$672 realised, and +$1,285 unrealised on three
  puts marked at $5,370 (CAT 667.5, GOOGL 325 ×2, META 645, all 30 Oct). If all three
  hit their stops the trial would be about −$2,700 and the lockout would fire on its
  own. That is the budget doing its job, and it is why keeping him is a bounded risk.
- *What this verdict does not claim.* It shows the 20 Sep fixes keep the Hunter's losses
  inside a fixed budget. It does not show that he picks well: the comparison against
  random picks under the same exits, pre-registered on 14 Oct (`docs/HUNTER_NULL_PREREG.md`),
  has not been run, and until it is his record cannot be told apart from luck. A week
  of +$6,828 followed by a week of −$6,215 is reason enough to say so.
- *Flaws inside the record, kept in it.* Three buys in one review on 16 Oct, past the
  two-a-session cap, from a stale checkout (fixed 17 Oct, live 24 Oct). A hard exit
  placed on time on 22 Oct that did not fill, so a TSLA lot was held into expiry day.
  Still open, and the owner's to decide: whether "2 trades per session" means per review
  or per trading day; 20 and 21 Oct each had three buys in the day.
- *What changes.* Nothing in the code: the lockout already counts from 30 Sep with no end
  date, and it keeps counting from 30 Sep, unchanged. A total of −$2,000 since then locks
  the Hunter out on his own; the Steward is unaffected. Any change to his rules from here
  is a pre-registered test, written here first.

Everything else — sleeve caps, drawdown gate, concentration, no naked shorts,
the diary — is unchanged.

## Amended 26 Sep 2026 — the Steward, read against its own contract

A read of the account, the diary and the code on 26 Sep 2026, thirteen days
into the open-ended run. Equity **$89,018**, $867 under the switch and drifting
up ~$50–80 a session; **$80,237 cash and one position: 100 KO shares**. The
risk machinery is doing exactly what this document says. The income engine is
not, and the gap is between these words and the code.

**What the diary showed.** Sell-puts went 8 → 5 → 3 → 2 → 0 a day over 21–25
Sep while take-profits kept firing: the Steward closes winners and finds no
replacements. Its stated reason, eight names in ten, is *"nothing in the delta
band paid the premium floor"* — twelve names chosen for one-contract sizing
are low-IV names, and at 20-delta they do not pay 0.15% a week in this tape.
Meanwhile the Hunter ran a full research pass twice a session and was vetoed
by the switch every time, and the KO 88 put sold on 24 Sep at −0.26 delta,
0.7% below spot, for 0.18% — a trade rule 2 as written excludes — was assigned.

**Fixed in code the same day, because the contract already said so:**

- *Rule 2.* The delta band's near edge was −0.28; "at or nearest below the
  20-delta strike" means at most −0.20. Now (−0.21, −0.12). The KO trade would
  not have been placed.
- *Assigned stock is visible.* Shares carry no option symbol, so one-position-
  per-name and the Steward sleeve could not see the 100 KO shares; a second KO
  put would have cleared concentration by $223. Both now count stock.
- *The Hunter asks the switch before reading the tape.* Same verdict, none of
  the research spend, one honest diary row.
- *The diary keeps the broker's whole refusal.* Fifty-one buying-power skips
  were logged with the message cut before "available:".

**Decided, dated, and still to build:**

- *Rule 1 (IV rank ≥ 40) is not implemented and never was.* The desk keeps no
  IV history, so it cannot be as written. It stays as intent, marked
  unimplemented above; rule 3's floor is the IV screen in practice. Building an
  IV history is a small table and a decision for later, not a silent gap.
- *Defined-risk put spreads are permitted under income-only.* The Steward's
  section has always said "spreads when IV is thin"; the kill-switch clause
  only allowed cash-secured puts. In exactly the current state — thin IV and
  income-only — the two rules together left the Steward no tool. A defined-risk
  spread is income and its loss is capped; the clause now admits it. **The
  spread leg is specified here and not yet built.** The Risk Officer's
  `no-naked-shorts` gate already requires every spread to be defined-risk.
- *The wheel's second half.* "Assigned stock is sold with a covered call the
  next session" has been in the exit rules since August and has no code. The
  KO shares are held, logged as such each session, and no put is sold on top;
  the covered call is the next piece of options code, alongside spreads.

**Not done: re-basing the switch.** The gap is two weeks of ordinary income with
$80k in cash. The warning in `gates.py` stands.

## The Hunter's first fortnight, read honestly (20 Sep 2026)

From the broker's fills, 1–18 Sep: **21 Hunter positions, 4 winners, 17
losers, realised −$11,109** — which is the account's whole drawdown to within
fees (equity −$11,140 from the $100,000 start). The Steward is flat. Three
rule changes follow, each above in the Hunter's section: contracts at least
three days out, the hard exit the spec always promised, and a breakeven stop
on the runner. None widens what the Hunter may do; all narrow where it loses.
What they do not fix is the win rate, which is Claude's tape-reading and is
outside a rule's reach — a 19% hit rate needs the winners to be five times the
losers, and they have been under two. That is the number to watch next.

## Capital plan — $100,000 paper

| Sleeve | Allocation | Instruments |
|---|---|---|
| Steward | $70,000 | Short cash-secured puts; defined-risk put spreads when IV is thin |
| Hunter | $20,000 | Long short-dated calls/puts (weeklies); spot BTC/ETH at weekends |
| Cash buffer | $10,000 | Never deployed; absorbs assignment and marks |

## The Steward — options income

*Stood down from 24 Dec 2026 by the owner's decision ("Judged 23 Dec 2026"): the rules below are
kept as the record of what he ran, and no put is sold under them.*

**Universe (amended 28 Aug, after the first live session):** liquid, boring
large caps priced so ONE contract fits the risk gates — roughly \$80–190/share,
so a cash-secured put obliges \$8–19k against the \$20k-per-name cap. The
original mega-cap list (SPY, QQQ, AAPL…) was 90% untradeable at one-contract
size: the Risk Officer vetoed nine of ten names on sizing, which is the gates
working and the universe wrong. Weekly expiries only.

**Entry rule (deterministic):**
1. Rank universe by 30-day IV rank; take names with IV rank ≥ 40. *(Not
   implemented — see "Amended 26 Sep 2026". The desk keeps no IV history; in
   practice rule 3's premium floor is the IV screen.)*
2. Sell the put at (or nearest below) the 20-delta strike, expiring the **coming
   Friday** (amended 13 Sep 2026; was the fixed contest Friday, 4 Sep) — the
   whole position is a bet that the week ahead is ordinary. *(Code matched to
   this wording on 26 Sep 2026 — the band had reached −0.28; see below.)*
3. Premium collected must be ≥ 0.15% of strike notional or skip (commission-free,
   but a $6 credit is not worth a $20,000 obligation).
4. Max 1 position per underlying — where "position" counts WORKING ORDERS too,
   not just fills. The per-name ceiling is the Risk Officer's 20%-of-account
   concentration cap (~$20k).
5. No put through an earnings report, and no second put on a name stopped out for the
   same expiry (rules 10 and 11, "Amended 12 Nov 2026").

**Exit rules:**
- Take profit at 65% of max premium (buy back).
- Stop: buy back if the option doubles against entry. The mark is checked against the
  share price first (rule 12, "Amended 12 Nov 2026").
- Assignment is acceptable — the strikes are prices we'd own at. Assigned stock
  is sold with a covered call the next session (the wheel's second half; its terms
  are in "Built 10 Oct 2026").
- Everything is flat or defined-risk by each Friday's close — except assigned stock,
  which is held and wheeled until it is called away.

## The Hunter — convexity

**Cadence:** twice per session (post-open, pre-close) Claude reviews, via
Alpaca MCP tools plus a headline feed: unusual movers, fresh catalysts.

**Entry rule:** Claude proposes at most 2 trades per session in this exact,
machine-checkable shape — the Risk Officer rejects anything else:

```
{symbol, direction, thesis (≤280 chars), contract (weekly, 3–10 days out),
 max_premium_usd (≤ $2,000), invalidation (what kills the thesis)}
```

**The contract is the nearest Friday at least three days away (amended 20 Sep
2026; was always the coming Friday).** Monday and Tuesday buy this week's
expiry; Wednesday, Thursday and Friday buy next week's — 7 to 9 days out, still
inside the ten-day cap. The evidence is in the fills, not a preference: of 21
Hunter positions since 1 Sep, the 13 bought inside three days of expiry lost
$7,134 with three winners; a thesis with a stated invalidation needs room to be
right or wrong, and a one-day option has only room to decay. This also ends
Friday-morning entries into that day's expiry, which the three-hour time gate
alone permitted: on 18 Sep two were opened at the bell and one had lost 95% by
mid-afternoon.

**One position per name (added 15 Sep 2026).** The Hunter does not re-enter an
underlying it already carries, and a *working* order claims its name as much as
a fill does — the same rule the Steward has always run. The 90-minute cooldown
guards against a retried cron slot; it reads the diary, and on 14 Sep two
delayed sessions ran back to back before the first had committed its rows, so
the second bought the GS 975 put again. The broker's own book is the truth the
diary is not: a thesis on a name already held or working is a hold, logged.
*(17 Oct 2026, a fix, not a rule change.)* The same race let a third buy into the
16 Oct pre-close review. A GitHub slot delayed almost three hours queued behind the
18:05 ring, and both runs checked out the commit they were triggered on, so the
second's cooldown read a diary without the first's PLTR buy and bought AMD and CVX.
Each run now checks out `main` as it stands when the job starts; the desk's
one-run-at-a-time concurrency group means that always holds the previous run's rows.

**Exit rules (amended 20 Sep 2026):**
- −50% premium stop.
- +100% take-half, once. After it, the remainder's stop rises to **entry**: it
  rides for free, not for nothing. (Was written as "a trailing stop", which the
  code never had and a stateless desk cannot keep — the broker's book carries no
  high-water mark. A breakeven stop is what the words meant and what runs. On
  18 Sep three ORCL calls that had been banked-half at 4.05 rode to 0.14; a
  breakeven stop would have let them go at 1.62.)
- **Hard exit on the session before expiry, at that session's first sweep,
  whatever the P&L.** This line has been in the specification since the
  contest and was never implemented — the divergence this page exists to
  forbid. Without it, Thursday's book rode into Friday's decay: ORCL 4.05 →
  0.14, BA 3.15 → 0.92, roughly $3,180 given back against Thursday's marks.
- Weekend crypto sleeve: spot only, ≤ $5,000 total, 24/7 monitoring via CLI
  cron, ±4% stop/target.

## The Risk Officer — hard gates (not negotiable, not an LLM)

1. **No naked short options.** Every short put fully cash-secured; every spread
   defined-risk; every short call covered by 100 shares held per contract (from
   10 Oct 2026). (Also keeps us within paper option level semantics.)
2. **Sleeve caps are absolute** — an agent at its cap proposes nothing.
3. **Daily drawdown gate:** account down >2.5% on the day → no new risk that day.
   *(24 Oct 2026, a fix, not a rule change.)* Rules 2 and 3 were not enforced as written.
   The broker gives an order's side as `OrderSide.SELL`, which the desk's test for "sell"
   never matched, so a working put was never counted against the Steward's sleeve: on
   20–21 Oct the book reached $73,150 against $70,000. The account read carried no
   previous-close equity, so the daily gate compared equity with itself and could not
   fire. Both now read the broker as it is. A working put counts its strike and a working
   buy the premium it promises, each for the part not yet filled; a working order that
   closes a booked position (a sell against a long, a buy against a short) adds
   nothing. Once the daily gate fires it holds until the next day, as this rule says,
   not only while the fall lasts. The same reading fixes rule 1's count of calls already
   written (a working covered call now covers its shares; a sell closing a booked long call
   does not). `tests/test_gate_inputs.py` builds orders and accounts the way the broker does.
4. **Weekly kill switch (clarified 29 Aug; re-based 13 Sep 2026):** account below
   **96% of the stated baseline** (see "Post-contest operation")
   → the desk goes **income-only**: the Hunter and the weekend crypto sleeve are
   shut for the remainder, while the Steward may keep selling cash-secured puts
   — and, from 26 Sep 2026, **defined-risk put spreads** (see "Amended 26 Sep"),
   and from 10 Oct 2026 **covered calls on shares held** (see "Built 10 Oct 2026")
   — the defined-outcome income that earns the account back. The first
   implementation blocked EVERY opening trade, which contradicted this clause
   and would have frozen the desk entirely on one bad Tuesday; the code now
   matches the words. Existing risk still sweeps normally (closing is always
   allowed) and the drawdown/concentration/sleeve gates still bind the Steward.
5. **Concentration:** ≤ 20% of account notional in any single underlying.
6. **Time gate (re-expressed 13 Sep 2026):** no new positions in the final 3
   hours before the expiry they would trade into. De-risking into cash + marked
   P&L is now a manual session rather than a scheduled final one.

   *The expiry and its close, from the broker's calendar (fixed 14 Nov 2026).* The code took
   every weekly expiry to be the Friday, closing at 20:00 UTC, and this page did not say so.
   From 1 Nov the close is 21:00 UTC, so the gate shut an hour early, at 17:00 UTC rather
   than 18:00. On a half-day, when the market closes at 13:00 New York (Fri 27 Nov 2026), it
   would have stayed open two hours too long. When the Friday is a market holiday (25 Dec
   2026, 1 Jan 2027), the week's contracts expire on the Thursday, and 24 Dec is itself a
   half-day. The Steward would have asked for Friday puts that are never listed, and written
   "no put earns its keep" on every name in the weeks of 21 and 28 Dec, the first his last
   sessions before his review.
   The expiry is now the week's last trading day, and its close that day's close, both read
   from the broker's calendar (`run.weekly_expiry`), as rule 9 reads the broker's clock.
   Wherever this page says "the coming Friday", it means that week's expiry. One part is
   named here and not mended: the Hunter's three-day floor is still counted to the Friday,
   so in a holiday week he could buy a contract with two days to run. A second is not mended
   either: his hard exit "on the session before expiry" is counted as the calendar day before,
   so when the Thursday is a holiday (26 Nov 2026) it fires on the Friday expiry day itself, a
   half-day, not on the Wednesday. He is locked out, and both rules are ones
   `docs/HUNTER_NULL_PREREG.md` imports, so they change only with that test.
7. Every rejection is logged: what was proposed, which gate, in plain English.
8. **No order outlives its session (added 1 Sep).** A working order still open
   from a previous day was priced off a session that no longer exists; a stale
   limit only fills when the market has moved against it. The first sweep of
   each day cancels overnight orders and lets the next session re-price from a
   live chain. (Observed 31 Aug: a late-delivered steward run placed five puts
   at 20:00 UTC — the closing bell — which queued overnight at Monday's mids.)
9. **No opening order without a live session to fill in (added 29 Sep 2026).**
   An opening order — a Steward put or a Hunter entry — is placed only while the
   broker's own market clock says the market is open **and at least 60 minutes
   remain before the close**. Otherwise the round places nothing and logs why.
   Closing orders are never blocked. The clock is the broker's, not a table of
   UTC times, so daylight saving (the close moves to 21:00 UTC on 1 Nov) and
   market holidays are handled by the same rule. *Why:* rule 8 cleans up a stale
   order the morning after; it never stopped one being placed. On Mon 28 Sep
   GitHub delivered all five morning Steward slots about six hours late, the
   first at 20:13 UTC — after the close — and four puts were offered on a shut
   market at its last mids. One filled the next morning at a price nobody chose;
   three sat until the sweep cancelled them. The same thing happened on 31 Aug.
   A late slot should cost a retry, not a placement.

   *The log, amended the same day:* the Steward's entry row said "Sold the XOM
   put" at the moment of *placing* a day limit. A placement is an offer; only a
   fill is a sale. The row now says "Offered to sell … — counts once it fills".

## The decision log

Append-only JSONL + rendered markdown. One row per decision or veto:
timestamp, agent, action (or "no action"), instrument, size, price context,
and a plain-English `because`. This is the artefact the one-page write-up and
the judging video are built from.

**A failed read is a row too (added 2 Oct 2026).** If the Hunter cannot read the tape —
the model call fails, the API refuses (an empty credit balance did, 30 Sep–1 Oct: every
in-session Hunter run crashed and wrote nothing, so the diary read as if he had quietly
held) — the session writes `hunter / error` with the reason in plain words and places
nothing. A silent crash is the one thing the diary must never be.

## Known constraints (checked 26 Aug 2026)

- Alpaca options = US equities/ETFs only; **no crypto options** — crypto is
  spot, hence the Hunter's weekend sleeve is spot BTC/ETH.
- Paper accounts have options enabled by default; stop orders are single-leg
  only, so spread exits use limit orders managed by the desk itself.
- *(Historical, contest only)* the account had to be brand-new at exactly
  $100,000, and the account ID shipped with the submission for judges to read
  the blotter directly. The desk still trades that same paper account.

---

## Review goals (set 16 Oct 2026) — when each team is judged, on what, and what follows

The owner's instruction: a goal in time or in trades for every team, then keep watching and
improve under the house rules. "Improve" here means a pre-registered test and an amendment
written into this file first; never a rule changed mid-record because a week went badly.
Every Friday after the close a `status` slot per team prints equity, positions and the move
on the team's baseline and writes one diary row, so the record is in `logs/` and not only in
a job log. The Wheelhouse's status also prints the Hunter's trial P&L from the broker.

| Team | Judged when | On what (all from the diary and the broker, nothing by hand) | Bar | What follows |
|---|---|---|---|---|
| **The Hunter** (Wheelhouse) | 20 trades or 28 Oct 2026, whichever first — **judged 24 Oct 2026: kept, the budget permanent** (verdict under "Re-based 30 Sep 2026") | trial P&L (`hunter_trial_pnl`): fills + marks since 30 Sep | net positive or near flat, inside the $2,000 budget | keep, with the budget as a permanent rule; else retired and the Steward runs alone (the rule above, unchanged) |
| **The Steward** (Wheelhouse) | 60 trading sessions from 30 Sep 2026 (about 24 Dec) — **judged 23 Dec 2026: the bar missed on all three lines; the strike test found nothing to mend; stood down from 24 Dec 2026** (judgement under "Judged 23 Dec 2026") | premium kept net of stops and assignments; equity against the $88,983 baseline; stops and assignments counted | equity above baseline after costs; no kill-switch trip; stops under a third of puts sold | continue; otherwise the strike and premium-floor rules go to a pre-registered test (not changed by hand) — **the test written and adopted 14 Nov 2026** (`docs/STEWARD_STRIKE_PREREG.md`), to be run on or after his 60th session, 23 Dec |
| **The Harbour** (collar) | the first reset, the 31 Dec 2026 expiry: one full cycle | the quarter's return against 100 SPY held bare and against SPY's total return; the cushion that was actually used | the structure did what it says: upside kept to the cap, the first 5% of any fall taken, the next 15% cushioned; cost of the collar within $0.50 a share a quarter | a second quarter; no change inside a cycle is ever made (the rule) |
| **The Tollgate** (condor) | nine condors closed or 22 Jan 2027 (three monthly cycles: 20 Nov, 18 Dec, 15 Jan), whichever first | credit kept per condor; wins and losses counted; the largest loss against the fixed worst case; the vol gate's stand-downs | net credit positive after losses; no loss past its stated worst case; the 5%-of-account limit never breached | continue; otherwise the delta or the exit rules go to a pre-registered test on the index's own history |

Read honestly: three months is enough to catch a broken rule, not to prove an edge (eureka
docs/37 makes the same point: a five-point edge needs years). These dates decide whether a
team *keeps running*, not whether it is good.

# Teams 2 and 3 (specified 2 Oct 2026 — research in `docs/TEAMS.md`)

Everything above this line is Team 1, the Wheelhouse. The two teams below are separate
desks: **each trades its own paper account, keeps its own diary, and answers to its own
gates.** Nothing they do touches the Wheelhouse's account or record.

## How teams are kept apart

1. **One account per team, checked before every session.** A team's session reads the
   account number from the broker and refuses to run unless it is the account written here.
   A missing or wrong key therefore stops the session; it can never trade another team's
   account.

   | Team | Paper account | Baseline |
   |---|---|---|
   | Wheelhouse | PA3G3BG7TIBD | $88,983 (re-based 30 Sep 2026) |
   | The Harbour (`collar`) | PA3SKVNYTFJK | $100,000 (untouched at assignment) |
   | The Tollgate (`condor`) | PA3G4NEQHCUC | $99,789 (cash at assignment, 5 Oct 2026) |

   The Tollgate's account was Alfred's SnapTrade paper account until 5 Oct 2026. Alfred's
   managers were sold out, the remainders closed, the connection archived on Alfred's side
   and the key pair regenerated, so nothing but this team can reach it.
2. **Keys** live in GitHub secrets, one pair per team, named for the team:
   `ALPACA_API_KEY_ID_WHEELHOUSE` / `ALPACA_API_SECRET_KEY_WHEELHOUSE`, and the same with
   `_HARBOUR` and `_TOLLGATE` (renamed 5 Oct 2026; the earlier unsuffixed, `_COLLAR` and
   `_CONDOR` names are still read until they are deleted). Paper keys only — the
   broker client is pinned to the paper host.
3. **Diaries:** `logs/collar/decisions.jsonl`, `logs/condor/decisions.jsonl`. Same rule as
   the Wheelhouse: one row per decision, refusal or failure, in plain English.
4. **Shared rules that bind every team:** rule 8 (no order outlives its session) and rule 9
   (no opening order without a live session — market open, at least 60 minutes to the
   close). Neither team uses a language model.

## Team 2 — The Harbour (hedged equity; code name `collar`)

**What it is.** The JPMorgan Hedged Equity structure, on SPY: own the index, buy a put a
little below the market, pay for it by selling a deeper put and a call above. Reset every
quarter; never adjusted in between.

**Holdings.** As many 100-share lots of **SPY** as 95% of account equity buys (one lot at
$100,000 with SPY near $770). The rest stays in cash. Lots are bought once, at inception,
and re-bought only if they were called away or put at an expiry.

**The collar, per lot, opened as one three-leg order:**
1. **Buy** the put at the listed strike nearest **5% below** spot.
2. **Sell** the put at the listed strike nearest **20% below** spot.
3. **Sell** the call, at a strike **above spot**, whose mid price is nearest the cost of
   legs 1 and 2 together — so the three legs cost roughly nothing. A tie goes to the higher
   strike.

All three expire on **the last trading day of the calendar quarter**. At inception the
collar is opened for whatever remains of the current quarter.

**Reset.** On the expiry day, in a live session: close the three expiring legs in one order
and open the next quarter's collar from that day's prices. If the close does not fill and a
leg is exercised or assigned over the weekend, the next session re-buys any missing shares
and opens the new collar — the diary says which happened.

**Never.** No adjustment, no early close, no rolling a leg because the market moved. The
structure is the discipline; a manager who "defends" a collar is running a different fund.

**Gates (the Harbour's own Risk Officer):** the call count never exceeds the share lots held
(covered); the short put is always paired with the long put above it, same expiry
(defined-risk); rule 9. **There is no equity kill switch**, deliberately: a hedged-equity
fund is expected to fall with the market for the first 5% and the collar *is* the risk
control. Stopping it at −4% would switch it off exactly when it starts working.

**What could go wrong:** it gives up everything above the call strike in a strong quarter;
it protects nothing in the first 5% of a fall and nothing beyond 20%; a slow grind that
resets the collar lower each quarter protects little.

## Team 3 — The Tollgate (range income, defined risk; code name `condor`)

**Universe.** SPY, QQQ, IWM. One condor per underlying at a time.

**Entry.** In any live session where an underlying has no open condor and no working
order: take the **standard monthly expiry (third Friday) that is 25–45 days away**, and sell
an iron condor as one four-leg order:
1. **Sell** the put nearest **20 delta**; **buy** the put at the listed strike nearest
   **4% of spot below it**.
2. **Sell** the call nearest **20 delta**; **buy** the call at the listed strike nearest
   **4% of spot above it**.

*Why 4% wings and not the index's 5-delta wings (amended before the first trade, 2 Oct
2026):* priced on the live 20 Nov chain, 5-delta wings were 70 points wide on SPY and 77 on
QQQ — a worst case near $7,000 a condor, past this team's 5% limit on a $100,000 account, so
only IWM would ever have traded. The gates were right and the structure was wrong for the
account's size — the same lesson as the Wheelhouse's first session. A 4% wing caps one
condor's worst case at about 4% of the ETF's price per share, which all three fit.

One contract per leg. Skip — and say why — if any leg has no quote or delta, if the net
credit at the mids is under **10% of the wider wing**, or if a gate refuses.

**Volatility gate (added 9 Oct 2026, before any condor reached it).** A new condor opens only
when the options are pricing more movement than the fund has actually shown: the
**at-the-money implied volatility** of that expiry (the mean of the put and the call struck
nearest spot, from the broker's snapshot) must be **above the fund's realised volatility over
its last 20 daily closes** (annualised). Otherwise the session holds and says both numbers.
Selling a condor is selling insurance on calm; when recent moves are already as large as the
price of that insurance, the premium does not pay for the risk. A missing quote is a skip,
never a pass. Exits are never gated.

*Evidence (eureka docs/34 and `docs/research/tollgate_vol_gates.py` there).* No free option
history exists before 2024, so 2008–2026 was replayed with modelled prices, checked first
against two real CBOE indices built from real S&P 500 options (put-write: 6.9% a year
modelled vs 7.6% real; iron condor: 1.5% vs 1.2%). On that replay these rules as written
lost about $1,550 a year per $7,500 at risk, with a worst run of −$43,600. With this gate:
+$890 a year, worst −$17,700, keeping 81% of the trades. It was the only one of four
pre-set gates to pass in every window (whole period, both halves) and at every skew tried. A
VIX-term-structure gate, an IV-rank gate, and a machine-learned trade filter all failed.

**Yardstick and checkpoint (9 Oct 2026).** CBOE's own iron-condor index (CNDR: 20-delta
shorts, 5-delta wings, monthly) earned **0.8% a year from 2008 to 2026, below Treasury bills
(1.3%)**; put-writing earned 7.2% and collars 6.9–7.5%. This family has the weakest real
record of the desk's three. **On 31 March 2027** — about five monthly cycles — the Tollgate's
return on the capital its condors put at risk is compared with CNDR over the same months and
with T-bills. Trailing both: retire it, or rebuild it in a shape the indices reward
(put-spread or put-write). Ahead of both: it stays. The verdict is written here, dated.

**Exits, checked every session, each as one four-leg closing order:**
- **Take profit** when the condor can be bought back for half the credit or less.
- **Stop** when buying it back costs twice the credit or more.
- **Time:** close at **7 days to expiry**, whatever the price — the last week is where a
  condor's risk concentrates.

Holding is a decision too (8 Oct 2026): a live session that leaves its open condors alone
writes one hold row naming each, how much of its credit is banked and the days left. Until
then a quiet session wrote nothing, and the diary looked as if the team had stopped.

**Gates (the Tollgate's own Risk Officer):** every short leg has its long wing further out,
same expiry (defined-risk); one condor's worst case (wider wing × 100 − credit) is at most
**5% of equity**; all open condors' worst cases together at most **15%**; below **92% of the
baseline** no new condor opens (closing is always allowed); rule 9.

**What could go wrong:** a strong trend either way runs through a short strike; three index
condors are one bet on calm, not three; wins are small and a full-width loss erases several
of them.

