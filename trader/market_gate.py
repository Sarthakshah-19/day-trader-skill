#!/usr/bin/env python3
"""Market-direction gate for the autopilot (from Monday 2026-12-07).

Lesson from the week of 2026-11-30: on Friday 2026-12-04 all 15 breakouts were
bought by 10:21 while SPY fell 0.8% from its open, and 10 of them hit their
stop. Long breakouts work when the market is going up with them.

Day mode (default): PASS when SPY's latest completed 5-minute close is above
today's open. (Until Tuesday 2026-12-08 it also had to be above the
opening-range midpoint; the owner relaxed it to the open alone.)

Swing mode (--swing): PASS when SPY is no more than 1% under yesterday's close
(a bounce bought into a market sliding hard tends to keep sliding overnight).

Exit 0 = PASS, 1 = BLOCK, 2 = no data (treat as BLOCK). Prints one line.
Standard library only, free Yahoo chart data. It never places an order.
"""
import argparse
import datetime
import json
import sys
import urllib.request

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0; market gate)"
HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")


def chart(sym):
    last = None
    for host in HOSTS:
        url = "https://%s/v8/finance/chart/%s?range=1d&interval=5m" % (host, sym)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))["chart"]["result"][0]
        except Exception as e:
            last = e
    raise RuntimeError("no chart for %s (%s)" % (sym, last))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbol", default="SPY")
    ap.add_argument("--swing", action="store_true", help="swing mode: SPY not down more than --max-drop today")
    ap.add_argument("--max-drop", type=float, default=1.0, help="percent, swing mode (1.0)")
    a = ap.parse_args()
    try:
        res = chart(a.symbol)
    except RuntimeError as e:
        print("%s: NO DATA (%s), treat as BLOCK" % (a.symbol, e))
        return 2
    meta = res["meta"]
    q = res["indicators"]["quote"][0]
    bars = [(t, o, h, l, c) for t, o, h, l, c in zip(res.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"])
            if None not in (o, h, l, c)]
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    done = [b for b in bars if b[0] + 300 <= now]  # completed 5-minute bars only
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    if a.swing:
        last = meta.get("regularMarketPrice") or (done[-1][4] if done else None)
        if not last or not prev:
            print("%s: NO DATA, treat as BLOCK" % a.symbol)
            return 2
        chg = (last / prev - 1) * 100
        ok = chg >= -a.max_drop
        print("%s: %s (swing) last %.2f, %+.2f%% vs yesterday's close %.2f; limit -%.1f%%"
              % (a.symbol, "PASS" if ok else "BLOCK", last, chg, prev, a.max_drop))
        return 0 if ok else 1
    if len(done) < 4:
        print("%s: BLOCK, opening range not complete yet (%d bars)" % (a.symbol, len(done)))
        return 1
    rng = done[:3]
    hi, lo = max(b[2] for b in rng), min(b[3] for b in rng)
    mid, opn, last = (hi + lo) / 2, rng[0][1], done[-1][4]
    ok = last > opn
    print("%s: %s last 5m close %.2f, opening range %.2f-%.2f (mid %.2f), open %.2f%s"
          % (a.symbol, "PASS" if ok else "BLOCK", last, lo, hi, mid, opn,
             "" if ok else ": the market is not going up, no long breakouts this run"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
