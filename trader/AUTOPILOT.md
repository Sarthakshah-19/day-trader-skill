# Autopilot: one paper-trading week

The owner asked for this week to run on its own, on the Alpaca **paper**
account only, so they can compare results afterwards. A scheduled task starts a
fresh session for each run and points it at this file. The owner authorized
these unattended paper orders, so this file replaces trader-broker's rule that a
person must type yes for each order. Every other rule in the skills still holds.

- **Week:** Monday 2026-11-30 to Friday 2026-12-04. On any later date, do not
  trade. Disable this run's own scheduled task with `update_trigger`
  (`enabled: false`) and stop.
- **Paper only.** Use only the `Alpaca-Paper-Trading` tools (`mcp__Alpaca-Paper-Trading__*`). Before any order,
  call `get_account_info`. If the account is not ACTIVE, or anything suggests a
  live account, place nothing and write that down in the journal.
- **Limits** come from `trader/config.json`, checked by `trader-risk/check.py`:
  10 trades a day (15 on Friday 2026-12-04), no max loss per trade (from Tuesday 2026-12-01 10:21), $5,000 max loss per day, entries
  09:45 to 15:30 New York time, flat by 15:55. Never edit the config or the
  limits during a run.
- **Never** use option, crypto, close-all or cancel-all tools. No shorts, no
  margin.

## Every run

1. Work in this repository on `main`: `git pull`. Run all commands from the
   repository root.
2. Call `get_clock`. If the market is closed (holiday, weekend), add one line to
   today's journal, commit, push and stop.
3. Today's entries so far = buy orders filed today (`get_orders`, status all,
   after today's 00:00 New York time) that are not canceled or rejected. That is
   the true count, even if `trader/state/` disagrees.
4. Rewrite `trader/portfolio.json` from Alpaca, so sizing and the risk check
   see the real account: `{"cash": <get_account_info cash>, "positions":
   [{"ticker": SYM, "shares": qty, "lots": [{"id": "SYM-1", "date": today,
   "shares": qty, "cost": cost_basis}]}, ...]}`, using `get_all_positions`.

## Run: entries (about 9:51, 10:21 and 12:43 New York time)

Slots for this run = 10 minus today's entries, and at most: 6 trades for the
day after the 9:51 run, 8 after the 10:21 run, 10 after the 12:43 run. That
keeps some slots for breakouts that trigger later. With no slots left, skip to
"Save".

**Friday 2026-12-04 (the owner's rules for the last day):** entry runs come
through the day instead of at three fixed times (about 9:50, 10:20, 10:50,
11:50, 12:20, 12:50, 13:50, 14:20 and 14:50). The owner asked to trade the
first 15 breakouts: slots for each run = 15 minus today's entries, with no
per-run cap. Size with `python3 trader/odds_size.py --split N`, where N = the
smaller of the slots still open and the picks still left to try in this
run (this trade included), so the cash is shared
and the last entries of a busy run are not squeezed to a few shares.
The first run starts as the first 5-minute bar after the opening range
closes (9:50), the earliest a breakout can be confirmed. After-earnings
movers are allowed: `news_gate.py` no longer skips a report that is already
out, only one still to come during today's session.

1. `python3 trader-scanner/scan.py orb --quiet` writes `trader/watchlist.json`.
2. `python3 trader/pick.py --exclude SYM1,SYM2,...` with every symbol already
   traded today. It fetches a live price for each breakout and keeps only the
   ones from 0.5R under to 0.15R over their breakout price. Further above, the move has
   already happened. Further below, the stop is right under the price. It ranks
   them closest to the entry first and writes `trader/picks.json`. Journal how
   many were kept and dropped.
3. Go down `trader/picks.json` in its order. For each one, until the slots are
   used up, the cash runs out, or 20 symbols are tried:
   1. `python3 trader-entry/entry.py check SYMBOL --setup orb --write`. Go on
      only if it says triggered.
   2. `python3 trader-exit/exit.py plan --target 1R --write` (stop at the
      opening-range midpoint, the default; target 1R, from Tuesday 2026-12-01).
      Monday's trades used 2R.
   3. **News check** (from Wednesday 2026-12-02): `python3 trader/news_gate.py SYMBOL`.
      Exit 0 means clear, exit 1 means skip. It skips only for a real event
      at THIS company in the last 24 hours: an earnings report still to come
      during today's session (from Friday 2026-12-04; before that, any
      report, results, guidance or earnings date); a trading halt; an FDA decision or trial
      readout; a share offering; an SEC/DOJ probe or charges; or the company
      agreeing to be acquired. Opinion pieces, analyst notes, sector articles
      and other companies' news never cause a skip. Journal the line it prints.
   4. **Time Machine check** (from the 12:43 run on Monday 2026-11-30 onward):
      `python3 trader-timemachine/timemachine.py run --until 15:55 --write`.
      Skip the symbol if the verdict line starts with "Leans toward the stop"
      or "Strongly toward the stop". Also skip it if the tool refuses, for
      example with fewer than 20 full sessions of history. Journal the four
      odds, the verdict and the seed (19) for every symbol checked, whether it
      was taken or skipped.
   5. `python3 trader-alerts/alerts.py quote SYMBOL --write` refreshes
      `trader/prices.json`, so sizing and the risk check measure the risk from
      the live price when it is higher than the plan's entry, and reward:risk
      falls when the price has run. Then size by the Time Machine's odds
      (from Tuesday 2026-12-01 12:43): `python3 trader/odds_size.py` picks
      this trade's dollar size from the verdict (strongly toward the target
      $30,000, leans toward the target $20,000, coin flip or break-even
      $10,000) and writes `trader/config.trade.json`. Then
      `python3 trader-budget/size.py --config trader/config.trade.json --write`.
      The $30,000 is a ceiling: cash or the position cap can make it smaller.
      If either step refuses, note why and move on. Journal the size tier.
   6. `python3 trader-risk/check.py`. Only a PASS goes on.
   7. `python3 trader-broker/ticket.py show`, then
      `python3 trader-broker/ticket.py approve --index 1 --reply "yes"`. This
      records the standing paper authorization for this one order.
   8. Call `place_stock_order` with exactly the JSON the ticket printed. Leave
      out `why` and `plan`, which never go to Alpaca.
   9. Record the result with `python3 trader-broker/ticket.py result --index 1
      --status placed --broker-id ID` (add `--filled-qty` and `--filled-price`
      once filled), or `--status failed --note "..."`. Never retry a failed
      order in the same run.
4. Journal each order placed and each candidate skipped, with the reason.

## Run: flatten and score (about 15:45 New York time)

1. `get_all_positions`. For each position: in `get_orders` (status open, nested
   true), cancel that symbol's open bracket legs with `cancel_order_by_id`, then
   `close_position`. Record the sell with `ticket.py fill`.
2. Call `get_orders` again. Nothing may be left open. Journal anything that is.
3. Score the day from Alpaca. Use `get_account_info` (equity) and today's
   `FILL` activities. For each trade, log symbol, shares, entry, exit, how it
   ended (target, stop or flattened) and P&L in dollars. Then log the day's
   total P&L, the number of trades, and equity at the close.

## Run: weekly report (Friday after the close)

Write `trader/journal/week-2026-11-30.md`. Include starting equity ($100,000),
ending equity, total P&L in dollars and percent, and the number of trades. Add
the win rate, average win, average loss and best and worst trade, plus one
table per day. Compare against SPY: buy and hold from the Monday open to the
Friday close (`get_stock_bars`, daily), on the same $100,000. Also split the
results: Monday's 10:17 run used the plain rule, and every run from Monday
12:43 onward added the news and Time Machine checks. Show trades, win rate and
P&L for each group, and count how many candidates each check skipped. Say plainly
whether the week beat holding SPY. Do not dress up a loss.

## Save (end of every run)

Write plain hyphens, never em dashes: the repository's tests reject them.

The journal is `trader/journal/YYYY-MM-DD.md`, one per day, appended run by run
with the New York time. Commit `trader/journal/`, `trader/state/`,
`trader/portfolio.json` and the run's `trader/*.json` outputs to `main` and push.
Then end the session.
