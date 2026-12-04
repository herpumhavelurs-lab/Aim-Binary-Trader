import numpy as np
import pandas as pd

def make_demo_candles(n=350, seed=17):
    """Generate artificial OHLC candles for UI demonstration only."""
    rng = np.random.default_rng(seed)
    drift = rng.normal(0.00008, 0.0018, n)
    close = 100 * np.exp(np.cumsum(drift))
    open_ = np.r_[close[0], close[:-1]]
    spread = np.abs(rng.normal(0.001, 0.0005, n))
    high = np.maximum(open_, close) * (1 + spread)
    low = np.minimum(open_, close) * (1 - spread)
    return pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=n, freq="min"),
        "open": open_, "high": high, "low": low, "close": close
    })

def add_indicators(frame):
    df = frame.copy()
    for col in ["open", "high", "low", "close"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
    if "timestamp" not in df:
        df["timestamp"] = np.arange(len(df))
    df["ema9"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["ema50"] = df["close"].ewm(span=50, adjust=False).mean()
    delta = df["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    df["rsi"] = df["rsi"].fillna(50)
    fast = df["close"].ewm(span=12, adjust=False).mean()
    slow = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = fast - slow
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    mid = df["close"].rolling(20).mean()
    std = df["close"].rolling(20).std()
    df["bb_upper"] = mid + 2 * std
    df["bb_lower"] = mid - 2 * std
    width = (df["bb_upper"] - df["bb_lower"]).replace(0, np.nan)
    df["bb_position"] = ((df["close"] - df["bb_lower"]) / width).clip(-1, 2)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    return df

def generate_signal(df):
    row = df.iloc[-1]
    score = 0
    reasons = []
    if row["ema9"] > row["ema21"] > row["ema50"]:
        score += 2; reasons.append("EMA alignment is bullish")
    elif row["ema9"] < row["ema21"] < row["ema50"]:
        score -= 2; reasons.append("EMA alignment is bearish")
    else:
        reasons.append("EMA trend is mixed")
    if row["macd"] > row["macd_signal"]:
        score += 1; reasons.append("MACD is above its signal line")
    else:
        score -= 1; reasons.append("MACD is below its signal line")
    if 50 < row["rsi"] < 70:
        score += 1; reasons.append("RSI supports upward momentum")
    elif 30 < row["rsi"] < 50:
        score -= 1; reasons.append("RSI supports downward momentum")
    else:
        reasons.append("RSI is at an extreme or neutral")
    if row["close"] > row["ema21"]:
        score += 1
    elif row["close"] < row["ema21"]:
        score -= 1
    if score >= 3:
        direction, trend = "UP / CALL", "Bullish"
    elif score <= -3:
        direction, trend = "DOWN / PUT", "Bearish"
    else:
        direction, trend = "WAIT", "Mixed"
    confidence = min(90, 50 + abs(score) * 8)
    return {"score": int(score), "direction": direction, "trend": trend,
            "confidence": int(confidence), "reasons": reasons}
