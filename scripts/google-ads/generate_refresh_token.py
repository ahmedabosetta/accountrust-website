"""
Interactive OAuth helper: opens Google consent and prints a refresh token.

Prerequisites in .env.google-ads (or env):
  GOOGLE_ADS_CLIENT_ID
  GOOGLE_ADS_CLIENT_SECRET

Usage:
  python generate_refresh_token.py

Then paste GOOGLE_ADS_REFRESH_TOKEN into .env.google-ads (do not commit it).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/adwords"]
WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    for path in (WORKSPACE_ROOT / ".env.google-ads", Path(__file__).parent / ".env.google-ads"):
        if path.exists():
            load_dotenv(path, override=True)
            break

    client_id = os.getenv("GOOGLE_ADS_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_ADS_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        print(
            "Set GOOGLE_ADS_CLIENT_ID and GOOGLE_ADS_CLIENT_SECRET in "
            f"{WORKSPACE_ROOT / '.env.google-ads'} first.",
            file=sys.stderr,
        )
        sys.exit(2)

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    if not creds.refresh_token:
        print(
            "No refresh_token returned. Revoke prior access at "
            "https://myaccount.google.com/permissions and retry with prompt=consent.",
            file=sys.stderr,
        )
        sys.exit(1)

    print("\nSuccess. Add this line to .env.google-ads (keep private):\n")
    print(f"GOOGLE_ADS_REFRESH_TOKEN={creds.refresh_token}")
    print(
        "\nAlso ensure GOOGLE_ADS_DEVELOPER_TOKEN, GOOGLE_ADS_CUSTOMER_ID, "
        "and GOOGLE_ADS_LOGIN_CUSTOMER_ID (manager) are set, then run list_campaigns.py"
    )


if __name__ == "__main__":
    main()
