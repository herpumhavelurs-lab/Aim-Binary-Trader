# AIM Binary Trader V3 — Deriv OAuth foundation

This update preserves the V2 educational dashboard and adds a Deriv OAuth 2.0
Authorization Code + PKCE connection panel. It does **not** enable live orders.

## Configure Streamlit Community Cloud

In the deployed app, open **Manage app → Settings → Secrets** and add:

```toml
DERIV_CLIENT_ID = "YOUR_DERIV_APP_ID"
DERIV_REDIRECT_URI = "https://aim-binary-trader-h2bvwswyzwfzigryomytox.streamlit.app/"
```

The redirect URI must exactly match the URL registered in the Deriv developer
application, including the trailing slash if present.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Current V3 scope

- Preserves the existing dashboard, indicators, rule-based signals, CSV upload,
  paper journal, and CSV journal export.
- Adds OAuth 2.0 Authorization Code + PKCE with state verification.
- Exchanges the one-time authorization code on the Python server.
- Keeps the access token in the active Streamlit session only; it is not written
  to files or displayed.
- Requests only the `trade` scope selected for the registered Deriv app.
- Does not yet connect live candle data or submit orders. Paper trading remains
  simulated and real-money execution is not implemented.

## Security notes

Never commit Streamlit secrets, access tokens, or client secrets to GitHub.
The app ID is a public client identifier; the access token is private. OAuth
access tokens expire, and Deriv does not issue refresh tokens for this flow, so
a new authorization flow is required after expiry.
