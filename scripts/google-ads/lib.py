"""Shared Google Ads API client helpers. Secrets load from .env.google-ads only."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
ENV_CANDIDATES = [
    WORKSPACE_ROOT / ".env.google-ads",
    Path(__file__).resolve().parent / ".env.google-ads",
    Path.home() / "google-ads.yaml",
]


def load_env() -> Path | None:
    for path in ENV_CANDIDATES:
        if path.suffix == ".yaml":
            continue
        if path.exists():
            load_dotenv(path, override=True)
            return path
    # Still allow process env if already set
    return None


def require_credentials() -> dict[str, str]:
    load_env()
    required = {
        "developer_token": os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN", "").strip(),
        "client_id": os.getenv("GOOGLE_ADS_CLIENT_ID", "").strip(),
        "client_secret": os.getenv("GOOGLE_ADS_CLIENT_SECRET", "").strip(),
        "refresh_token": os.getenv("GOOGLE_ADS_REFRESH_TOKEN", "").strip(),
        "customer_id": os.getenv("GOOGLE_ADS_CUSTOMER_ID", "9092212786").replace("-", "").strip(),
    }
    missing = [k for k, v in required.items() if not v and k != "customer_id"]
    if missing:
        print("Missing Google Ads API credentials:", ", ".join(missing), file=sys.stderr)
        print(
            "Copy scripts/google-ads/.env.google-ads.example to "
            f"{WORKSPACE_ROOT / '.env.google-ads'} and fill values.",
            file=sys.stderr,
        )
        sys.exit(2)
    # Optional: omit when empty so the API client does not send login-customer-id.
    login_raw = os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "")
    login = login_raw.replace("-", "").strip()
    if login.lower() in {"", "none", "null", "0"}:
        login = ""
    required["login_customer_id"] = login
    return required


def get_client():
    """Return a GoogleAdsClient configured from env."""
    from google.ads.googleads.client import GoogleAdsClient

    creds = require_credentials()
    config = {
        "developer_token": creds["developer_token"],
        "client_id": creds["client_id"],
        "client_secret": creds["client_secret"],
        "refresh_token": creds["refresh_token"],
        "use_proto_plus": True,
    }
    # Only set when non-empty — empty string must NOT become a header value.
    if creds["login_customer_id"]:
        config["login_customer_id"] = creds["login_customer_id"]
    return GoogleAdsClient.load_from_dict(config), creds


def micros_from_cad(amount_cad: float) -> int:
    return int(round(amount_cad * 1_000_000))
