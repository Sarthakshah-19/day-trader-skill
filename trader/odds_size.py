#!/usr/bin/env python3
"""Pick this trade's dollar size from the Time Machine's verdict.

Reads trader/timemachine.json (written by timemachine.py run --write) and
trader/config.json, and writes trader/config.trade.json: the same rules with
max_order_usd set for this one trade. Then size with
    python3 trader-budget/size.py --config trader/config.trade.json --write

    Strongly toward the target   $30,000
    Leans toward the target      $20,000
    Close to a coin flip         $10,000
    Close to break-even          $10,000
    anything toward the stop     no trade (exit code 1)

Never above the config's own max_order_usd. Standard library only.

    --split N   share the cash left this run across N trades: the size is also
                capped at (cash in trader/portfolio.json - the cash buffer) / N,
                so the last of N entries in one run is not squeezed to a few
                shares. N = the slots still open in this run, this one included.
"""
import argparse
import json
import sys

TIERS = (
    ("Strongly toward the target", 30000),
    ("Leans toward the target", 20000),
    ("Close to a coin flip", 10000),
    ("Close to break-even", 10000),
)


def main():
    ap = argparse.ArgumentParser(description="size one trade from the Time Machine verdict")
    ap.add_argument("--split", type=int, default=0, help="slots still open in this run, this one included")
    a = ap.parse_args()
    tm = json.load(open("trader/timemachine.json"))
    cfg = json.load(open("trader/config.json"))
    verdict = (tm.get("verdict") or "").strip()
    size = next((usd for head, usd in TIERS if verdict.startswith(head)), None)
    sym = (tm.get("plan") or {}).get("symbol", "?")
    if size is None:
        print("%s: no trade, verdict is %r" % (sym, verdict))
        return 1
    cap = cfg.get("max_order_usd") or size
    size = min(size, cap)
    note = ""
    if a.split and a.split > 0:
        cash = float(json.load(open("trader/portfolio.json")).get("cash") or 0)
        buffer = float(cfg.get("budget") or 0) * float(cfg.get("cash_buffer_pct") or 0) / 100
        share = int(max(cash - buffer, 0) / a.split)
        if share < size:
            size, note = share, " (cash shared across %d trades)" % a.split
    if size <= 0:
        print("%s: no cash left above the buffer" % sym)
        return 1
    cfg["max_order_usd"] = size
    json.dump(cfg, open("trader/config.trade.json", "w"), indent=2)
    print("%s: %s -> up to $%s for this trade%s. Wrote trader/config.trade.json." % (
        sym, verdict.split(":")[0], format(size, ","), note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
