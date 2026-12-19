---
name: orb-box
description: >-
  Opening-range box signals for QQQ, SPY and IWM. Marks the 9:30-9:45 ET box and
  the prior-day and premarket highs and lows, finds the first 5-minute close that
  clears both, then works out the stop, target, 5% size and result by 11:30 ET.
  Signals only: it never places an order. Use for "ORB", "opening range", "box
  breakout", "what did the ORB do today", "backtest the ORB", or from the midday routine.
argument-hint: "[run | backtest] [--date YYYY-MM-DD] [--log]"
---

# orb-box

A day-trade strategy, kept separate from this bot's swing strategy. **It is signal-only.**
Never place, size or change an Alpaca order because of it. CLAUDE.md and
`scripts/alpaca.py` always win.

```bash
python3 .claude/skills/orb-box/orb.py run --log             # today, after 11:35 ET -> memory/ORB-LOG.md
python3 .claude/skills/orb-box/orb.py run --date 2026-12-18 # any morning in the last ~60 days
python3 .claude/skills/orb-box/orb.py backtest              # every morning Yahoo still has
```

## The rules (all times ET, 5-minute candles)

1. **Key levels:** prior day's high and low, premarket high and low.
2. **Box:** the highest and lowest price of the first three candles, 9:30 to 9:45.
3. **Entry:** closes from 9:50 to 11:00 only.
   - Call side: a close above the box high and above the nearest key level over it. Buy the
     shares at that close.
   - Put side: a close below the box low and below the nearest key level under it. Log it
     and skip it, because options and shorting are banned.
   - Out of the box but not past the key level: wait.
   - Already more than 1R past the entry (1R = entry minus stop): skip.
4. **One trade a day:** the first ticker to signal. Ties go QQQ, SPY, IWM. A skipped put
   does not use up the day.
5. **Stop:** the other side of the box. If that is more than 0.75% away, 0.05% below the
   broken key level, or the middle of the box when no level was broken.
6. **Target:** the next key level if it is at least 1.5R away, otherwise 2R.
7. **At +1R:** move the stop to the entry price.
8. **Exit:** target, stop, or 11:30. Never overnight.
9. **Size:** 5% of equity.

## How the replay decides

- If one candle touches both the stop and the target, it counts as the stop.
- The breakeven stop starts on the candle after +1R is reached.
- A level stop closer than 0.1% is replaced by the middle of the box.
- Spread and slippage are not included, so real fills would be a little worse.
- Yahoo data is free and unofficial, and premarket highs and lows can contain bad prints.

## Why it does not trade

These need the owner's decision. Never work around them:

- The limit of 5 buys a week is shared with the swing trades.
- The limit of 6 open positions is often full.
- Every position must carry a 10% trailing stop, and the order script only allows 5-10%.
- Options are banned, so there is no put side.
- No routine runs between 9:45 and 11:30 ET.

Report results exactly as printed. Never call a signal a prediction or a sure thing.
