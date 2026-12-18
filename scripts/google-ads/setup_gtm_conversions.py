"""
Idempotent GTM setup for AccounTrust container GTM-NKKTVPJ8.

Creates (if missing):
  - Custom Event trigger contact_form_submit → Google Ads Conversion
    AW-18628144875 / HXDwCOXWnM0dEOvdy7JF (value 50 CAD)
  - Custom Event trigger appointment_booked → Google Ads Conversion
    AW-18628144875 / ybkuCOjWnM0dEOvdy7JF (value 75 CAD)
  - Conversion Linker tag (All Pages) if missing

Then publishes a new container version.

Auth: .env.gtm (GOOGLE_GTM_REFRESH_TOKEN) + Desktop OAuth client from .env.google-ads.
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

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ID = "GTM-NKKTVPJ8"
CONVERSION_ID = "AW-18628144875"
SCOPES = [
    "https://www.googleapis.com/auth/tagmanager.readonly",
    "https://www.googleapis.com/auth/tagmanager.edit.containers",
    "https://www.googleapis.com/auth/tagmanager.edit.containerversions",
    "https://www.googleapis.com/auth/tagmanager.publish",
]

SPECS = [
    {
        "event": "contact_form_submit",
        "trigger_name": "CE - contact_form_submit",
        "tag_name": "Google Ads Conversion - contact_form_submit",
        "label": "HXDwCOXWnM0dEOvdy7JF",
        "value": "50",
        "currency": "CAD",
    },
    {
        "event": "appointment_booked",
        "trigger_name": "CE - appointment_booked",
        "tag_name": "Google Ads Conversion - appointment_booked",
        "label": "ybkuCOjWnM0dEOvdy7JF",
        "value": "75",
        "currency": "CAD",
    },
]
LINKER_NAME = "Conversion Linker"
VERSION_NAME = "Ads conversions: contact_form_submit + appointment_booked"


def load_creds() -> Credentials:
    load_dotenv(WORKSPACE_ROOT / ".env.gtm", override=True)
    load_dotenv(WORKSPACE_ROOT / ".env.google-ads", override=False)
    token = os.getenv("GOOGLE_GTM_REFRESH_TOKEN", "").strip()
    client_id = os.getenv("GOOGLE_ADS_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_ADS_CLIENT_SECRET", "").strip()
    if not token or not client_id or not client_secret:
        print(
            "Missing GTM credentials. Run: python scripts/google-ads/generate_gtm_refresh_token.py",
            file=sys.stderr,
        )
        sys.exit(2)
    creds = Credentials(
        token=None,
        refresh_token=token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return creds


def find_container(svc) -> tuple[str, str, str]:
    """Return (account_id, container_id, workspace_path)."""
    accounts = svc.accounts().list().execute().get("account", [])
    for acc in accounts:
        aid = acc["accountId"]
        containers = (
            svc.accounts().containers().list(parent=f"accounts/{aid}").execute()
        )
        for c in containers.get("container", []):
            if c.get("publicId") != PUBLIC_ID:
                continue
            workspaces = (
                svc.accounts()
                .containers()
                .workspaces()
                .list(parent=c["path"])
                .execute()
                .get("workspace", [])
            )
            # Prefer Default Workspace
            ws = next(
                (w for w in workspaces if w.get("name") == "Default Workspace"),
                workspaces[0] if workspaces else None,
            )
            if not ws:
                raise RuntimeError(f"No workspace found for {PUBLIC_ID}")
            return aid, c["containerId"], ws["path"]
    raise RuntimeError(
        f"Container {PUBLIC_ID} not found for this Google user. "
        "Grant GTM admin/publish access, then retry."
    )


def index_by_name(items: list[dict[str, Any]], key: str = "name") -> dict[str, dict]:
    return {i[key]: i for i in items if key in i}


def ensure_custom_event_trigger(svc, workspace_path: str, name: str, event: str) -> str:
    triggers = (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .list(parent=workspace_path)
        .execute()
        .get("trigger", [])
    )
    by_name = index_by_name(triggers)
    existing = by_name.get(name)
    if existing:
        # Also match by customEventFilter event name if renamed
        print(f"Trigger exists: {name} (id={existing.get('triggerId')})")
        return existing["triggerId"]

    # Dedupe by event name on any custom event trigger
    for t in triggers:
        if t.get("type") != "customEvent":
            continue
        for f in t.get("customEventFilter", []) or []:
            params = {p["type"]: p.get("parameter", []) for p in [f]} if False else None
            _ = params
            if f.get("type") == "equals":
                for p in f.get("parameter", []):
                    if p.get("key") == "arg1" and p.get("value") == event:
                        print(
                            f"Trigger for event {event} already exists as "
                            f"{t.get('name')} (id={t.get('triggerId')})"
                        )
                        return t["triggerId"]

    body = {
        "name": name,
        "type": "customEvent",
        "customEventFilter": [
            {
                "type": "equals",
                "parameter": [
                    {"type": "template", "key": "arg0", "value": "{{_event}}"},
                    {"type": "template", "key": "arg1", "value": event},
                ],
            }
        ],
    }
    created = (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .create(parent=workspace_path, body=body)
        .execute()
    )
    print(f"Created trigger: {name} (id={created.get('triggerId')})")
    return created["triggerId"]


def ensure_all_pages_trigger(svc, workspace_path: str) -> str:
    triggers = (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .list(parent=workspace_path)
        .execute()
        .get("trigger", [])
    )
    for t in triggers:
        if t.get("type") == "pageview" and t.get("name") in {
            "All Pages",
            "All Pages Trigger",
        }:
            return t["triggerId"]
    # Built-in All Pages often exists as type pageview named "All Pages"
    for t in triggers:
        if t.get("type") == "pageview":
            return t["triggerId"]
    body = {"name": "All Pages", "type": "pageview"}
    created = (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .create(parent=workspace_path, body=body)
        .execute()
    )
    print(f"Created All Pages trigger (id={created.get('triggerId')})")
    return created["triggerId"]


def ads_conversion_tag_body(
    name: str, label: str, value: str, currency: str, trigger_id: str
) -> dict[str, Any]:
    return {
        "name": name,
        "type": "awct",
        "parameter": [
            {"type": "boolean", "key": "enableConversionLinker", "value": "true"},
            {"type": "boolean", "key": "enableProductReporting", "value": "false"},
            {"type": "template", "key": "conversionCookiePrefix", "value": "_gcl"},
            {"type": "template", "key": "conversionId", "value": CONVERSION_ID.replace("AW-", "")},
            {"type": "template", "key": "conversionLabel", "value": label},
            {"type": "template", "key": "conversionValue", "value": value},
            {"type": "template", "key": "currencyCode", "value": currency},
            {"type": "boolean", "key": "rdp", "value": "false"},
        ],
        "firingTriggerId": [trigger_id],
        "tagFiringOption": "oncePerEvent",
    }


def ensure_ads_tag(
    svc, workspace_path: str, spec: dict[str, Any], trigger_id: str
) -> None:
    tags = (
        svc.accounts()
        .containers()
        .workspaces()
        .tags()
        .list(parent=workspace_path)
        .execute()
        .get("tag", [])
    )
    by_name = index_by_name(tags)
    if spec["tag_name"] in by_name:
        print(f"Tag exists: {spec['tag_name']} (id={by_name[spec['tag_name']].get('tagId')})")
        return

    # Deduplicate by conversion label on awct tags
    for t in tags:
        if t.get("type") != "awct":
            continue
        params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
        if params.get("conversionLabel") == spec["label"]:
            print(
                f"Tag with label {spec['label']} already exists as "
                f"{t.get('name')} (id={t.get('tagId')})"
            )
            return

    body = ads_conversion_tag_body(
        spec["tag_name"], spec["label"], spec["value"], spec["currency"], trigger_id
    )
    created = (
        svc.accounts()
        .containers()
        .workspaces()
        .tags()
        .create(parent=workspace_path, body=body)
        .execute()
    )
    print(f"Created tag: {spec['tag_name']} (id={created.get('tagId')})")


def ensure_conversion_linker(svc, workspace_path: str, all_pages_id: str) -> None:
    tags = (
        svc.accounts()
        .containers()
        .workspaces()
        .tags()
        .list(parent=workspace_path)
        .execute()
        .get("tag", [])
    )
    for t in tags:
        if t.get("type") == "gclidw":
            print(f"Conversion Linker exists: {t.get('name')} (id={t.get('tagId')})")
            return
        if t.get("name") == LINKER_NAME:
            print(f"Conversion Linker exists by name: {t.get('name')}")
            return

    body = {
        "name": LINKER_NAME,
        "type": "gclidw",
        "parameter": [
            {"type": "boolean", "key": "enableCrossDomain", "value": "false"},
            {"type": "boolean", "key": "enableUrlPassthrough", "value": "false"},
            {"type": "boolean", "key": "enableCookieOverrides", "value": "false"},
        ],
        "firingTriggerId": [all_pages_id],
        "tagFiringOption": "oncePerEvent",
    }
    created = (
        svc.accounts()
        .containers()
        .workspaces()
        .tags()
        .create(parent=workspace_path, body=body)
        .execute()
    )
    print(f"Created Conversion Linker (id={created.get('tagId')})")


def publish(svc, workspace_path: str) -> dict[str, Any]:
    # Create version from workspace, then publish
    version = (
        svc.accounts()
        .containers()
        .workspaces()
        .create_version(
            path=workspace_path,
            body={"name": VERSION_NAME, "notes": "API setup for Google Ads conversion tags"},
        )
        .execute()
    )
    # create_version may return {compilerError, containerVersion, ...}
    cv = version.get("containerVersion") or version
    if version.get("compilerError"):
        print("Compiler errors:", version.get("compilerError"), file=sys.stderr)
        raise RuntimeError("GTM create_version returned compiler errors")
    version_path = cv.get("path")
    if not version_path:
        # Fallback path construction
        version_id = cv.get("containerVersionId")
        # workspace path: accounts/X/containers/Y/workspaces/Z
        parts = workspace_path.split("/")
        version_path = f"accounts/{parts[1]}/containers/{parts[3]}/versions/{version_id}"
    print(f"Created version: {cv.get('name')} id={cv.get('containerVersionId')}")
    published = (
        svc.accounts()
        .containers()
        .versions()
        .publish(path=version_path)
        .execute()
    )
    return published


def main() -> None:
    creds = load_creds()
    svc = build("tagmanager", "v2", credentials=creds, cache_discovery=False)
    try:
        _aid, _cid, workspace_path = find_container(svc)
    except HttpError as exc:
        if exc.resp.status == 403 and b"accessNotConfigured" in (exc.content or b""):
            print(
                "BLOCKER: Tag Manager API is disabled on Cloud project 1619353496.\n"
                "Enable it: https://console.developers.google.com/apis/api/"
                "tagmanager.googleapis.com/overview?project=1619353496\n"
                "Then re-run: python scripts/google-ads/setup_gtm_conversions.py",
                file=sys.stderr,
            )
            sys.exit(3)
        raise

    print(f"Using workspace: {workspace_path}")
    all_pages_id = ensure_all_pages_trigger(svc, workspace_path)
    ensure_conversion_linker(svc, workspace_path, all_pages_id)

    for spec in SPECS:
        trigger_id = ensure_custom_event_trigger(
            svc, workspace_path, spec["trigger_name"], spec["event"]
        )
        ensure_ads_tag(svc, workspace_path, spec, trigger_id)

    result = publish(svc, workspace_path)
    cv = result.get("containerVersion") or {}
    print(
        "\nPUBLISHED OK\n"
        f"  version name: {cv.get('name') or VERSION_NAME}\n"
        f"  version id: {cv.get('containerVersionId')}\n"
        f"  container: {PUBLIC_ID}\n"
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
