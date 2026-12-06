"""Deriv OAuth 2.0 Authorization Code + PKCE for Streamlit.

Tokens are kept only in Streamlit session state (not written to disk).
Configure DERIV_CLIENT_ID and DERIV_REDIRECT_URI in Streamlit secrets.
"""

import base64
import hashlib
import secrets
from urllib.parse import urlencode

import requests
import streamlit as st

AUTH_URL = "https://auth.deriv.com/oauth2/auth"
TOKEN_URL = "https://auth.deriv.com/oauth2/token"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _settings():
    try:
        client_id = str(st.secrets["DERIV_CLIENT_ID"]).strip()
        redirect_uri = str(st.secrets["DERIV_REDIRECT_URI"]).strip()
    except Exception:
        return None, None
    return client_id, redirect_uri


def render_deriv_connection():
    """Render a minimal OAuth panel and process the redirect callback."""
    st.sidebar.divider()
    st.sidebar.subheader("Deriv connection")
    client_id, redirect_uri = _settings()

    if not client_id or not redirect_uri:
        st.sidebar.warning(
            "Deriv OAuth is not configured. Add DERIV_CLIENT_ID and "
            "DERIV_REDIRECT_URI in Streamlit app Secrets."
        )
        return

    # Process OAuth callback. State and verifier were generated before redirect.
    params = st.query_params
    oauth_error = params.get("error")
    code = params.get("code")
    returned_state = params.get("state")

    if oauth_error:
        st.error(f"Deriv authorization was not completed: {oauth_error}")
        if params.get("error_description"):
            st.caption(str(params.get("error_description")))
        st.query_params.clear()
        return

    if code:
        expected_state = st.session_state.get("deriv_oauth_state")
        verifier = st.session_state.get("deriv_pkce_verifier")
        if not expected_state or not verifier or not secrets.compare_digest(
            str(returned_state or ""), str(expected_state)
        ):
            st.error(
                "OAuth state verification failed. For security, start the Deriv login again."
            )
            st.session_state.pop("deriv_oauth_state", None)
            st.session_state.pop("deriv_pkce_verifier", None)
            st.query_params.clear()
            return

        try:
            response = requests.post(
                TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "client_id": client_id,
                    "code": str(code),
                    "code_verifier": verifier,
                    "redirect_uri": redirect_uri,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=20,
            )
            response.raise_for_status()
            token_data = response.json()
            access_token = token_data.get("access_token")
            if not access_token:
                raise ValueError("Deriv did not return an access token.")
            # Keep token in this browser session only; never display or log it.
            st.session_state["deriv_access_token"] = access_token
            st.session_state["deriv_token_expires_in"] = token_data.get("expires_in")
            st.session_state["deriv_connected"] = True
            st.success("Deriv authorization completed. Token is held in this session only.")
        except requests.RequestException as exc:
            st.error(f"Deriv token exchange failed: {exc}")
        except (ValueError, TypeError) as exc:
            st.error(f"Could not complete Deriv authorization: {exc}")
        finally:
            st.session_state.pop("deriv_oauth_state", None)
            st.session_state.pop("deriv_pkce_verifier", None)
            # Remove one-time authorization code from the visible URL.
            st.query_params.clear()

    if st.session_state.get("deriv_connected") and st.session_state.get("deriv_access_token"):
        st.sidebar.success("Deriv account authorized")
        st.sidebar.caption("Trading execution is not enabled in this build.")
        if st.sidebar.button("Disconnect Deriv"):
            for key in ("deriv_access_token", "deriv_token_expires_in", "deriv_connected"):
                st.session_state.pop(key, None)
            st.rerun()
        return

    if st.sidebar.button("Connect Deriv", type="primary"):
        verifier = _b64url(secrets.token_bytes(48))
        challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
        state = secrets.token_urlsafe(32)
        st.session_state["deriv_pkce_verifier"] = verifier
        st.session_state["deriv_oauth_state"] = state
        query = urlencode(
            {
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "scope": "trade",
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
        st.link_button("Continue to Deriv authorization", f"{AUTH_URL}?{query}")
