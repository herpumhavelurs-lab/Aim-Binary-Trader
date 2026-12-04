def settle_paper_trade(data, direction, expiry_candles, stake, net_payout):
    """Settle a hypothetical fixed-expiry trade using subsequent rows in the dataset."""
    if len(data) <= expiry_candles:
        return None
    entry_row = data.iloc[-expiry_candles-1]
    exit_row = data.iloc[-1]
    entry = float(entry_row["close"])
    exit_price = float(exit_row["close"])
    is_up = exit_price > entry
    won = is_up if direction.startswith("UP") else (exit_price < entry)
    pnl = float(stake) * float(net_payout) if won else -float(stake)
    return {
        "entry_time": entry_row["timestamp"],
        "entry": entry,
        "exit": exit_price,
        "outcome": "WIN" if won else "LOSS",
        "net_pnl": pnl
    }
