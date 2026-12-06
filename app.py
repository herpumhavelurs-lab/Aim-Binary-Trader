import streamlit as st
from deriv_oauth import render_deriv_connection
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="AIM Binary Trader", page_icon="📈", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.3rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {min-width: 260px;}
.metric-card {padding: 12px; border: 1px solid rgba(128,128,128,.25); border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.title("📈 AIM Binary Trader")
st.caption("V3 integration foundation • Paper trading remains separate • Not financial advice")

# OAuth callback is handled before rendering the main interface.
render_deriv_connection()

with st.sidebar:
    st.header("Navigation")
    page = st.radio("Go to", ["Dashboard", "Trading Signals", "Indicators", "Paper Trading", "Trade Journal", "Data & Settings"])
    st.divider()
    st.subheader("Market setup")
    market = st.selectbox("Market / Instrument", ["Volatility 10 Index (demo)", "Volatility 25 Index (demo)", "Volatility 50 Index (demo)", "Volatility 75 Index (demo)", "Volatility 100 Index (demo)", "EUR/USD (demo)", "GBP/USD (demo)", "BTC/USD (demo)"])
    timeframe = st.selectbox("Timeframe", ["1 minute", "5 minutes", "15 minutes", "30 minutes", "1 hour", "4 hours"])
    st.info("Market prices remain simulated until the live market-data feed is implemented and verified. Deriv account authorization is a separate step.")

seed = abs(hash((market, timeframe))) % (2**32)
rng = np.random.default_rng(seed)
periods = 240
start = 100 + rng.uniform(-10, 10)
steps = rng.normal(0, 0.28, periods)
close = start + np.cumsum(steps)
open_ = np.r_[close[0], close[:-1]]
high = np.maximum(open_, close) + rng.uniform(0.02, 0.25, periods)
low = np.minimum(open_, close) - rng.uniform(0.02, 0.25, periods)
dates = pd.date_range(end=pd.Timestamp.now(), periods=periods, freq="min")
df = pd.DataFrame({"time": dates, "open": open_, "high": high, "low": low, "close": close})

def enrich(data):
    x = data.copy()
    x["ema9"] = x["close"].ewm(span=9, adjust=False).mean()
    x["ema21"] = x["close"].ewm(span=21, adjust=False).mean()
    x["ema50"] = x["close"].ewm(span=50, adjust=False).mean()
    delta = x["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    x["rsi"] = (100 - (100 / (1 + rs))).fillna(50)
    fast = x["close"].ewm(span=12, adjust=False).mean()
    slow = x["close"].ewm(span=26, adjust=False).mean()
    x["macd"] = fast - slow
    x["macd_signal"] = x["macd"].ewm(span=9, adjust=False).mean()
    mid = x["close"].rolling(20).mean()
    std = x["close"].rolling(20).std()
    x["bb_upper"] = mid + 2 * std
    x["bb_lower"] = mid - 2 * std
    return x

uploaded = None
if page == "Data & Settings":
    st.subheader("Upload candle data")
    st.write("Upload a CSV with columns: `time, open, high, low, close`. This replaces the generated demo candles for this session.")
    uploaded = st.file_uploader("Choose candle CSV", type=["csv"])
    if uploaded is not None:
        try:
            candidate = pd.read_csv(uploaded)
            required = {"open", "high", "low", "close"}
            if required.issubset(set(candidate.columns)):
                if "time" not in candidate.columns:
                    candidate["time"] = range(len(candidate))
                df = candidate[["time", "open", "high", "low", "close"]].copy()
                for col in ["open", "high", "low", "close"]:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
                df = df.dropna().reset_index(drop=True)
                st.success(f"Loaded {len(df)} candles for this session.")
            else:
                st.error("CSV is missing one or more required columns: open, high, low, close.")
        except Exception as exc:
            st.error(f"Could not read CSV: {exc}")

data = enrich(df)
latest = data.iloc[-1]
trend_up = latest["ema9"] > latest["ema21"] > latest["ema50"]
trend_down = latest["ema9"] < latest["ema21"] < latest["ema50"]
macd_up = latest["macd"] > latest["macd_signal"]
if trend_up and macd_up and latest["rsi"] < 70:
    signal = "UP"
    explanation = "Short, medium and longer EMAs are aligned upward and MACD is positive versus its signal line."
elif trend_down and not macd_up and latest["rsi"] > 30:
    signal = "DOWN"
    explanation = "Short, medium and longer EMAs are aligned downward and MACD is below its signal line."
else:
    signal = "WAIT"
    explanation = "The selected rule set does not show enough agreement between trend and momentum indicators."

def chart():
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=data["time"], open=data["open"], high=data["high"], low=data["low"], close=data["close"], name="Candles"))
    fig.add_trace(go.Scatter(x=data["time"], y=data["ema9"], name="EMA 9", line=dict(width=1)))
    fig.add_trace(go.Scatter(x=data["time"], y=data["ema21"], name="EMA 21", line=dict(width=1)))
    fig.add_trace(go.Scatter(x=data["time"], y=data["ema50"], name="EMA 50", line=dict(width=1)))
    fig.update_layout(height=430, xaxis_rangeslider_visible=False, margin=dict(l=10,r=10,t=25,b=10), legend=dict(orientation="h"))
    return fig

if page == "Dashboard":
    st.subheader("Market overview")
    st.warning("MARKET DATA: this dashboard still uses generated sample candles. Deriv OAuth connection does not by itself make prices live.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Selected market", market.replace(" (demo)", ""))
    c2.metric("Latest demo price", f"{latest['close']:.4f}")
    c3.metric("RSI (14)", f"{latest['rsi']:.1f}")
    c4.metric("Rule-based signal", signal)
    st.plotly_chart(chart(), use_container_width=True)
    st.markdown("**How to read this:** UP and DOWN are rule-based observations, not predictions or guarantees. WAIT means the indicators do not agree.")
    st.caption(f"Selected timeframe: {timeframe}. The demo generator currently creates sample candles; it does not resample data into the selected timeframe.")

elif page == "Trading Signals":
    st.subheader("Trading signal")
    st.warning("Signals below are calculated from simulated candles unless you upload your own CSV.")
    st.metric("Current rule-based signal", signal)
    st.write(explanation)
    st.write(f"RSI: **{latest['rsi']:.1f}** · EMA 9: **{latest['ema9']:.4f}** · EMA 21: **{latest['ema21']:.4f}** · EMA 50: **{latest['ema50']:.4f}**")
    st.info("This is an educational indicator combination. It does not estimate a reliable probability of winning and should not be used as a standalone trade instruction.")

elif page == "Indicators":
    st.subheader("Technical indicators")
    a, b, c = st.columns(3)
    a.metric("RSI (14)", f"{latest['rsi']:.1f}", "Above 70: high; below 30: low")
    b.metric("MACD", f"{latest['macd']:.4f}")
    c.metric("MACD signal", f"{latest['macd_signal']:.4f}")
    st.plotly_chart(chart(), use_container_width=True)
    st.write("**EMA:** compares short and longer trend averages. **RSI:** measures recent momentum. **MACD:** compares moving averages. **Bollinger Bands:** show a rolling average and volatility envelope.")
    st.dataframe(data[["time","close","rsi","ema9","ema21","ema50","macd","macd_signal","bb_upper","bb_lower"]].tail(15), use_container_width=True)

elif page == "Paper Trading":
    st.subheader("Paper trading simulator")
    st.info("Paper trading only. No real orders are sent. Deriv authorization, when connected, does not automatically enable order execution.")
    if "paper_balance" not in st.session_state:
        st.session_state.paper_balance = 1000.0
        st.session_state.journal = []
    st.metric("Demo balance", f"${st.session_state.paper_balance:,.2f}")
    stake = st.number_input("Practice stake (demo units)", min_value=1.0, max_value=1000.0, value=10.0, step=1.0)
    direction = st.radio("Practice direction", ["UP", "DOWN"], horizontal=True)
    expiry = st.selectbox("Practice duration", ["1 candle", "2 candles", "3 candles"])
    st.caption("This simple practice action records your selection only. It does not simulate broker payout or settlement.")
    if st.button("Record practice selection", type="primary"):
        st.session_state.journal.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "market": market, "timeframe": timeframe, "direction": direction, "stake": stake, "duration": expiry, "reference_price": float(latest["close"]), "status": "OPEN — practice only"})
        st.success("Practice selection recorded in your journal.")
    if st.button("Reset demo balance and journal"):
        st.session_state.paper_balance = 1000.0
        st.session_state.journal = []
        st.success("Demo journal reset.")

elif page == "Trade Journal":
    st.subheader("Trade journal")
    if "journal" not in st.session_state or not st.session_state.journal:
        st.info("No practice selections recorded yet. Visit Paper Trading to add one.")
    else:
        st.dataframe(pd.DataFrame(st.session_state.journal), use_container_width=True)
        csv = pd.DataFrame(st.session_state.journal).to_csv(index=False).encode("utf-8")
        st.download_button("Download journal CSV", csv, "aim_binary_trader_journal.csv", "text/csv")

elif page == "Data & Settings":
    st.subheader("Data and safety settings")
    st.write(f"**Market:** {market}")
    st.write(f"**Selected timeframe:** {timeframe}")
    st.write("**Data source:** simulated sample candles by default; uploaded CSV if supplied.")
    st.markdown("**Deriv authorization:** see the Deriv connection panel above.  \n**Live market data:** not yet enabled.  \n**Broker order execution:** disabled in this V3 foundation.")
    st.write("**Automatic execution:** disabled.")
    st.write("Never enter broker passwords, API tokens, or payment details into this app.")
