# Autopilot: paper-trading week 4

The owner asked for this week to run on its own, on the Alpaca **paper**
account only, with rules built from the lessons of weeks 1 to 3 (see
`trader/journal/lessons-2026-11-30.md`, `lessons-2026-12-07.md` and
`lessons-2026-12-14.md`; earlier
runbooks are in git history).
A scheduled task starts a fresh session for each run and points it at this
file. The owner authorized these unattended paper orders, so this file
replaces trader-broker's rule that a person must type yes for each order.
Every other rule in the skills still holds.

- **Week:** Monday 2026-12-21 (from the 11:20 run) to Thursday 2026-12-24.
  Thursday 2026-12-24 the market closes at **13:00** New York time (see
  "Thursday early close"). Friday 2026-12-25 is a holiday. On any later date, do not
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

| rule | week 2 | week 3 | week 4 | lesson (see `lessons-2026-12-14.md`) |
|---|---|---|---|---|
| Market filter | SPY above its open | same | same | |
| Target | 2R | 2R | **1.5R** (min reward:risk 1.25) | week 3: 0 of 12 trades reached 2R; winners were small gains flattened at the close |
| Time Machine | skip if average R <= 0 | same | **run and journal it, never a skip reason** | it vetoed most of the fast movers (NVDA, chips, NFLX, COIN, APP); the trades it let through barely moved |
| Size | $250 at risk, $20,000 max order | $250 at risk, $15,000 max order | **$250 at risk, $20,000 max order** | at $15,000 most trades risked $70-150, so wins were tiny |
| Trades | 6 day trades + 2 swings | 6 day trades | **5 day trades** | 5 x $20,000 roughly fits the cash |
| Run times | 9:50, 10:20, 10:50 | + 11:20, 11:50 (from Thu) | same | |
| Overnight | swings | none | none | |
| Daily stop | -$750 | -$750, stock P&L only | same | |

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
   3. **News check:** `python3 trader/news_gate.py SYMBOL`. Exit 0 = clear,
      exit 1 = skip. Journal the line it prints.
   4. **Time Machine:** `python3 trader-timemachine/timemachine.py run --until
      15:55 --write`. **Week 4: it is never a skip reason** (the tool refusing
      is not one either). Journal the four odds, the average R, the verdict and
      the seed (19), so Friday can check whether it would have helped. It
      does not set the size.
   5. `python3 trader-alerts/alerts.py quote SYMBOL --write`, then
      `python3 trader-budget/size.py --write` (sizes to the $250 max loss with
      the live price). If it refuses, note why and move on.
   6. "Placing an order" above.
5. Journal each order placed and each candidate skipped, with the reason.

## Thursday early close (Thursday 2026-12-24)

The market closes at 13:00 New York time. A one-off scheduled task runs
"flatten and score" at **12:40**; follow the section below exactly as at
15:43. The 15:43 run that day finds the market closed: it journals one line
and stops. Entry runs at 9:50 to 11:50 run as usual.

## Run: flatten and score (about 15:43 New York time; 12:40 on Thursday 2026-12-24)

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

## Run: weekly report (Friday 2026-12-25, a holiday, after 16:00)

Write `trader/journal/week-2026-12-21.md`, in the same shape as
`week-2026-12-14.md`: starting equity (Friday 2026-12-18's closing equity),
ending equity, P&L in dollars and percent, trades, win rate, average win and
loss, average R, best and worst, how many trades reached the 1.5R target, one
table per day, and SPY buy and hold from Monday 2026-12-21's close to
Thursday 2026-12-24's close on the same starting equity. Count how many runs
the market gate blocked and how many slots were used. **Time Machine check:**
split the trades into those it would have skipped (average R <= 0) and those
it would have passed, with win rate and P&L for each. Compare with weeks 1 to
3. List the owner's option trades in their own section. Say plainly whether
the week beat holding SPY. Do not dress up a loss.

## Save (end of every run)

Write plain hyphens, never em dashes: the repository's tests reject them.

The journal is `trader/journal/YYYY-MM-DD.md`, one per day, appended run by run
with the New York time. Commit `trader/journal/`, `trader/state/`,
`trader/portfolio.json` and the run's `trader/*.json` outputs to `main` and push.
Then end the session.
