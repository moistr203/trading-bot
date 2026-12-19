#!/usr/bin/env python3
"""Opening-range box signals for QQQ, SPY and IWM. Read-only: it never places an order.

  orb.py run [--date YYYY-MM-DD] [--log] [--json]   one morning (default: today, New York)
  orb.py backtest                                   every full morning Yahoo still has (about 60 days)

Data: free Yahoo 5-minute bars, premarket included. Only completed bars are used.
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import date, datetime, time as T, timedelta
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
TICKERS = ["QQQ", "SPY", "IWM"]       # also the tie-break order
BAR = timedelta(minutes=5)
OPEN, BOX_END, CLOSE = T(9, 30), T(9, 45), T(16, 0)
FIRST_ENTRY, LAST_ENTRY, FLAT = T(9, 50), T(11, 0), T(11, 30)
MAX_STOP_PCT = 0.0075                 # box stop wider than this: use the tighter stop
LEVEL_PAD = 0.0005                    # "just past" a broken key level = 0.05 %
MIN_STOP_PCT = 0.001                  # a level stop tighter than this is noise: use the box middle
MIN_TARGET_R, DEFAULT_R = 1.5, 2.0
SIZE_PCT = 0.05
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LOG = os.path.join(ROOT, "memory", "ORB-LOG.md")


def fetch(sym):
    """-> {date: [(start, open, high, low, close), ...]} in New York time."""
    path = f"/v8/finance/chart/{sym}?range=60d&interval=5m&includePrePost=true"
    err = None
    for host in ("query2", "query1"):
        try:
            req = urllib.request.Request(f"https://{host}.finance.yahoo.com{path}",
                                         headers={"User-Agent": "Mozilla/5.0 (compatible; orb-box/1.0)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                res = json.load(r)["chart"]["result"][0]
            break
        except Exception as e:  # network, rate limit or a changed format: try the other host once
            err = e
    else:
        raise RuntimeError(f"Yahoo data failed for {sym}: {err}")
    q, days = res["indicators"]["quote"][0], {}
    for ts, o, h, l, c in zip(res["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if ts % 300 or None in (o, h, l, c):   # skip gaps and Yahoo's unfinished live tick
            continue
        t = datetime.fromtimestamp(ts, NY)
        days.setdefault(t.date(), []).append((t, o, h, l, c))
    return days


def between(bars, a, b):
    return [x for x in bars if a <= x[0].time() < b]


def key_levels(days, day):
    prior = [d for d in sorted(days) if d < day and between(days[d], OPEN, CLOSE)]
    if not prior:
        return None
    reg = between(days[prior[-1]], OPEN, CLOSE)
    lv = {"prior day high": max(b[2] for b in reg), "prior day low": min(b[3] for b in reg)}
    pre = between(days[day], T(4, 0), OPEN)
    if pre:
        lv["premarket high"] = max(b[2] for b in pre)
        lv["premarket low"] = min(b[3] for b in pre)
    return lv


def build_call(entry, hi, lo, broken, levels):
    """Stop and target for a call-side entry. broken = the key level cleared, or None."""
    stop, why = lo, "box low"
    if (entry - lo) / entry > MAX_STOP_PCT:
        stop, why = (hi + lo) / 2, "box middle"
        if broken is not None:
            s = broken * (1 - LEVEL_PAD)
            if (entry - s) / entry >= MIN_STOP_PCT:
                stop, why = s, "just below the broken key level"
    risk = entry - stop
    target, twhy = entry + DEFAULT_R * risk, f"{DEFAULT_R:g}R"
    above = [(v, n) for n, v in levels.items() if v > entry]
    if above and min(above)[0] - entry >= MIN_TARGET_R * risk:
        target, twhy = min(above)
    return {"entry": entry, "stop": stop, "stop_rule": why, "target": target,
            "target_rule": twhy, "risk": risk}


def follow(plan, bars):
    """Walk the bars after entry. The stop is checked before the target; breakeven applies from the next bar."""
    stop, risk = plan["stop"], plan["risk"]
    for t, o, h, l, c in bars:
        end = (t + BAR).strftime("%H:%M")
        if l <= stop:
            px = min(o, stop)
            return {"result": "breakeven stop" if stop == plan["entry"] else "stop", "exit": px,
                    "exit_time": end, "r": (px - plan["entry"]) / risk}
        if h >= plan["target"]:
            return {"result": "target", "exit": plan["target"], "exit_time": end,
                    "r": (plan["target"] - plan["entry"]) / risk}
        if h >= plan["entry"] + risk:
            stop = plan["entry"]
        if (t + BAR).time() >= FLAT:
            return {"result": "time exit", "exit": c, "exit_time": end, "r": (c - plan["entry"]) / risk}
    last = bars[-1][4] if bars else plan["entry"]
    return {"result": "open", "last": last, "stop_now": stop, "r": (last - plan["entry"]) / risk,
            "too_late": last > plan["entry"] + risk}


def scan(days, day, now):
    """First call signal and first put signal for one ticker, or a reason there is no box."""
    bars = [b for b in days.get(day, []) if b[0] + BAR <= now]
    box = between(bars, OPEN, BOX_END)
    if len(box) != 3:
        return {"error": "no complete 9:30-9:45 box"}
    levels = key_levels({**days, day: bars}, day)
    if not levels:
        return {"error": "no prior day data"}
    hi, lo = max(b[2] for b in box), min(b[3] for b in box)
    up = min((v for v in levels.values() if v > hi), default=None)
    dn = max((v for v in levels.values() if v < lo), default=None)
    out = {"box_high": hi, "box_low": lo, "levels": levels, "call": None, "put": None}
    for b in between(bars, BOX_END, CLOSE):
        end, c = (b[0] + BAR).time(), b[4]
        if not FIRST_ENTRY <= end <= LAST_ENTRY:
            continue
        if not out["call"] and c > hi and (up is None or c > up):
            p = build_call(c, hi, lo, up, levels)
            p["time"] = end.strftime("%H:%M")
            p.update(follow(p, [x for x in bars if x[0] > b[0]]))
            out["call"] = p
        if not out["put"] and c < lo and (dn is None or c < dn):
            out["put"] = {"time": end.strftime("%H:%M"), "entry": c}
    return out


def morning(data, day, now):
    """One trade a day: the first ticker with a call signal. Puts are noted and skipped."""
    scans = {s: scan(data[s], day, now) for s in TICKERS}
    calls = [(v["call"]["time"], i, s) for i, (s, v) in enumerate(scans.items()) if v.get("call")]
    return {"date": day.isoformat(), "scans": scans, "pick": min(calls)[2] if calls else None}


def equity():
    try:
        with open(os.path.join(ROOT, "docs", "data.json"), encoding="utf-8") as f:
            return float(json.load(f)["account"]["equity"])
    except (OSError, KeyError, TypeError, ValueError):
        return None


def report(m):
    lines = []
    for s, v in m["scans"].items():
        if "error" in v:
            lines.append(f"- {s}: skipped, {v['error']}.")
            continue
        lv = ", ".join(f"{n} {x:.2f}" for n, x in v["levels"].items())
        sig = [f"call side at {v['call']['time']}"] if v["call"] else []
        if v["put"]:
            sig.append(f"PUT side at {v['put']['time']} near {v['put']['entry']:.2f} (logged and skipped: options are banned)")
        lines.append(f"- {s}: box {v['box_low']:.2f}-{v['box_high']:.2f}; {lv}. Signal: {'; '.join(sig) or 'none'}.")
    if not m["pick"]:
        return lines + ["- **No call-side trade.**"]
    p = m["scans"][m["pick"]]["call"]
    lines.append(f"- **Signal (no order placed): {m['pick']}** at {p['time']} ET, entry {p['entry']:.2f}, stop {p['stop']:.2f} "
                 f"({p['stop_rule']}), target {p['target']:.2f} ({p['target_rule']}).")
    if p["result"] == "open":
        lines.append(f"- Still open: last {p['last']:.2f} ({p['r']:+.2f}R), stop now {p['stop_now']:.2f}."
                     + (" SKIP: already more than 1R past the entry." if p["too_late"] else ""))
    else:
        lines.append(f"- Would have closed: {p['result']} at {p['exit']:.2f} by {p['exit_time']} ET, **{p['r']:+.2f}R**.")
    eq = equity()
    if eq:
        n = int(eq * SIZE_PCT / p["entry"])
        lines.append(f"- Size at 5% of equity: {n} shares, about ${n * p['risk']:.2f} at risk.")
    return lines


def write_log(m, lines):
    head = "# ORB Log\n\nSignals only. No orders are placed. Newest first.\n"
    old = open(LOG, encoding="utf-8").read() if os.path.exists(LOG) else head
    title = f"## {m['date']} orb-box"
    if title in old:
        return "already logged"
    top, sep, rest = old.partition("\n## ")
    with open(LOG, "w", encoding="utf-8") as f:
        f.write(top.rstrip("\n") + f"\n\n{title}\n" + "\n".join(lines) + "\n" + (sep + rest if sep else ""))
    return "logged to memory/ORB-LOG.md"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "backtest"])
    ap.add_argument("--date", type=date.fromisoformat)
    ap.add_argument("--log", action="store_true", help="add the finished morning to memory/ORB-LOG.md")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    now = datetime.now(NY)
    data = {}
    try:
        for s in TICKERS:
            data[s] = fetch(s)
            time.sleep(0.5)
    except RuntimeError as e:
        sys.exit(str(e))

    if a.cmd == "run":
        day = a.date or now.date()
        if not any(between(data[s].get(day, []), OPEN, CLOSE) for s in TICKERS):
            sys.exit(f"No regular-session bars for {day}: market closed, not open yet, or too old.")
        m = morning(data, day, now)
        lines = report(m)
        print(json.dumps(m, indent=1) if a.json else "\n".join([f"{day} opening-range box"] + lines))
        if a.log:
            done = now >= datetime.combine(day, FLAT, NY) + BAR
            print(write_log(m, lines) if done else "Not logged: wait until 11:35 ET.", file=sys.stderr)
        return

    trades, days, puts = [], 0, 0
    for day in sorted(set.intersection(*(set(data[s]) for s in TICKERS))):
        if now < datetime.combine(day, FLAT, NY) + BAR:
            continue
        m = morning(data, day, now)
        if all("error" in v for v in m["scans"].values()):
            continue
        days += 1
        puts += any(v.get("put") for v in m["scans"].values())
        if m["pick"]:
            trades.append((m["date"], m["pick"], m["scans"][m["pick"]]["call"]))
    if a.json:
        return print(json.dumps(trades, indent=1))
    for d, s, p in trades:
        print(f"{d} {s:<4}{p['time']}  entry {p['entry']:8.2f}  stop {p['stop']:8.2f}  target {p['target']:8.2f}"
              f"  {p['result']:<15}{p['r']:+.2f}R")
    print(f"\n{days} mornings, {len(trades)} call-side trades, {puts} mornings with a skipped put signal.")
    if trades:
        rs = [p["r"] for *_, p in trades]
        kinds = {}
        for *_, p in trades:
            kinds[p["result"]] = kinds.get(p["result"], 0) + 1
        print(", ".join(f"{k}: {n}" for k, n in sorted(kinds.items())))
        print(f"Total {sum(rs):+.2f}R, average {sum(rs) / len(rs):+.3f}R, before spread and slippage.")
        print("A small sample of past days. It is not a prediction.")


if __name__ == "__main__":
    main()
