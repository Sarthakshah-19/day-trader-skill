#!/usr/bin/env python3
"""Oversold-bounce swing picks for the autopilot (from Monday 2026-12-07).

The owner asked to test an overnight strategy and to look at stocks that are
down with a good chance to bounce. This finds them late in the session:

    oversold      RSI 14 (Wilder) on daily closes through YESTERDAY under --rsi (35)
    turning up    today's live price above yesterday's close AND above today's open
    stop          the lower of today's and yesterday's low, minus 0.5%, rounded down
    risk cap      skip when the stop is more than --max-risk-pct (6%) under the price

Ranks the survivors most oversold first and writes trader/swing_picks.json.
Reads the symbol list from trader/swing_list.txt (whitespace separated).
Standard library only, free Yahoo chart data. It never places an order.
"""
import argparse
import datetime
import json
import math
import sys
import time
import urllib.request

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0; swing pick)"
HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")


def daily(sym):
    last = None
    for host in HOSTS:
        url = "https://%s/v8/finance/chart/%s?range=3mo&interval=1d" % (host, sym.replace(".", "-"))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))["chart"]["result"][0]
        except Exception as e:
            last = e
    raise RuntimeError(str(last))


def rsi(closes, n=14):
    if len(closes) <= n:
        return None
    gains = [max(closes[i] - closes[i - 1], 0) for i in range(1, len(closes))]
    losses = [max(closes[i - 1] - closes[i], 0) for i in range(1, len(closes))]
    ag, al = sum(gains[:n]) / n, sum(losses[:n]) / n
    for g, l in zip(gains[n:], losses[n:]):
        ag, al = (ag * (n - 1) + g) / n, (al * (n - 1) + l) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def ny_today():
    utc = datetime.datetime.now(datetime.timezone.utc)
    # US Eastern: EDT second Sunday of March to first Sunday of November
    y = utc.year
    mar = datetime.datetime(y, 3, 8 + (6 - datetime.date(y, 3, 8).weekday()) % 7, 7, tzinfo=datetime.timezone.utc)
    nov = datetime.datetime(y, 11, 1 + (6 - datetime.date(y, 11, 1).weekday()) % 7, 6, tzinfo=datetime.timezone.utc)
    off = -4 if mar <= utc < nov else -5
    return (utc + datetime.timedelta(hours=off)).date()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", default="trader/swing_list.txt")
    ap.add_argument("--exclude", default="", help="comma-separated symbols already held or traded today")
    ap.add_argument("--rsi", type=float, default=35.0)
    ap.add_argument("--max-risk-pct", type=float, default=6.0)
    ap.add_argument("--min-price", type=float, default=10.0)
    ap.add_argument("--pause", type=float, default=0.25)
    ap.add_argument("--out", default="trader/swing_picks.json")
    a = ap.parse_args()
    syms = open(a.list).read().split()
    skip = {s.strip().upper() for s in a.exclude.split(",") if s.strip()}
    today = ny_today()
    picks, notes = [], []
    for sym in syms:
        if sym.upper() in skip:
            continue
        try:
            res = daily(sym)
        except RuntimeError as e:
            notes.append("%s: no data (%s)" % (sym, e))
            continue
        q = res["indicators"]["quote"][0]
        rows = [(datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date(), o, h, l, c)
                for t, o, h, l, c in zip(res.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"])
                if None not in (o, h, l, c)]
        if len(rows) < 20:
            continue
        # the last row is today's session in progress only when it is dated today
        if rows[-1][0] < today:
            notes.append("%s: no bar for today yet" % sym)
            continue
        hist, now = rows[:-1], rows[-1]
        r = rsi([x[4] for x in hist])
        last = float(res["meta"].get("regularMarketPrice") or now[4])
        prev, opn = hist[-1][4], now[1]
        if r is None or r >= a.rsi or last < a.min_price:
            continue
        if not (last > prev and last > opn):
            notes.append("%s: RSI %.1f but not turning up (last %.2f, prev close %.2f, open %.2f)" % (sym, r, last, prev, opn))
            continue
        stop = math.floor(min(now[3], hist[-1][3]) * 0.995 * 100) / 100
        risk_pct = (last - stop) / last * 100
        if risk_pct > a.max_risk_pct:
            notes.append("%s: RSI %.1f, turning up, but the stop is %.1f%% away" % (sym, r, risk_pct))
            continue
        picks.append({"symbol": sym.upper(), "rsi_yesterday": round(r, 1), "last": round(last, 2),
                      "prev_close": round(prev, 2), "open": round(opn, 2), "stop": stop,
                      "risk_pct": round(risk_pct, 2), "day_change_pct": round((last / prev - 1) * 100, 2)})
        time.sleep(a.pause)
    picks.sort(key=lambda p: p["rsi_yesterday"])
    json.dump({"date": today.isoformat(), "picks": picks, "notes": notes}, open(a.out, "w"), indent=2)
    for n in notes:
        print("  " + n)
    print("%d swing pick%s (oversold, turning up):" % (len(picks), "" if len(picks) == 1 else "s"))
    for p in picks:
        print("  %-6s RSI %.1f  last %.2f (%+.2f%% today)  stop %.2f (%.1f%% away)"
              % (p["symbol"], p["rsi_yesterday"], p["last"], p["day_change_pct"], p["stop"], p["risk_pct"]))
    print("Wrote %s." % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
