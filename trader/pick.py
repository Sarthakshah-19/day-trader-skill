#!/usr/bin/env python3
"""Rank the scanner's opening-range breakouts for the autopilot.

Reads trader/watchlist.json (from trader-scanner/scan.py orb), fetches a live
price for each hit, and keeps only the hits whose live price is still close to
the breakout price:

    plan entry  = the trigger bar's close (watchlist "price")
    plan stop   = the opening-range midpoint, rounded down (trader-exit's default)
    R           = plan entry - plan stop
    keep when     plan entry - BAND*R  <=  live  <=  plan entry + ABOVE*R

A live price far above the entry means the move already happened (the 2R
target is too close for the risk). A live price far below it means the stop is
right under the price and normal noise will hit it. Both were the cause of
Monday morning's weak entries (AKAM, ASML).

Kept hits are ranked by how close the live price is to the plan entry, in R,
closest first. Prints one line per hit and writes trader/picks.json.
Standard library only. It never places an order.
"""
import argparse
import datetime
import json
import math
import sys
import time
import urllib.request

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0; autopilot pick)"
HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")


def live_price(sym):
    last = None
    for host in HOSTS:
        url = "https://%s/v8/finance/chart/%s?range=1d&interval=1m" % (host, sym.upper().replace(".", "-"))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            m = data["chart"]["result"][0]["meta"]
            p = m.get("regularMarketPrice")
            if p is not None:
                return float(p)
        except Exception as e:  # try the other host
            last = e
    raise RuntimeError("no live price for %s (%s)" % (sym, last))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--watchlist", default="trader/watchlist.json")
    ap.add_argument("--exclude", default="", help="comma-separated symbols already traded today")
    ap.add_argument("--band", type=float, default=0.5, help="how far under the entry, in R (0.5)")
    ap.add_argument("--above", type=float, default=0.15,
                    help="how far over the entry, in R (0.15): with a 1R target, more than that\n"
                         "pushes reward:risk under the 0.75 minimum")
    ap.add_argument("--min-price", type=float, default=5.0, help="skip stocks under this price (5)")
    ap.add_argument("--max", type=int, default=40, help="most hits to price-check (40)")
    ap.add_argument("--pause", type=float, default=0.2)
    ap.add_argument("--out", default="trader/picks.json")
    a = ap.parse_args()

    w = json.load(open(a.watchlist))
    hits = w.get("hits") or w.get("watchlist") or []
    skip = {s.strip().upper() for s in a.exclude.split(",") if s.strip()}
    # freshest triggers first, then the furthest over the range: those are the
    # most likely to still be near their entry
    hits = [h for h in hits if "orb" in h.get("setups", ["orb"]) and h.get("symbol", "").upper() not in skip]
    hits.sort(key=lambda h: (-(h.get("bar_index") or 0), -(h.get("pct_over") or 0)))

    kept, dropped = [], []
    for h in hits[: a.max]:
        sym = h["symbol"].upper()
        entry = float(h["price"])
        stop = math.floor((float(h["or_high"]) + float(h["or_low"])) / 2 * 100) / 100
        risk = round(entry - stop, 4)
        row = {"symbol": sym, "entry": entry, "stop": stop, "risk": risk, "trigger": h.get("at")}
        if entry < a.min_price:
            row["why"] = "price under $%.0f" % a.min_price
            dropped.append(row)
            continue
        if risk <= 0:
            row["why"] = "no room between entry and stop"
            dropped.append(row)
            continue
        try:
            live = live_price(sym)
        except RuntimeError as e:
            row["why"] = str(e)
            dropped.append(row)
            continue
        off_r = (live - entry) / risk
        row.update(live=live, off_r=round(off_r, 2))
        if off_r > a.above:
            row["why"] = "ran %.2fR past the entry" % off_r
            dropped.append(row)
        elif off_r < -a.band:
            row["why"] = "%.2fR under the entry, too close to the stop" % -off_r
            dropped.append(row)
        else:
            kept.append(row)
        time.sleep(a.pause)

    kept.sort(key=lambda r: abs(r["off_r"]))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump({"created_at": now, "band_r": a.band, "above_r": a.above, "picks": kept, "dropped": dropped},
              open(a.out, "w"), indent=1)
    print("%d hits checked, %d still near their entry (-%.2fR to +%.2fR), %d dropped." % (
        len(kept) + len(dropped), len(kept), a.band, a.above, len(dropped)))
    for i, r in enumerate(kept, 1):
        print("%2d %-6s live %.2f  entry %.2f  stop %.2f  R %.2f  off %+.2fR  (trigger %s)" % (
            i, r["symbol"], r["live"], r["entry"], r["stop"], r["risk"], r["off_r"], r["trigger"]))
    print("Wrote %s. Nothing was placed." % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
