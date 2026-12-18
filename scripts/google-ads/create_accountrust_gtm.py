"""
Create AccounTrust GTM web container (if GTM-NKKTVPJ8 is not owned),
add Conversion Linker + Ads conversion tags, publish, update .env.gtm.

Uses existing .env.gtm refresh token — no new OAuth.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Reuse helpers from setup_gtm_conversions
sys.path.insert(0, str(Path(__file__).resolve().parent))
from setup_gtm_conversions import (  # noqa: E402
    CONVERSION_ID,
    LINKER_NAME,
    SCOPES,
    SPECS,
    VERSION_NAME,
    WORKSPACE_ROOT,
    ensure_ads_tag,
    ensure_all_pages_trigger,
    ensure_conversion_linker,
    ensure_custom_event_trigger,
    load_creds,
    publish,
)

TARGET_OLD = "GTM-NKKTVPJ8"
# Created in the first run when NKKTVPJ8 was not owned
KNOWN_NEW = "GTM-THSDDCQN"
ACCOUNT_NAME = "AccounTrust"
CONTAINER_NAME = "AccounTrust"
DOMAIN = "accountrustsvcs.com"


def list_all(svc) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for acc in svc.accounts().list().execute().get("account", []) or []:
        aid = acc["accountId"]
        for c in (
            svc.accounts().containers().list(parent=f"accounts/{aid}").execute().get(
                "container", []
            )
            or []
        ):
            rows.append(
                {
                    "account": acc.get("name", ""),
                    "accountId": aid,
                    "publicId": c.get("publicId", ""),
                    "name": c.get("name", ""),
                    "path": c.get("path", ""),
                    "containerId": c.get("containerId", ""),
                }
            )
    return rows


def default_workspace_path(svc, container_path: str) -> str:
    workspaces = (
        svc.accounts()
        .containers()
        .workspaces()
        .list(parent=container_path)
        .execute()
        .get("workspace", [])
    )
    ws = next(
        (w for w in workspaces if w.get("name") == "Default Workspace"),
        workspaces[0] if workspaces else None,
    )
    if not ws:
        raise RuntimeError(f"No workspace for {container_path}")
    return ws["path"]


def ensure_account(svc) -> str:
    """
    Return accountId to host the AccounTrust container.

    Tag Manager API v2 cannot create accounts (list/get/update only), so we
    place the new web container under an existing owned account. Prefer an
    account already named AccounTrust, else 'Untitled tag', else the first.
    """
    accounts = svc.accounts().list().execute().get("account", []) or []
    if not accounts:
        raise RuntimeError("No GTM accounts visible for this Google user")

    for acc in accounts:
        if (acc.get("name") or "").strip().lower() == ACCOUNT_NAME.lower():
            print(f"Using existing GTM account: {acc.get('name')} ({acc['accountId']})")
            return acc["accountId"]

    for preferred in ("Untitled tag", "Untitled"):
        for acc in accounts:
            if (acc.get("name") or "") == preferred:
                print(
                    f"GTM API cannot create accounts — placing AccounTrust container "
                    f"under account {acc.get('name')} ({acc['accountId']})"
                )
                return acc["accountId"]

    acc = accounts[0]
    print(
        f"GTM API cannot create accounts — placing AccounTrust container "
        f"under account {acc.get('name')} ({acc['accountId']})"
    )
    return acc["accountId"]


def find_existing_accountrust_container(rows: list[dict[str, str]]) -> dict[str, str] | None:
    for r in rows:
        if r["publicId"] == TARGET_OLD:
            return r
        name = (r["name"] or "").lower()
        if "accountrust" in name or DOMAIN in name or f"www.{DOMAIN}" in name:
            return r
    return None


def create_web_container(svc, account_id: str) -> dict[str, Any]:
    body = {
        "name": CONTAINER_NAME,
        "usageContext": ["web"],
        "domainName": [DOMAIN, f"www.{DOMAIN}"],
    }
    created = (
        svc.accounts()
        .containers()
        .create(parent=f"accounts/{account_id}", body=body)
        .execute()
    )
    print(
        f"Created web container: publicId={created.get('publicId')} "
        f"name={created.get('name')} path={created.get('path')}"
    )
    return created


def write_env_gtm(public_id: str) -> None:
    load_dotenv(WORKSPACE_ROOT / ".env.gtm", override=True)
    load_dotenv(WORKSPACE_ROOT / ".env.google-ads", override=False)
    client_id = os.getenv("GOOGLE_ADS_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_ADS_CLIENT_SECRET", "").strip()
    token = os.getenv("GOOGLE_GTM_REFRESH_TOKEN", "").strip()
    lines = [
        "# AccounTrust GTM API — DO NOT COMMIT",
        f"GOOGLE_ADS_CLIENT_ID={client_id}",
        f"GOOGLE_ADS_CLIENT_SECRET={client_secret}",
        f"GOOGLE_GTM_REFRESH_TOKEN={token}",
        f"GOOGLE_GTM_CONTAINER_PUBLIC_ID={public_id}",
        "",
    ]
    (WORKSPACE_ROOT / ".env.gtm").write_text("\n".join(lines), encoding="utf-8")
    print(f"Updated .env.gtm → GOOGLE_GTM_CONTAINER_PUBLIC_ID={public_id}")


def update_site_gtm_id(public_id: str) -> None:
    gtm_ts = WORKSPACE_ROOT / "src" / "lib" / "gtm.ts"
    text = gtm_ts.read_text(encoding="utf-8")
    old = 'export const GTM_ID = "GTM-NKKTVPJ8";'
    new = f'export const GTM_ID = "{public_id}";'
    if old not in text and public_id in text:
        print(f"src/lib/gtm.ts already has {public_id}")
        return
    if old not in text:
        # Replace whatever GTM_ID is set to
        import re

        updated, n = re.subn(
            r'export const GTM_ID = "[^"]+";',
            new,
            text,
            count=1,
        )
        if n != 1:
            raise RuntimeError(f"Could not update GTM_ID in {gtm_ts}")
        gtm_ts.write_text(updated, encoding="utf-8")
    else:
        gtm_ts.write_text(text.replace(old, new), encoding="utf-8")
    print(f"Updated src/lib/gtm.ts → {public_id}")


def setup_and_publish(svc, workspace_path: str) -> dict[str, Any]:
    print(f"Using workspace: {workspace_path}")
    all_pages_id = ensure_all_pages_trigger(svc, workspace_path)
    ensure_conversion_linker(svc, workspace_path, all_pages_id)
    for spec in SPECS:
        trigger_id = ensure_custom_event_trigger(
            svc, workspace_path, spec["trigger_name"], spec["event"]
        )
        ensure_ads_tag(svc, workspace_path, spec, trigger_id)
    return publish(svc, workspace_path)


def main() -> None:
    print(f"Conversion ID: {CONVERSION_ID} / {CONVERSION_ID.replace('AW-', '')}")
    print(f"Linker tag name: {LINKER_NAME}")
    creds = load_creds()
    svc = build("tagmanager", "v2", credentials=creds, cache_discovery=False)

    rows = list_all(svc)
    print("\nVisible containers:")
    for r in rows:
        mark = " <<<" if r["publicId"] == TARGET_OLD else ""
        print(f"  {r['account']} | {r['publicId']} | {r['name']}{mark}")

    owned_old = next((r for r in rows if r["publicId"] == TARGET_OLD), None)
    owned_new = next((r for r in rows if r["publicId"] == KNOWN_NEW), None)
    existing_named = find_existing_accountrust_container(rows)

    if owned_old:
        print(f"\nPath: use existing {TARGET_OLD}")
        public_id = TARGET_OLD
        workspace_path = default_workspace_path(svc, owned_old["path"])
        created_new = False
    elif owned_new or (existing_named and existing_named["publicId"] != TARGET_OLD):
        pick = owned_new or existing_named
        assert pick is not None
        print(
            f"\nPath: reuse AccounTrust container "
            f"{pick['publicId']} ({pick['name']})"
        )
        public_id = pick["publicId"]
        workspace_path = default_workspace_path(svc, pick["path"])
        created_new = pick["publicId"] == KNOWN_NEW
    else:
        print(f"\nPath: {TARGET_OLD} NOT owned — create AccounTrust web container")
        account_id = ensure_account(svc)
        container = create_web_container(svc, account_id)
        created_new = True
        public_id = container["publicId"]
        workspace_path = default_workspace_path(svc, container["path"])

    result = setup_and_publish(svc, workspace_path)
    cv = result.get("containerVersion") or {}
    version_name = cv.get("name") or VERSION_NAME
    version_id = cv.get("containerVersionId")
    print(
        "\nPUBLISHED OK\n"
        f"  version name: {version_name}\n"
        f"  version id: {version_id}\n"
        f"  container: {public_id}\n"
        f"  newly_created: {created_new}\n"
    )

    write_env_gtm(public_id)
    update_site_gtm_id(public_id)

    # Machine-readable summary line for the parent agent
    print(
        f"SUMMARY public_id={public_id} version_name={version_name!r} "
        f"version_id={version_id} created_new={created_new}"
    )


if __name__ == "__main__":
    try:
        main()
    except HttpError as exc:
        print(f"GTM API HttpError: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
