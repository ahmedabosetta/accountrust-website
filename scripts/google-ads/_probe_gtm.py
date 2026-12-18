"""Probe GTM accounts/containers for GTM-NKKTVPJ8."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ID = "GTM-NKKTVPJ8"
SCOPES = [
    "https://www.googleapis.com/auth/tagmanager.readonly",
    "https://www.googleapis.com/auth/tagmanager.edit.containers",
    "https://www.googleapis.com/auth/tagmanager.publish",
]


def main() -> None:
    load_dotenv(WORKSPACE_ROOT / ".env.gtm", override=True)
    load_dotenv(WORKSPACE_ROOT / ".env.google-ads", override=False)
    creds = Credentials(
        token=None,
        refresh_token=os.environ["GOOGLE_GTM_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["GOOGLE_ADS_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_ADS_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    creds.refresh(Request())
    svc = build("tagmanager", "v2", credentials=creds, cache_discovery=False)
    accounts = svc.accounts().list().execute()
    print("ACCOUNTS:", accounts)
    for acc in accounts.get("account", []):
        aid = acc["accountId"]
        containers = (
            svc.accounts().containers().list(parent=f"accounts/{aid}").execute()
        )
        for c in containers.get("container", []):
            mark = " <<<" if c.get("publicId") == PUBLIC_ID else ""
            print(
                f"  container {c.get('publicId')} id={c.get('containerId')} "
                f"name={c.get('name')} path={c.get('path')}{mark}"
            )
            if c.get("publicId") == PUBLIC_ID:
                workspaces = (
                    svc.accounts()
                    .containers()
                    .workspaces()
                    .list(parent=c["path"])
                    .execute()
                )
                for w in workspaces.get("workspace", []):
                    print(
                        f"    workspace id={w.get('workspaceId')} "
                        f"name={w.get('name')} path={w.get('path')}"
                    )


if __name__ == "__main__":
    main()
