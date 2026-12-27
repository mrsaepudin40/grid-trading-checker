# Grid Trading Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py) [![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/grid-trading-rules.md)

Score a grid-trading bot setup **before** starting it — range
width vs daily volatility, grid spacing vs round-trip fees
and spread, capital per grid vs venue minimum, portfolio
share, leverage and stop placement — with a **START / ADJUST
FIRST / DO NOT START** verdict.

Grid bots fail quietly: 100 grids in a 10% range look busy
while every round trip pays more in fees than the step earns,
or a leveraged perp grid liquidates inside its own range.
This checker catches that shape from a numbers-only snapshot
— it never starts a bot and never predicts a price.

## Quick start

```bash
python3 scripts/check.py examples/sample-start.json
python3 scripts/check.py examples/sample-adjust.json
python3 scripts/check.py examples/sample-do-not-start.json
```

Python 3 standard library only. No network, no API key, nothing to install.

## How it scores (0-100)

| Component | Points |
|---|---|
| Range & spacing (price in range, width in daily moves, spacing size) | 30 |
| Capital & sizing (portfolio share, per-grid vs minimum, grid count) | 25 |
| Fees & edge (round-trip cost vs spacing, per-trade fee) | 20 |
| Risk controls (leverage, stop below range, review plan, duration) | 25 |

**Hard blockers** force DO NOT START (score capped at 20):
price outside the range, fewer than 3 grids, fees + spread
eating the whole spacing, capital over 50% of portfolio,
leverage over 5x, leveraged perp grid without a stop,
capital per grid below the venue minimum, or a stop loss
inside the range.

Verdicts: **START** >= 80, **ADJUST FIRST** >= 50, otherwise
**DO NOT START**. The report also states `range_width_pct`,
`width_in_daily_moves`, `grid_spacing_pct`,
`round_trip_cost_pct`, `net_spacing_pct`,
`capital_per_grid_usd`, `net_profit_per_grid_usd`,
`portfolio_share_pct`, and `position_in_range_pct`.

See `reference/grid-trading-rules.md` for the snapshot format
and `SKILL.md` for the agent workflow. Example snapshots and
their verified outputs live in `examples/`.

## License

MIT — see [LICENSE](LICENSE).
