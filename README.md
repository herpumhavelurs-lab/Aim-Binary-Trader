# AIM Binary Trader V2

A beginner-friendly Streamlit interface for educational technical-analysis practice.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Important limitations
- Default candles are generated demo data, not live market prices.
- The timeframe selector is currently a label only; candles are not resampled.
- CSV upload accepts `time, open, high, low, close` columns.
- Signals are simple rule-based observations, not probabilities or guarantees.
- Paper trading records practice selections only; it does not model broker payouts or settlement.
- No broker API, real-money order placement, or automatic execution is included.
