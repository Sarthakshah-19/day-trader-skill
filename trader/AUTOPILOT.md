# Autopilot: paper-trading week 2

The owner asked for this week to run on its own, on the Alpaca **paper**
account only, with new rules built from the lessons of week 1 (see
`trader/journal/lessons-2026-11-30.md`; week 1's runbook is in git history).
A scheduled task starts a fresh session for each run and points it at this
file. The owner authorized these unattended paper orders, so this file
replaces trader-broker's rule that a person must type yes for each order.
Every other rule in the skills still holds.

- **Week:** Monday 2026-12-07 to Friday 2026-12-11. On any later date, do not
  trade. Disable this run's own scheduled task with `update_trigger`
  (`enabled: false`) and stop.
- **Paper only.** Use the `Alpaca-Paper-Trading` tools (`mcp__Alpaca-Paper-Trading__*`).
  If they are not available (the connector sign-in can lapse), use Alpaca's
  paper REST API at `https://paper-api.alpaca.markets` for the same calls: the
  network proxy injects the credentials, so send dummy `APCA-API-KEY-ID` and
  `APCA-API-SECRET-KEY` headers. Never any other Alpaca host. Before any order,
  read the account (`get_account_info` or `GET /v2/account`). If it is not
  ACTIVE, or anything suggests a live account, place nothing and write that
  down in the journal.
- **Limits** come from `trader/config.json`, checked by `trader-risk/check.py`:
  **$250 max loss per trade** (shares = $250 / risk per share), $20,000 max
  per order, reward:risk at least 1.5, $5,000 max loss per day, at most 8
  buys a day (6 day trades + 2 swing entries), entries 09:45 to 15:30 New York
  time. Never edit the config or the limits during a run.
- **Daily stop (this runbook's own rule):** if account equity is **$750 or
  more under `last_equity`** (Alpaca's previous close), make no new entries for
  the rest of the day, day trades or swings. Journal it.
- **Never** use option, crypto, close-all or cancel-all tools. No shorts, no
  margin.

## What changed from week 1, and why

| rule | week 1 | week 2 | lesson |
|---|---|---|---|
| Market filter | none | long breakouts only when SPY is above its open (`market_gate.py`; the opening-range midpoint was dropped Tuesday 2026-12-08 at the owner's request) | Friday: 15 breakouts bought into a falling market, 10 stopped out |
| Target | 1R (2R Monday) | **2R** | at 1R a 34% win rate loses; at 2R it breaks even near 33% |
| Size | $10k-$30k by Time Machine verdict | **$250 at risk per trade** | big "leans toward the target" trades lost $444 while coin flips made $318; wide stops (TEVA, LEGN) gave the biggest losses |
| Trades | 10 a day (15 Friday) | **6 day trades** + up to 2 swing entries | more trades only added more losers |
| Run times | through the afternoon | **9:50, 10:20, 10:50 only** | afternoon breakouts did worse than morning ones |
| Daily stop | $5,000 | $5,000 limit plus **no new entries after -$750** | stop digging on a bad day |
| Overnight | never | **oversold-bounce swing**, held up to 2 nights | the owner's test for week 2 |

## Every run

1. Work in this repository on `main`: `git pull`. Run all commands from the
   repository root.
2. Read the clock (`get_clock` or `GET /v2/clock`). If the market is closed
   (holiday, weekend), add one line to today's journal, commit, push and stop.
3. Today's entries so far = buy orders filed today (`get_orders` or
   `GET /v2/orders?status=all&after=<today 00:00 New York>`) that are not
   canceled or rejected. That is the true count, even if `trader/state/`
   disagrees.
4. Rewrite `trader/portfolio.json` from Alpaca, so sizing and the risk check
   see the real account: `{"cash": <account cash>, "positions":
   [{"ticker": SYM, "shares": qty, "lots": [{"id": "SYM-1", "date": entry date,
   "shares": qty, "cost": cost_basis}]}, ...]}`, from the open positions.
5. Daily stop: if equity <= last_equity - 750, journal "daily stop hit" and
   skip to "Save" on any entries or swing run.

## Placing an order (used by both entry runs)

1. `python3 trader-risk/check.py`. Only a PASS goes on.
2. `python3 trader-broker/ticket.py show`, then
   `python3 trader-broker/ticket.py approve --index 1 --reply "yes"`. This
   records the standing paper authorization for this one order.
3. Call `place_stock_order` with exactly the JSON the ticket printed. Leave out
   `why` and `plan`, which never go to Alpaca. Over REST instead,
   `POST /v2/orders` with the same fields, except the bracket legs are nested:
   `"take_profit": {"limit_price": <take_profit_limit_price>}` and
   `"stop_loss": {"stop_price": <stop_loss_stop_price>}`.
4. Record the result with `python3 trader-broker/ticket.py result --index 1
   --status placed --broker-id ID` (add `--filled-qty` and `--filled-price`
   once filled), or `--status failed --note "..."`. Never retry a failed order
   in the same run.

## Run: day-trade entries (about 9:50, 10:20 and 10:50 New York time)

Slots = 6 minus today's entries, and at most 3 entries for the day after the
9:50 run, 5 after the 10:20 run, 6 after the 10:50 run. With no slots left,
skip to "Save".

1. **Market gate:** `python3 trader/market_gate.py`. Exit 0 = PASS. Anything
   else: journal the line it printed, place nothing this run, skip to "Save".
2. `python3 trader-scanner/scan.py orb --quiet` writes `trader/watchlist.json`.
3. `python3 trader/pick.py --exclude SYM1,SYM2,...` with every
   symbol already traded today and every symbol held as a swing
   (`trader/state/swing.json`). Journal how many were kept and dropped.
4. Go down `trader/picks.json` in its order. For each one, until the slots are
   used up, the cash runs out, or 20 symbols are tried:
   1. `python3 trader-entry/entry.py check SYMBOL --setup orb --write`. Go on
      only if it says triggered.
   2. `python3 trader-exit/exit.py plan --target 2R --write` (stop at the
      opening-range midpoint, the default).
   3. **News check:** `python3 trader/news_gate.py SYMBOL`. Exit 0 = clear,
      exit 1 = skip. Journal the line it prints.
   4. **Time Machine:** `python3 trader-timemachine/timemachine.py run --until
      15:55 --write`. From Tuesday 2026-12-08 14:35: skip the symbol only if its
      **average R** (`mc.avg_R` in `trader/timemachine.json`, printed as "average
      R") is **0 or below**, or if the tool refuses. The verdict line is no longer
      a skip reason: it compares target-first with stop-first odds, and at a 2R
      target with most replays ending "neither" it reads "toward the stop" for
      almost every trade (Tuesday 09:50: all 20 breakouts skipped, CRWD among
      them with average R +0.10). Journal the four odds, the average R, the
      verdict and the seed (19). The Time Machine does not set the size.
   5. `python3 trader-alerts/alerts.py quote SYMBOL --write`, then
      `python3 trader-budget/size.py --write` (sizes to the $250 max loss with
      the live price). If it refuses, note why and move on.
   6. "Placing an order" above.
5. Journal each order placed and each candidate skipped, with the reason.

## Run: swing entries (about 15:20 New York time, Monday to Thursday)

The overnight test: buy stocks that are oversold and turning up late in the
day, hold up to two nights with a good-until-canceled bracket. Not on Friday
(no weekend holds). At most 2 swing entries a day and **at most 3 swing
positions open at once**.

1. Open swing slots = min(2, 3 - swing positions still held per
   `trader/state/swing.json` and Alpaca). None: skip to "Save".
2. **Market gate:** `python3 trader/market_gate.py --swing` (SPY not down more
   than 1% today). Anything but exit 0: journal it, skip to "Save".
3. `python3 trader/swing_pick.py --exclude SYM1,...` with every symbol held or
   traded today. It writes `trader/swing_picks.json`: oversold yesterday (RSI
   under 35), above yesterday's close and today's open now, stop under the
   lower of today's and yesterday's lows.
4. For each pick in order, until the swing slots are used:
   1. `python3 trader/news_gate.py SYMBOL`. Exit 1 = skip. Also skip when any
      headline in its output says the company reports earnings in the next 3
      days: a stop does not protect against an earnings gap.
   2. `python3 trader-alerts/alerts.py quote SYMBOL --write`. Use that price as
      the entry.
   3. `python3 trader-exit/exit.py plan --symbol SYMBOL --entry PRICE --stop
      price:STOP --target 2R --write` with the pick's stop.
   4. `python3 trader-budget/size.py --tif gtc --write` (the $250 max loss sets
      the shares; gtc keeps the stop and target working overnight). Check that
      `trader/orders.json` says `"time_in_force": "gtc"`.
   5. "Placing an order" above.
   6. Add it to `trader/state/swing.json` (create it as `{"positions": []}` if
      missing): `{"symbol", "entry_date", "shares", "entry", "stop", "target",
      "exit_by"}`, where exit_by = the second trading day after the entry
      (Monday entry: Wednesday; Tuesday: Thursday; Wednesday and Thursday:
      Friday).

## Run: flatten and score (about 15:43 New York time)

1. Read open positions. For each position:
   - If it is in `trader/state/swing.json`, today is before its `exit_by`, and
     today is not Friday: **keep it**. Check its stop and target legs are
     still open (`get_orders` status open, nested true). If either is
     missing, journal it and close the position.
   - Otherwise cancel that symbol's open bracket legs with
     `cancel_order_by_id` (`DELETE /v2/orders/{id}`), then `close_position`
     (`DELETE /v2/positions/{symbol}`). Record the sell with `ticket.py fill`.
     Remove a closed swing from `swing.json`, noting why (time exit or
     Friday).
2. A swing in `swing.json` with no position left hit its stop or target:
   journal which, from today's fills, and remove it.
3. Read the open orders again. Only the legs of kept swings may be left.
   Journal anything else, and cancel it.
4. Score the day from Alpaca: equity and today's `FILL` activities. For each
   trade, log symbol, shares, entry, exit, how it ended (target, stop,
   flattened, time exit, held overnight) and P&L in dollars. Then log the
   day's total P&L (realized and the open swings' unrealized, separately), the
   number of trades, and equity at the close.

## Run: weekly report (Friday after the close)

Write `trader/journal/week-2026-12-07.md`, in the same shape as
`week-2026-11-30.md`: starting equity (Monday's opening equity), ending
equity, P&L in dollars and percent, trades, win rate, average win and loss,
best and worst, one table per day, and SPY buy and hold over the same week on
the same starting equity. Split day trades from swing trades (count, win
rate, P&L, average R). Count how many runs the market gate blocked and
whether the daily stop fired. Compare with week 1: did the new rules help?
Say plainly whether the week beat holding SPY. Do not dress up a loss.

## Save (end of every run)

Write plain hyphens, never em dashes: the repository's tests reject them.

The journal is `trader/journal/YYYY-MM-DD.md`, one per day, appended run by run
with the New York time. Commit `trader/journal/`, `trader/state/`,
`trader/portfolio.json` and the run's `trader/*.json` outputs to `main` and push.
Then end the session.
