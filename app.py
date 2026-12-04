import streamlit as st
import pandas as pd
import numpy as np
from engine import add_indicators, generate_signal, make_demo_candles
from simulator import settle_paper_trade

st.set_page_config(page_title="AIM Binary Trader", page_icon="📈", layout="wide")
st.title("AIM Binary Trader")
st.caption("V1 • Analysis and paper-trading environment • No real-money execution")

if "journal" not in st.session_state:
    st.session_state.journal = []

with st.sidebar:
    st.header("Market setup")
    contract = st.selectbox("Contract type", ["Rise / Fall", "Higher / Lower"])
    timeframe = st.selectbox("Analysis timeframe", ["1 minute", "5 minutes", "15 minutes", "1 hour"])
    expiry = st.selectbox("Paper-trade duration", [1, 2, 3, 5, 10], index=2,
                          format_func=lambda x: f"{x} candle(s)")
    st.divider()
    st.subheader("Paper-trade settings")
    stake = st.number_input("Simulated stake", min_value=1.0, value=10.0, step=1.0)
    payout = st.slider("Assumed net payout on a win", 10, 95, 80) / 100
    st.caption("Payout is an editable simulation assumption, not a live platform quote.")
    st.divider()
    st.subheader("Price data")
    uploaded = st.file_uploader("Upload CSV (timestamp, open, high, low, close)", type=["csv"])
    demo_mode = st.toggle("Use generated demo data", value=uploaded is None)

if uploaded is not None and not demo_mode:
    try:
        candles = pd.read_csv(uploaded)
        candles.columns = [c.strip().lower() for c in candles.columns]
        required = {"open", "high", "low", "close"}
        if not required.issubset(candles.columns):
            st.error("CSV must contain open, high, low and close columns.")
            st.stop()
        if "timestamp" not in candles.columns:
            candles["timestamp"] = np.arange(len(candles))
        candles = candles.tail(500).reset_index(drop=True)
        data_label = "Uploaded CSV"
    except Exception as exc:
        st.error(f"Could not read CSV: {exc}")
        st.stop()
else:
    candles = make_demo_candles(350, seed=17)
    data_label = "Generated demo data (not live market prices)"

if len(candles) < 60:
    st.warning("Please provide at least 60 candles for a more meaningful indicator reading.")
    st.stop()

data = add_indicators(candles)
signal = generate_signal(data)
latest = data.iloc[-1]

st.info(f"Data source: **{data_label}**. This version does not connect to Deriv or place trades.")
a, b, c, d = st.columns(4)
a.metric("Latest close", f"{latest['close']:.5f}")
b.metric("RSI (14)", f"{latest['rsi']:.1f}" if pd.notna(latest["rsi"]) else "—")
c.metric("EMA trend", signal["trend"])
d.metric("Signal", signal["direction"])

st.subheader("Market analysis")
left, right = st.columns([2, 1])
with left:
    st.line_chart(data.set_index("timestamp")[["close", "ema9", "ema21", "ema50"]].tail(150))
with right:
    st.metric("Signal strength", f"{signal['score']:+d} / 5")
    st.metric("Model confidence", f"{signal['confidence']}%")
    st.write("**Reasons**")
    for reason in signal["reasons"]:
        st.write(f"• {reason}")
    st.caption("Confidence is a rule-based score, not a probability of winning.")

st.subheader("Indicator readings")
ind_cols = st.columns(4)
ind_cols[0].metric("MACD", f"{latest['macd']:.5f}")
ind_cols[1].metric("Signal line", f"{latest['macd_signal']:.5f}")
ind_cols[2].metric("Bollinger position", f"{latest['bb_position']:.2f}")
ind_cols[3].metric("ATR (14)", f"{latest['atr']:.5f}")

st.subheader("Paper-trade simulator")
st.write(f"Contract: **{contract}** · Analysis timeframe: **{timeframe}** · Expiry: **{expiry} candle(s)**")
direction = st.radio("Simulated position", ["UP / CALL", "DOWN / PUT"], horizontal=True)
if st.button("Simulate this trade", type="primary"):
    result = settle_paper_trade(data, direction, expiry, stake, payout)
    if result is None:
        st.error("Not enough future candles to settle this simulated trade. Upload more data or use demo data.")
    else:
        st.session_state.journal.insert(0, {
            "time": str(result["entry_time"]),
            "contract": contract,
            "timeframe": timeframe,
            "direction": direction,
            "entry": result["entry"],
            "exit": result["exit"],
            "expiry_candles": expiry,
            "outcome": result["outcome"],
            "net_pnl": result["net_pnl"]
        })
        st.success(f"Paper result: {result['outcome']} · Simulated net P/L: {result['net_pnl']:+.2f}")

st.subheader("Paper-trade journal")
if st.session_state.journal:
    journal = pd.DataFrame(st.session_state.journal)
    st.dataframe(journal, use_container_width=True, hide_index=True)
    wins = int((journal["outcome"] == "WIN").sum())
    total = len(journal)
    x, y, z = st.columns(3)
    x.metric("Paper trades", total)
    y.metric("Wins", wins)
    z.metric("Win rate", f"{wins/total*100:.1f}%")
    st.metric("Cumulative simulated P/L", f"{journal['net_pnl'].sum():+.2f}")
    st.download_button("Download journal CSV", journal.to_csv(index=False), "aim_paper_journal.csv", "text/csv")
else:
    st.caption("No simulated trades yet.")

with st.expander("Important limitations and next steps"):
    st.markdown("""
    - Generated demo candles are artificial and must not be mistaken for live prices.
    - CSV backtests are educational; they do not model slippage, changing payouts, outages or platform execution.
    - Rule-based confidence is not a win probability and does not guarantee results.
    - Real-money order execution is intentionally absent from V1.
    - Before any platform integration, verify the account's legal entity, local availability, API permissions and demo environment.
    """)
