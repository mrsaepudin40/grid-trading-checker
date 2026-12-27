---
name: grid-trading-checker
description: Score a grid-trading bot setup before starting it — range width vs daily volatility, grid spacing vs round-trip fees and spread, capital per grid vs venue minimum, portfolio share, leverage and stop placement — with a START, ADJUST FIRST, or DO NOT START verdict. No network, no API key.
summary: Check whether a grid bot's spacing actually earns after fees, at a size and leverage that survive a range break.
version: 1.0.0
tags: [trading, grid-trading, crypto, bot, risk, agent-tools]
keywords: [grid bot, grid spacing, range trading, maker fee, leverage, stop loss]
use_cases:
  - Vet a spot or perp grid bot before switching it on
  - Decide grid count so spacing stays profitable after fees
  - Audit a running grid whose range price has drifted out of
  - Compare two grid configurations on net profit per grid
docs_url: https://github.com/mrsaepudin40/grid-trading-checker
---

# Grid Trading Checker

Score a grid-trading setup **before** starting the bot: range
width measured in typical daily moves, geometric grid spacing
minus round-trip fees and spread, capital per grid vs the venue
minimum, portfolio share, leverage, and stop placement —
scored 0 to 100, verdict **START**, **ADJUST FIRST**, or
**DO NOT START**, with net profit per grid in dollars.

Grid bots fail quietly: 100 grids in a 10% range look busy
while every round trip pays more in fees than the step earns,
a leveraged perp grid liquidates inside its own range, or
price leaves the range and the bot holds a full bag with no
plan. This checker catches that shape from a numbers-only
snapshot.

## What this skill does NOT do

It never asks for keys, seed phrases, or exchange logins — the
snapshot carries setup numbers only, and the checker refuses
credential-shaped fields. It never starts, modifies, or stops
a bot; the user does that at their venue. It does not predict
prices or ranging behaviour: a high score means the geometry
pays after costs, not that price will stay in range. Any hard
blocker means DO NOT START, whatever the score says.

## Requirements

Python 3, terminal, read/write access. No network, no API
key, nothing to install. `scripts/check.py` is standard
library only.

## Workflow

### 1. Build the snapshot from the real bot ticket
Read the venue's actual fee schedule and minimum order, then
build one JSON object per `reference/grid-trading-rules.md`:
`pair`, `mode` (`spot` / `perp`), `current_price`,
`lower_price`, `upper_price`, `grid_count`, `capital_usd`,
`portfolio_usd`, `fee_pct_per_trade`, `spread_pct`,
`volatility_24h_pct`, `leverage`, `has_stop_loss`,
`stop_loss_price`, `has_review_plan`, `duration_days`, and
`min_order_usd`.

### 2. Run the checker
`python3 scripts/check.py examples/sample-start.json`

### 3. Act on the verdict
START: switch it on as written, keep the review plan.
ADJUST FIRST: apply the notes (fewer grids, wider range,
smaller capital, stop below the range) and re-score.
DO NOT START: fix the hard blockers — a grid whose fees eat
its spacing, or leveraged without a stop, cannot be
parameter-tweaked into safety.

## Examples
`examples/sample-start.json`, `sample-adjust.json`, and
`sample-do-not-start.json`, each with its verified
`sample-report-*.json` output.
