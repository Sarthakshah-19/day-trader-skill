#!/usr/bin/env python3
"""News gate for one symbol: skip it only for real company events.

    python3 trader/news_gate.py SYMBOL        exit 0 = clear, exit 1 = skip

Runs trader-news/news.py for the symbol (Yahoo headlines, last 24 hours) and
skips only when a headline is about THIS company (its ticker or a word of its
name is in the headline) and describes an event that makes the day jumpy or
one-sided:

  earnings   a report, results, a beat or miss, guidance, an earnings date,
             "ahead of earnings". Not opinion pieces that only mention
             earnings or valuation ("Is X priced right for its earnings?").
  halt       a trading halt or suspension
  fda        an FDA decision, approval, complete response letter, PDUFA or
             trial readout
  dilution   a share offering, ATM program or convertible notes
  legal      an SEC/DOJ probe, subpoena, charges, fraud, class action
  buyout     the company agreeing to be acquired (the price gets pinned)

Everything else (analyst notes, product news, sector pieces, other companies'
results) never causes a skip. Standard library only. It never places an order.
"""
import json
import re
import subprocess
import sys
import urllib.request

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0; autopilot news gate)"

EVENTS = (
    ("earnings", r"\b(reports?|reported|posts?|posted|delivers?|announces?)\b[^.]*\b(results|earnings|revenue|eps)\b"
                 r"|\b(q[1-4]|first|second|third|fourth|fiscal)[- ](quarter )?(results|earnings)\b"
                 r"|\bearnings (preview|date|call|release|report|day|week|beat|miss)\b"
                 r"|\b(ahead of|before|into|after) (its |the |q[1-4] )?(earnings|results|report)\b"
                 r"|\b(beats?|miss(es)?|tops?|exceeds?|falls? short of) (\w+ )?(estimates|expectations|consensus|forecasts?)\b"
                 r"|\b(raises?|cuts?|lowers?|boosts?|reaffirms?|withdraws?|issues?) (its |full[- ]year |annual |fy\d* )?(guidance|outlook|forecast)\b"
                 r"|\b(to report|will report|set to report|reports? (today|tomorrow|tonight|after the bell|before the bell))\b"),
    ("halt", r"\b(trading halt|halted|halts trading|suspends? trading|trading suspended)\b"),
    ("fda", r"\b(fda|pdufa|complete response letter|crl|topline|top-line|phase (1|2|3|i|ii|iii)\b[^.]*\b(data|results|trial))\b"),
    ("dilution", r"\b(public offering|priced? (an? )?(\$[\d.,]+ ?\w* )?offering|proposed offering|at-the-market|atm program"
                 r"|secondary offering|share sale|convertible (senior )?notes)\b"),
    ("legal", r"\b(sec (probe|investigation|charges|subpoena)|doj|department of justice|subpoena|indict\w*"
              r"|fraud (charges?|probe|investigation|lawsuit|allegations?)|(charged|accused|sued) (with|of|for) fraud|class action)\b"),
    ("buyout", r"\b(to be acquired|agrees? to be (bought|acquired)|take[- ]private|go[- ]private|tender offer"
               r"|definitive (merger )?agreement to be acquired|buyout)\b"),
)
# An earnings report still to come inside today's session (during market hours).
UPCOMING = (r"\b(to report|will report|set to report|reports? (today|this morning|at noon|during)|ahead of (its |the |q[1-4] )?"
            r"(earnings|results|report) (today|this morning))\b")
STOP = {"inc", "corp", "corporation", "company", "co", "ltd", "plc", "holdings", "group", "the", "and",
        "technologies", "technology", "class", "common", "stock", "shares", "sa", "nv", "ag", "se", "lp"}


def company_words(sym):
    """A few distinctive words of the company name, from Yahoo's chart meta."""
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=1d" % sym
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15) as r:
            m = json.loads(r.read().decode("utf-8"))["chart"]["result"][0]["meta"]
        name = m.get("longName") or m.get("shortName") or ""
    except Exception:
        name = ""
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'&-]+", name) if w.lower().strip("'") not in STOP and len(w) > 2]
    return name, words[:2]


OPINION = re.compile(r"\?\s*$|\b(since (its |the )?last earnings|buy before|should you|is it time|time for you"
                     r"|stock to (buy|watch)|what to expect|here'?s why|what investors)\b", re.I)


def about_company(title, sym, words):
    if re.search(r"(?<![A-Za-z])\(?%s\)?(?![A-Za-z])" % re.escape(sym), title):
        return True
    return any(re.search(r"\b%s\b" % re.escape(w), title, re.I) for w in words[:1])


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    sym = sys.argv[1].upper()
    out = subprocess.run([sys.executable, "trader-news/news.py", "--tickers", sym, "--hours", "24",
                          "--no-sec", "--dry-run", "--json"], capture_output=True, text=True, timeout=90)
    try:
        items = json.loads(out.stdout).get("items", [])
    except ValueError:
        print("%s: CLEAR (news unavailable: %s)" % (sym, (out.stderr or "no output").strip()[:120]))
        return 0
    name, words = company_words(sym)
    reported = []
    for it in items:
        title = it.get("title") or ""
        if not about_company(title, sym, words) or OPINION.search(title):
            continue
        for label, rx in EVENTS:
            if re.search(rx, title, re.I):
                if label == "earnings" and not re.search(UPCOMING, title, re.I):
                    # From Friday 2026-12-04: a report that is already out is no reason to skip.
                    # The stock is an after-earnings mover; the breakout and stop handle it.
                    reported.append(title[:90])
                    break
                print("%s: SKIP (%s) %s  [%s]" % (sym, label, title, (it.get("time") or "")[:16]))
                return 1
    for note in reported[:1]:
        print("%s: earnings already reported, allowed (after-earnings mover): %s" % (sym, note))
    print("%s: CLEAR (%d headlines, none is a %s event)" % (sym, len(items), name or sym))
    return 0


if __name__ == "__main__":
    sys.exit(main())
