# Grid Trading Rules — snapshot format

One JSON object, numbers only. Never include API keys, seed
phrases, passwords, or exchange logins — the checker refuses
credential-shaped fields.

## Fields

| Field | Meaning |
|---|---|
| `pair` | Market label, e.g. `BTC/USDT` |
| `mode` | `spot` or `perp` |
| `current_price` | Price right now |
| `lower_price` / `upper_price` | Grid range bounds |
| `grid_count` | Number of grid levels (integer >= 2) |
| `capital_usd` | Capital allocated to this grid |
| `portfolio_usd` | Total portfolio value |
| `fee_pct_per_trade` | Fee per side, percent (maker fee if the bot rests orders) |
| `spread_pct` | Typical bid/ask spread, percent |
| `volatility_24h_pct` | Typical daily move, percent |
| `leverage` | 1 for spot |
| `has_stop_loss` | Whether a stop exists |
| `stop_loss_price` | Stop price, 0 if none |
| `has_review_plan` | Scheduled range review exists |
| `duration_days` | Planned run length, 0 = open-ended |
| `min_order_usd` | Venue minimum order size |

## Derived figures

- `grid_spacing_pct` is geometric: `(upper/lower)^(1/(grids-1)) - 1`.
- `round_trip_cost_pct = 2 * fee_pct_per_trade + spread_pct`.
- `net_spacing_pct = grid_spacing_pct - round_trip_cost_pct`;
  at or below zero, every completed grid loses money.
- `net_profit_per_grid_usd` applies the net spacing to
  `capital_usd / grid_count`.
- `width_in_daily_moves` compares range width with
  `volatility_24h_pct`; 2-8 is the healthy band.

## Rules of thumb

- Spacing under 0.5% rarely survives fees; under 0.25% almost never.
- Round-trip costs should take under 30% of a grid step.
- Grid capital over 20% of portfolio deserves a second look;
  over 50% is a hard blocker.
- A stop belongs below the range, never inside it.
- Leveraged perp grids need a stop and liquidation far
  outside the range; over 5x is a hard blocker.
- Price near a range edge means most grids sit idle on one
  side — recenter or wait.
