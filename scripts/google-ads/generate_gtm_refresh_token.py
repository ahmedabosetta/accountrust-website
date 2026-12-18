"""
Interactive OAuth helper for Google Tag Manager API scopes.

Reuses the same Desktop OAuth client as Google Ads (.env.google-ads).
Writes GOOGLE_GTM_REFRESH_TOKEN into .env.gtm (gitignored via .env*).

Starts the local callback server first (via run_local_server), then opens
Microsoft Edge only. Never use Chrome or Cursor browser.

Usage:
  python generate_gtm_refresh_token.py
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import webbrowser
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/tagmanager.readonly",
    "https://www.googleapis.com/auth/tagmanager.edit.containers",
    "https://www.googleapis.com/auth/tagmanager.edit.containerversions",
    "https://www.googleapis.com/auth/tagmanager.publish",
]
WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
# Fixed port so retries are predictable; avoid 8080 (often taken on this machine).
OAUTH_PORT = 8765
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


def find_edge() -> Path:
    for edge in EDGE_CANDIDATES:
        if edge.is_file():
            return edge
    raise FileNotFoundError("Microsoft Edge (msedge.exe) not found.")


def force_edge_browser(edge: Path) -> None:
    webbrowser.register(
        "edge",
        None,
        webbrowser.BackgroundBrowser(str(edge)),
        preferred=True,
    )
    os.environ["BROWSER"] = str(edge)


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def main() -> None:
    edge = find_edge()
    force_edge_browser(edge)
    print(f"Using Edge for OAuth: {edge}")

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

    if not port_free(OAUTH_PORT):
        print(
            f"Port {OAUTH_PORT} is already in use. Kill the process listening on it "
            "and re-run this script.",
            file=sys.stderr,
        )
        sys.exit(3)

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost", f"http://localhost:{OAUTH_PORT}/"],
        }
    }
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)

    print()
    print("=" * 60)
    print(f"LISTENING will be http://localhost:{OAUTH_PORT}/")
    print("When Edge opens:")
    print("  1) Sign in as ahmedabose6a@gmail.com (same account as before)")
    print("  2) Click Allow (adds container-version / publish scope)")
    print("Keep this process alive until Success is printed.")
    print("If you see ERR_CONNECTION_REFUSED, the server died — re-run.")
    print("=" * 60)
    print()
    sys.stdout.flush()

    # Also force-launch Edge if webbrowser.open is ignored by the environment.
    # run_local_server binds first, then calls webbrowser.open — we wrap that.
    _orig_open = webbrowser.open

    def _open_edge_only(url: str, new: int = 0, autoraise: bool = True) -> bool:
        print(f"Opening Microsoft Edge for OAuth callback on port {OAUTH_PORT}…")
        sys.stdout.flush()
        try:
            subprocess.Popen(
                [str(edge), "--new-window", url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except OSError:
            return _orig_open(url, new=new, autoraise=autoraise)

    webbrowser.open = _open_edge_only  # type: ignore[method-assign]

    print(f"LISTENING on port {OAUTH_PORT} — waiting for Google redirect…")
    sys.stdout.flush()

    creds = flow.run_local_server(
        host="localhost",
        port=OAUTH_PORT,
        prompt="consent",
        access_type="offline",
        open_browser=True,
        authorization_prompt_message=(
            "Please visit this URL in Edge to authorize "
            "(server is already listening):\n{url}\n"
        ),
        success_message="Authentication flow has completed. You may close this tab.",
    )

    if not creds.refresh_token:
        print(
            "No refresh_token returned. Revoke prior access at "
            "https://myaccount.google.com/permissions and retry with prompt=consent.",
            file=sys.stderr,
        )
        sys.exit(1)

    env_gtm = WORKSPACE_ROOT / ".env.gtm"
    lines = [
        "# AccounTrust GTM API — DO NOT COMMIT",
        f"GOOGLE_ADS_CLIENT_ID={client_id}",
        f"GOOGLE_ADS_CLIENT_SECRET={client_secret}",
        f"GOOGLE_GTM_REFRESH_TOKEN={creds.refresh_token}",
        "GOOGLE_GTM_CONTAINER_PUBLIC_ID=GTM-NKKTVPJ8",
        "",
    ]
    env_gtm.write_text("\n".join(lines), encoding="utf-8")
    print("authentication flow has completed")
    print(f"\nSuccess. Wrote refresh token to {env_gtm} (gitignored).")
    print("Next: python scripts/google-ads/setup_gtm_conversions.py")


if __name__ == "__main__":
    main()
