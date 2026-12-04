# AIM Binary Trader V1

A responsive Python dashboard for technical analysis and **paper trading only**.

## Features
- Rise/Fall and Higher/Lower contract labels
- Multiple analysis timeframe selections
- RSI, EMA 9/21/50, MACD, Bollinger Bands and ATR
- Rule-based UP / DOWN / WAIT signal
- CSV candle upload
- Artificial demo candles clearly labelled as simulated
- Fixed-expiry paper-trade simulator and downloadable journal

## Requirements
- Python 3.10 or newer
- Internet connection for installing packages

## Install on your laptop

1. Extract the ZIP file.
2. Open the extracted `aim_binary_trader_v1` folder in VS Code.
3. Open the VS Code terminal.
4. Create a virtual environment:

   Windows:
   ```bash
   python -m venv .venv
   .venv\\Scripts\\activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

5. Install packages:
   ```bash
   pip install -r requirements.txt
   ```

6. Start the dashboard:
   ```bash
   streamlit run app.py
   ```

7. Streamlit will show a local URL. Open it in your laptop browser. To use your phone on the same Wi-Fi, run:
   ```bash
   streamlit run app.py --server.address 0.0.0.0
   ```
   Then open the Network URL shown by Streamlit on your phone.

## CSV format

Use columns:
`timestamp,open,high,low,close`

Rows should be chronological, oldest first.

## Important
This is not connected to Deriv or any broker. It does not fetch live prices, submit orders, or access accounts. Generated candles are artificial. The confidence score is a heuristic score, not a probability. This is an educational prototype, not financial advice or a promise of profitability.

A separate integration phase would require verifying the platform's current API, account permissions, local legal availability, demo access, and safety controls. Never place API tokens in source code or share them in chat.
