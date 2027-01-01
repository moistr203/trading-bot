# Trading Strategy

Swing trading US stocks on catalysts. Hold days to weeks, not minutes.
Buy strong stocks in strong sectors when there is a specific, fresh reason (news, earnings beat,
upgrade, big contract). Protect every position with a trailing stop. Cut losers fast at -7%,
let winners run with a tightening trail. Fewer, better trades: max 3 new buys a week.

The hard rules live in CLAUDE.md and scripts/alpaca.py. This file only records lessons.

## Lessons
(The Friday weekly review appends dated lessons here.)

### 2026-11-27
- Cash is a valid position. In a short holiday week the checklist blocked chases and weak-sector buys; that is the system working.
- A catalyst ages fast. If a good idea is blocked only for chasing, re-check it within a day or two for a calmer entry, while the news is still fresh.
- (Rule change 2026-11-30: sector/market trend is no longer required to buy. Prefer trending-up sectors when ideas are otherwise equal.)

### 2026-12-04
- Spread buys across sectors. GOOGL and META (both Communication) fell together this week; avoid holding more than two names from one sector.
- In a weak sector, an analyst upgrade gives little lift. Upgrades in sectors that are holding up (AMGN, healthcare) did better.
- Set a "skip if below $X" price in pre-market. It made the GEV skip at the open clear and rule-based.

### 2026-12-11
- Cash protects in a falling market. ~45% cash kept a -3.1% SPY week to -0.9% for us. Don't rush to fill the invested target when the market is weak.
- Hold max two names per sector. Three healthcare names (AMGN, LLY, HUM) put half the portfolio in one sector; pick the next buys from other sectors.
- The -7% cut can slip on fast drops (GOOGL exited at -8.1%). If a stock is within ~2% of its cut before a big news day (Fed, CPI), consider cutting at the open check.

### 2026-12-18
- Winners need room. META, SNPS and APP were all red at some point and are now +7-10%; the 10% trailing stop let them recover.
- Good news is not always a good trade. If great news gets no lift in a day or two (LLY), treat it as a warning.
- Cash cuts both ways: it protected us in a down week but cost ~1 point vs SPY in a rally. Add on real catalysts, never force it.

### 2026-12-25
- A gain under about 11% is not protected: a 10% trailing stop only reaches break-even once the stock has risen about 11% from entry. SNPS went from +7.6% to a -3.3% loss.
- Six positions of about 10% can only reach about 60% invested. For ideas that pass every check with no big doubts, consider 12-15%; keep 10% for rumors and unsure ideas. Never force it.
- On early-close days the 9:35 AM check is the only one while the market is open, so do everything then.

### 2027-01-01
- Judge the picks apart from the cash. We beat SPY this week (-1.4% vs -2.3%) because of 38% cash; our stocks alone fell about 2.2%. Compare stocks alone with SPY each week.
- Count a gain at its stop level, not at today's price. META peaked near +14.7%, is now +8.3%, and its stop protects only about +3%.
- Know the earnings dates of stocks we already hold, not just new buys. A report can push a price past its stop overnight. Log the dates for all holdings in the Monday pre-market run.
