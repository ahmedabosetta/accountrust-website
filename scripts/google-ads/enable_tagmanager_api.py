"""
Enable tagmanager.googleapis.com on the OAuth Cloud project via Service Usage API.
Requires cloud-platform scope (separate one-time consent).
"""

from __future__ import annotations

import os
import sys
import webbrowser
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PROJECT_NUMBER = "1619353496"
API_NAME = "tagmanager.googleapis.com"
SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]
EDGE_CANDIDATES = [
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    / "Microsoft"
    / "Edge"
    / "Application"
    / "msedge.exe",
    Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    / "Microsoft"
    / "Edge"
    / "Application"
    / "msedge.exe",
]


def force_edge_browser() -> None:
    """Prefer Microsoft Edge for OAuth (not Cursor/Chrome embedded browser)."""
    for edge in EDGE_CANDIDATES:
        if edge.is_file():
            webbrowser.register(
                "edge",
                None,
                webbrowser.BackgroundBrowser(str(edge)),
                preferred=True,
            )
            os.environ["BROWSER"] = str(edge)
            print(f"Using Edge for OAuth: {edge}")
            return
    print("WARNING: Edge not found; webbrowser default may open.", file=sys.stderr)


def main() -> None:
    force_edge_browser()
    load_dotenv(WORKSPACE_ROOT / ".env.google-ads", override=True)
    client_id = os.environ["GOOGLE_ADS_CLIENT_ID"]
    client_secret = os.environ["GOOGLE_ADS_CLIENT_SECRET"]
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }
    print("Edge will open for Cloud Platform scope (to enable Tag Manager API).")
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    svc = build("serviceusage", "v1", credentials=creds, cache_discovery=False)
    name = f"projects/{PROJECT_NUMBER}/services/{API_NAME}"
    print(f"Enabling {name} ...")
    op = svc.services().enable(name=name, body={}).execute()
    print("Enable operation:", op)
    get = svc.services().get(name=name).execute()
    print("Service state:", get.get("state"), get.get("config", {}).get("name"))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
