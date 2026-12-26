# Autopilot: paper-trading week 5

The owner asked for this week to run on its own, on the Alpaca **paper**
account only, with rules built from the lessons of weeks 1 to 4 (see
`trader/journal/lessons-2026-11-30.md`, `lessons-2026-12-07.md`,
`lessons-2026-12-14.md` and `lessons-2026-12-21.md`; earlier
runbooks are in git history).
A scheduled task starts a fresh session for each run and points it at this
file. The owner authorized these unattended paper orders, so this file
replaces trader-broker's rule that a person must type yes for each order.
Every other rule in the skills still holds.

- **Week:** Monday 2026-12-28 to Thursday 2026-12-31, full trading days
  (Thursday 2026-12-31 closes at the normal 16:00). Friday 2027-01-01 is a
  holiday. On any later date, do not trade. Disable this run's own scheduled task with `update_trigger`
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
  **$250 max loss per trade** (shares = $250 / risk per share), **$20,000 max
  per order**, 5% of the budget kept in cash, **reward:risk at least 1.25**,
  $5,000 max loss per day, **at most 5 buys a day**, entries 09:45 to 15:30
  New York time. Never edit the config or the limits during a run.
- **No overnight positions.** Day trades only. Every stock position is closed
  by the 15:43 run, every day.
- **The owner's own option trades are not the autopilot's.** From 2026-12-17
  the owner may buy and sell options by hand on this paper account. Never
  close, cancel, size against or count any position or order whose
  `asset_class` is `us_option` (or whose symbol is an option contract like
  `NVDA261218C00125000`). Leave them exactly as they are and list them in the
  journal as "owner's option positions, not touched".
- **Daily stop (this runbook's own rule):** if the **autopilot's own stock
  P&L today** is **-$750 or worse**, make no new entries for the rest of the
  day. Journal it. The owner's option trades never count toward it (owner's
  instruction, 2026-12-16): do not use equity minus `last_equity`, which
  includes them. Stock P&L today = sum of today's stock sell fills (qty x
  price) - sum of today's stock buy fills + current `market_value` of open
  stock positions (`asset_class` `us_equity`; every stock position is opened
  the same day). Option fills have symbols like `NVDA261230C00130000`
  (ticker, 6-digit date, C or P, 8-digit strike): leave them out.
- **Never** use option, crypto, close-all or cancel-all tools. No shorts, no
  margin.

## What changed, and why

Week 4 made +$1,057.81 on 11 trades, the first winning week, so week 5
keeps its rules and changes **one** thing, so the result can be read.

| rule | week 3 | week 4 | week 5 | lesson (see `lessons-2026-12-21.md`) |
|---|---|---|---|---|
| Market filter | SPY above its open | same | same | blocked days were flat: no evidence either way |
| Target | 2R | 1.5R (min reward:risk 1.25) | same | 1 of 11 reached it; keep one more week and measure the best R each trade reached |
| Time Machine | skip if average R <= 0 | journal only | same | the 6 trades it would have skipped made +$384.29 |
| Size | $250 at risk, $15,000 max order | $250 at risk, $20,000 max order | same | average risk $168, average win +$185 |
| Trades | 6 | 5 | same | all 5 slots fit the cash on both full days |
| **Minimum stop distance** | none | none | **stop at least 0.3% of the entry under it, else skip** (`trader/stop_gate.py`) | UL (0.17%) and JNJ (0.27%) were stopped by noise: -$85.60, the two worst R of the week; it would have skipped no other week-4 trade |
| Run times | 9:50 to 11:50 | same | same | |
| Overnight | none | none | none | |
| Daily stop | -$750, stock P&L only | same | same | |

New measurement, no rule change: the flatten run journals each trade's
**best R reached** (see "flatten and score"), so week 6 can decide on the
target with evidence.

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
   "shares": qty, "cost": cost_basis}]}, ...]}`, from the open stock positions
   (`asset_class` `us_equity` only; leave option positions out).
5. Daily stop: work out the stock P&L today as in the rule above. If it is
   -750 or worse, journal "daily stop hit" and skip to "Save" on an entries
   run. Journal the number either way.

## Placing an order

1. `python3 trader-risk/check.py`. Only a PASS goes on.
2. `python3 trader-broker/ticket.py show`, then
   `python3 trader-broker/ticket.py approve --index 1 --reply "yes"`. This
   records the standing paper authorization for this one order. Run it on its
   own and read its result: place the order only if the approval was
   recorded. Never chain the order call after it in one command.
3. Call `place_stock_order` with exactly the JSON the ticket printed. Leave out
   `why` and `plan`, which never go to Alpaca. Over REST instead,
   `POST /v2/orders` with the same fields, except the bracket legs are nested:
   `"take_profit": {"limit_price": <take_profit_limit_price>}` and
   `"stop_loss": {"stop_price": <stop_loss_stop_price>}`.
4. Record the result with `python3 trader-broker/ticket.py result --index 1
   --status placed --broker-id ID` (add `--filled-qty` and `--filled-price`
   once filled), or `--status failed --note "..."`. Never retry a failed order
   in the same run.

## Run: day-trade entries (about 9:50, 10:20, 10:50, 11:20 and 11:50 New York time)

Slots = 5 minus today's entries, and at most 3 entries for the day after the
9:50 run, 4 after the 10:20 run, 5 after the 10:50, 11:20 and 11:50 runs
(the two later runs, added Wednesday 2026-12-16 at the owner's request, only
use slots the morning left open). Same gate, same steps. With no slots left,
skip to "Save".

1. **Market gate:** `python3 trader/market_gate.py`. Exit 0 = PASS. Anything
   else: journal the line it printed, place nothing this run, skip to "Save".
2. `python3 trader-scanner/scan.py orb --quiet` writes `trader/watchlist.json`.
3. `python3 trader/pick.py --above 0.1 --exclude SYM1,SYM2,...` with every
   symbol already traded today. Journal how many were kept and dropped.
4. Go down `trader/picks.json` in its order. For each one, until the slots are
   used up, the cash runs out, or 20 symbols are tried:
   1. `python3 trader-entry/entry.py check SYMBOL --setup orb --write`. Go on
      only if it says triggered.
   2. `python3 trader-exit/exit.py plan --target 1.5R --write` (stop at the
      opening-range midpoint, the default).
   3. **Stop distance (new in week 5):** `python3 trader/stop_gate.py`.
      Exit 0 = PASS. Anything else = skip this candidate (journal the line it
      prints) and go on to the next one. Do not widen the stop to make it pass.
   4. **News check:** `python3 trader/news_gate.py SYMBOL`. Exit 0 = clear,
      exit 1 = skip. Journal the line it prints.
   5. **Time Machine:** `python3 trader-timemachine/timemachine.py run --until
      15:55 --write`. **It is never a skip reason** (the tool refusing
      is not one either). Journal the four odds, the average R, the verdict and
      the seed (19), so Friday can check whether it would have helped. It
      does not set the size.
   6. `python3 trader-alerts/alerts.py quote SYMBOL --write`, then
      `python3 trader-budget/size.py --write` (sizes to the $250 max loss with
      the live price). If it refuses, note why and move on.
   7. "Placing an order" above. After the fill, journal the risk and
      reward:risk measured from the fill price (week 4: ANT and XOM slipped
      past the limits after the check). Journal it only; never resize or
      cancel because of it.
5. Journal each order placed and each candidate skipped, with the reason.

## Run: flatten and score (about 15:43 New York time)

1. Read open positions. Skip every option position (`asset_class`
   `us_option`): it is the owner's, never close it. For each stock position,
   cancel that symbol's open bracket legs
   with `cancel_order_by_id` (`DELETE /v2/orders/{id}`), then `close_position`
   (`DELETE /v2/positions/{symbol}`). Record the sell with `ticket.py fill`.
   Nothing is kept overnight. (If `trader/state/swing.json` still lists a
   position from week 2, it is stale: leave it empty.)
2. Read the open orders again. Apart from orders for option contracts (the
   owner's, leave them), there should be none. Journal anything else left, and
   cancel it.
3. Score the day from Alpaca: equity and today's `FILL` activities. For each
   trade, log symbol, shares, entry, exit, how it ended (target, stop,
   flattened) and P&L in dollars. Score stock trades only. List the owner's
   option positions and fills separately under "owner's options (not the
   autopilot's)": they are in account equity but not in the autopilot's P&L
   or the daily stop. Then log the day's total P&L, the number of
   trades, and equity at the close.
4. **Best R reached (measurement only, new in week 5):** for each trade, from
   free Yahoo 5-minute bars (`query1.finance.yahoo.com/v8/finance/chart/SYM?range=1d&interval=5m`),
   take the highest high from the bar of the entry fill to the exit, and log
   best R = (that high - fill price) / (fill price - stop). Note whether a
   1.25R or 1R target would have been touched. If the bars cannot be read,
   write "best R: no data".

## Run: weekly report (Friday 2027-01-01, a holiday, after 16:00)

Write `trader/journal/week-2026-12-28.md`, in the same shape as
`week-2026-12-21.md`. Starting equity: Thursday 2026-12-24's close,
$100,658.33 for the whole account, of which $1,080.00 was the owner's open
option gain, so **the autopilot starts the week at $99,578.33**. Autopilot
P&L = the sum of the week's stock round trips minus fees; never count the
owner's option gains or losses in it. Report ending equity, P&L in dollars
and percent, trades, win rate, average win and loss, average R, best and
worst, how many trades reached the 1.5R target, one table per day, and SPY
buy and hold from Monday 2026-12-28's close to Thursday 2026-12-31's close
on $99,578.33. Count how many runs the market gate blocked and how many
slots were used. **Stop gate check:** list every candidate it skipped, with
what that stock did afterwards if the bars show it (would it have hit the
stop or the target first). **Best R check:** from the flatten journals, how
many trades touched 1R, 1.25R and 1.5R, and what a 1.25R target would have
made. **Time Machine check:** split the trades into would-skip (average
R <= 0) and would-pass, with win rate and P&L for each. Compare with weeks 1
to 4. List the owner's option trades in their own section. Say plainly
whether the week beat holding SPY. Do not dress up a loss.

## Save (end of every run)

Write plain hyphens, never em dashes: the repository's tests reject them.

The journal is `trader/journal/YYYY-MM-DD.md`, one per day, appended run by run
with the New York time. Commit `trader/journal/`, `trader/state/`,
`trader/portfolio.json` and the run's `trader/*.json` outputs to `main` and push.
Then end the session.
