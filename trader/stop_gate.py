#!/usr/bin/env python3
"""Minimum stop distance gate for the autopilot (from Monday 2026-12-28).

Lesson from week 4 (2026-12-21): UL's opening range was $0.18 wide, so its
stop sat $0.11 (0.17% of the price) under the entry. Ordinary noise hit it
44 minutes later for -1.09R, the worst R of the week. JNJ's 0.27% stop went
the same way on Thursday.

Reads trader/plan.json (written by trader-exit) and passes only when the stop
is at least --min-pct percent of the entry under it.

Exit 0 = PASS, 1 = SKIP (stop too tight), 2 = no usable plan (treat as SKIP).
Prints one line. Standard library only. It never places an order.
"""
import argparse
import json
import sys

DEFAULT_MIN_PCT = 0.3


def check(plan, min_pct=DEFAULT_MIN_PCT):
    """Return (code, line) for a trader-exit plan dict."""
    sym = plan.get("symbol") or "?"
    try:
        entry = float(plan["entry"])
        stop = float(plan["stop"])
    except (KeyError, TypeError, ValueError):
        return 2, "%s: NO PLAN (entry or stop missing), treat as SKIP" % sym
    if entry <= 0 or stop >= entry:
        return 2, "%s: BAD PLAN (entry %s, stop %s), treat as SKIP" % (sym, entry, stop)
    pct = (entry - stop) / entry * 100
    detail = "stop $%.2f is $%.2f (%.2f%%) under the entry $%.2f, minimum %.2f%%" % (
        stop, entry - stop, pct, entry, min_pct)
    if pct + 1e-9 < min_pct:
        return 1, "%s: SKIP %s: too tight, ordinary noise would stop it out" % (sym, detail)
    return 0, "%s: PASS %s" % (sym, detail)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plan", default="trader/plan.json")
    ap.add_argument("--min-pct", type=float, default=DEFAULT_MIN_PCT,
                    help="minimum stop distance in percent of the entry (%.1f)" % DEFAULT_MIN_PCT)
    a = ap.parse_args(argv)
    try:
        with open(a.plan) as f:
            plan = json.load(f)
    except (OSError, ValueError) as e:
        print("NO PLAN (%s), treat as SKIP" % e)
        return 2
    code, line = check(plan, a.min_pct)
    print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
