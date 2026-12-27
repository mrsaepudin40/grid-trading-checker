#!/usr/bin/env python3
"""Score a grid-trading setup before starting the bot.

Stdlib only, no network, no API key. Input is one JSON snapshot;
see reference/grid-trading-rules.md for the field list.
"""
import json
import sys

FORBIDDEN = ("seed", "private_key", "password", "api_secret", "mnemonic")


def load(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("snapshot must be a JSON object")
    for key in data:
        low = key.lower()
        if any(word in low for word in FORBIDDEN):
            raise ValueError(f"refusing credential-shaped field: {key}")
    return data


def num(data, key, default=0.0):
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    return float(value)


def flag(data, key):
    value = data.get(key, False)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be true or false")
    return value


def score(data):
    pair = str(data.get("pair", ""))
    mode = str(data.get("mode", "spot")).lower()
    current = num(data, "current_price")
    lower = num(data, "lower_price")
    upper = num(data, "upper_price")
    grids = num(data, "grid_count")
    capital = num(data, "capital_usd")
    portfolio = num(data, "portfolio_usd")
    fee = num(data, "fee_pct_per_trade")
    spread = num(data, "spread_pct")
    volatility = num(data, "volatility_24h_pct")
    leverage = num(data, "leverage", 1.0)
    stop = num(data, "stop_loss_price")
    has_stop = flag(data, "has_stop_loss")
    review = flag(data, "has_review_plan")
    duration = num(data, "duration_days")
    min_order = num(data, "min_order_usd")

    if mode not in ("spot", "perp"):
        raise ValueError("mode must be spot or perp")
    if current <= 0 or lower <= 0 or upper <= 0 or capital <= 0 or portfolio <= 0:
        raise ValueError("prices, capital_usd and portfolio_usd must be > 0")
    if grids != int(grids) or grids < 2:
        raise ValueError("grid_count must be an integer >= 2")
    grids = int(grids)

    notes, blockers = [], []
    mid = (lower + upper) / 2
    range_width_pct = (upper - lower) / mid * 100 if upper > lower else 0.0
    spacing_pct = ((upper / lower) ** (1 / (grids - 1)) - 1) * 100 if upper > lower else 0.0
    round_trip_cost_pct = 2 * fee + spread
    net_spacing_pct = spacing_pct - round_trip_cost_pct
    capital_per_grid = capital / grids
    portfolio_share_pct = capital / portfolio * 100
    position_in_range_pct = (current - lower) / (upper - lower) * 100 if upper > lower else 0.0
    net_profit_per_grid_usd = capital_per_grid * net_spacing_pct / 100
    width_in_daily_moves = range_width_pct / volatility if volatility > 0 else 0.0

    # Hard blockers
    if upper <= lower:
        blockers.append("upper_price must be above lower_price")
    if not (lower < current < upper):
        blockers.append("current price is outside the grid range — the bot would sit idle or buy the top")
    if grids < 3:
        blockers.append("fewer than 3 grids is not a grid")
    if net_spacing_pct <= 0:
        blockers.append("fees + spread eat the whole grid spacing — every round trip loses money")
    if portfolio_share_pct > 50:
        blockers.append("grid capital is over 50% of the portfolio")
    if leverage > 5:
        blockers.append("leverage over 5x on a grid invites liquidation inside the range")
    if mode == "perp" and leverage > 1 and not has_stop:
        blockers.append("leveraged perp grid without a stop loss")
    if min_order > 0 and capital_per_grid < min_order:
        blockers.append("capital per grid is below the venue minimum order")
    if has_stop and stop >= lower:
        blockers.append("stop loss sits inside/above the grid range — it would trigger during normal grid operation")

    # Range & spacing (30)
    range_pts = 0.0
    if lower < current < upper:
        range_pts += 8
        if 20 <= position_in_range_pct <= 80:
            range_pts += 4
        else:
            notes.append("price is near a range edge — most grids sit on one side")
    if 2 <= width_in_daily_moves <= 8:
        range_pts += 10
    elif 1 <= width_in_daily_moves <= 12:
        range_pts += 5
        notes.append("range width is far from 2-8 typical daily moves — grids will idle or exit fast")
    else:
        notes.append("range width vs daily volatility is extreme — rethink the bounds")
    if spacing_pct >= 0.5:
        range_pts += 8
    elif spacing_pct >= 0.25:
        range_pts += 4
        notes.append("grid spacing under 0.5% leaves little room after costs")
    else:
        notes.append("grid spacing is tiny — consider fewer grids or a wider range")

    # Capital & sizing (25)
    size_pts = 0.0
    if portfolio_share_pct <= 20:
        size_pts += 12
    elif portfolio_share_pct <= 35:
        size_pts += 7
        notes.append("grid uses a large share of the portfolio")
    elif portfolio_share_pct <= 50:
        size_pts += 3
        notes.append("grid uses up to half the portfolio — a range break hurts")
    if min_order <= 0 or capital_per_grid >= 3 * min_order:
        size_pts += 8
    elif capital_per_grid >= min_order:
        size_pts += 4
        notes.append("capital per grid is barely above the venue minimum")
    if 5 <= grids <= 60:
        size_pts += 5
    else:
        size_pts += 2
        notes.append("grid count outside the usual 5-60 band")

    # Fees & edge (20)
    fee_pts = 0.0
    if spacing_pct > 0:
        cost_ratio = round_trip_cost_pct / spacing_pct
        if cost_ratio <= 0.3:
            fee_pts += 14
        elif cost_ratio <= 0.6:
            fee_pts += 8
            notes.append("round-trip costs take over 30% of each grid step")
        elif cost_ratio < 1:
            fee_pts += 3
            notes.append("round-trip costs take most of each grid step")
    if fee <= 0.1:
        fee_pts += 6
    elif fee <= 0.25:
        fee_pts += 3
        notes.append("per-trade fee is high for grid trading — maker fees matter")

    # Risk controls (25)
    risk_pts = 0.0
    if mode == "spot" and leverage <= 1:
        risk_pts += 10
    elif leverage <= 2:
        risk_pts += 6
        notes.append("leveraged grid — liquidation price must sit far outside the range")
    elif leverage <= 5:
        risk_pts += 2
        notes.append("high leverage for a grid bot")
    if has_stop and 0 < stop < lower:
        risk_pts += 8
    elif mode == "spot":
        risk_pts += 3
        notes.append("no stop below the range — decide now what a range break means")
    if review:
        risk_pts += 4
    else:
        notes.append("no review plan — grids need a scheduled range check")
    if 0 < duration <= 60:
        risk_pts += 3
    else:
        notes.append("open-ended or very long duration without a hard review date")

    total = round(range_pts + size_pts + fee_pts + risk_pts)
    if blockers:
        total = min(total, 20)
        verdict = "DO NOT START"
    elif total >= 80:
        verdict = "START"
    elif total >= 50:
        verdict = "ADJUST FIRST"
    else:
        verdict = "DO NOT START"

    return {
        "pair": pair,
        "mode": mode,
        "verdict": verdict,
        "score": total,
        "components": {
            "range_and_spacing": round(range_pts),
            "capital_and_sizing": round(size_pts),
            "fees_and_edge": round(fee_pts),
            "risk_controls": round(risk_pts),
        },
        "range_width_pct": round(range_width_pct, 2),
        "width_in_daily_moves": round(width_in_daily_moves, 2),
        "grid_spacing_pct": round(spacing_pct, 4),
        "round_trip_cost_pct": round(round_trip_cost_pct, 4),
        "net_spacing_pct": round(net_spacing_pct, 4),
        "capital_per_grid_usd": round(capital_per_grid, 2),
        "net_profit_per_grid_usd": round(net_profit_per_grid_usd, 4),
        "portfolio_share_pct": round(portfolio_share_pct, 2),
        "position_in_range_pct": round(position_in_range_pct, 2),
        "hard_blockers": blockers,
        "notes": notes,
    }


def main(argv):
    if len(argv) != 2:
        print("usage: python3 scripts/check.py <snapshot.json>", file=sys.stderr)
        return 2
    try:
        report = score(load(argv[1]))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
