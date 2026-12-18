"""
Ensure GTM-THSDDCQN has Conversion Linker, Ads conversion tags, and Google Tag (AW config).
Publish only if something changed.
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
PUBLIC_ID = "GTM-THSDDCQN"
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
GOOGLE_TAG_NAME = "Google Tag - AW-18628144875"
VERSION_NAME = "Finish pass: Google Tag AW + conversion tags"


def load_creds() -> Credentials:
    load_dotenv(WORKSPACE_ROOT / ".env.gtm", override=True)
    load_dotenv(WORKSPACE_ROOT / ".env.google-ads", override=False)
    token = os.getenv("GOOGLE_GTM_REFRESH_TOKEN", "").strip()
    client_id = os.getenv("GOOGLE_ADS_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_ADS_CLIENT_SECRET", "").strip()
    if not token or not client_id or not client_secret:
        print("Missing GTM credentials in .env.gtm", file=sys.stderr)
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


def index_by_name(items: list[dict[str, Any]], key: str = "name") -> dict[str, dict]:
    return {i[key]: i for i in items if key in i}


def find_container(svc) -> tuple[str, str]:
    """Return (public_id, workspace_path)."""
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
            ws = next(
                (w for w in workspaces if w.get("name") == "Default Workspace"),
                workspaces[0] if workspaces else None,
            )
            if not ws:
                raise RuntimeError(f"No workspace for {PUBLIC_ID}")
            return PUBLIC_ID, ws["path"]
    raise RuntimeError(f"Container {PUBLIC_ID} not found / not owned")


def list_tags(svc, workspace_path: str) -> list[dict]:
    return (
        svc.accounts()
        .containers()
        .workspaces()
        .tags()
        .list(parent=workspace_path)
        .execute()
        .get("tag", [])
    )


def list_triggers(svc, workspace_path: str) -> list[dict]:
    return (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .list(parent=workspace_path)
        .execute()
        .get("trigger", [])
    )


def ensure_all_pages(svc, workspace_path: str, triggers: list[dict]) -> str:
    for t in triggers:
        if t.get("type") == "pageview" and t.get("name") in {
            "All Pages",
            "All Pages Trigger",
        }:
            return t["triggerId"]
    for t in triggers:
        if t.get("type") == "pageview":
            return t["triggerId"]
    created = (
        svc.accounts()
        .containers()
        .workspaces()
        .triggers()
        .create(parent=workspace_path, body={"name": "All Pages", "type": "pageview"})
        .execute()
    )
    print(f"Created All Pages trigger id={created.get('triggerId')}")
    return created["triggerId"]


def ensure_custom_event(
    svc, workspace_path: str, triggers: list[dict], name: str, event: str
) -> tuple[str, bool]:
    by_name = index_by_name(triggers)
    if name in by_name:
        print(f"Trigger OK: {name}")
        return by_name[name]["triggerId"], False
    for t in triggers:
        if t.get("type") != "customEvent":
            continue
        for f in t.get("customEventFilter", []) or []:
            if f.get("type") != "equals":
                continue
            for p in f.get("parameter", []):
                if p.get("key") == "arg1" and p.get("value") == event:
                    print(f"Trigger OK (event {event}): {t.get('name')}")
                    return t["triggerId"], False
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
    print(f"Created trigger {name}")
    return created["triggerId"], True


def ensure_linker(svc, workspace_path: str, tags: list[dict], all_pages_id: str) -> bool:
    for t in tags:
        if t.get("type") == "gclidw" or t.get("name") == LINKER_NAME:
            print(f"Conversion Linker OK: {t.get('name')} type={t.get('type')}")
            return False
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
    print(f"Created Conversion Linker id={created.get('tagId')}")
    return True


def ensure_google_tag(
    svc, workspace_path: str, tags: list[dict], all_pages_id: str
) -> bool:
    """
    Prefer existing Google Ads destination tag (dest_aw). That loads the AW
    config for detection. Avoid creating a second googtag alongside dest_aw —
    GTM compiler rejects that combination in this container.
    """
    _ = (svc, workspace_path, all_pages_id)
    for t in tags:
        if t.get("type") == "dest_aw":
            params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
            dest = params.get("destinationId") or ""
            if CONVERSION_ID in dest or "18628144875" in dest:
                print(f"AW destination OK: {t.get('name')} dest={dest}")
                return False
        if t.get("type") == "googtag":
            params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
            tag_id = params.get("tagId") or ""
            if "18628144875" in tag_id or CONVERSION_ID in tag_id:
                print(f"Google Tag OK: {t.get('name')} tagId={tag_id}")
                return False
        if t.get("name") == GOOGLE_TAG_NAME:
            print(f"Google Tag OK by name: {t.get('name')}")
            return False

    # Create dest_aw (Ads config) rather than googtag — matches working setup.
    body = {
        "name": "Google Ads AW-18628144875",
        "type": "dest_aw",
        "parameter": [
            {"type": "boolean", "key": "ignoreDupeGtagConfigCalls", "value": "true"},
            {"type": "template", "key": "destinationId", "value": CONVERSION_ID},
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
    print(f"Created dest_aw {CONVERSION_ID} id={created.get('tagId')}")
    return True


def ensure_ads_tag(
    svc, workspace_path: str, tags: list[dict], spec: dict, trigger_id: str
) -> bool:
    by_name = index_by_name(tags)
    if spec["tag_name"] in by_name:
        print(f"Ads conversion tag OK: {spec['tag_name']}")
        return False
    for t in tags:
        if t.get("type") != "awct":
            continue
        params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
        if params.get("conversionLabel") == spec["label"]:
            print(f"Ads conversion tag OK (label): {t.get('name')}")
            return False
    body = {
        "name": spec["tag_name"],
        "type": "awct",
        "parameter": [
            {"type": "boolean", "key": "enableConversionLinker", "value": "true"},
            {"type": "boolean", "key": "enableProductReporting", "value": "false"},
            {"type": "template", "key": "conversionCookiePrefix", "value": "_gcl"},
            {
                "type": "template",
                "key": "conversionId",
                "value": CONVERSION_ID.replace("AW-", ""),
            },
            {"type": "template", "key": "conversionLabel", "value": spec["label"]},
            {"type": "template", "key": "conversionValue", "value": spec["value"]},
            {"type": "template", "key": "currencyCode", "value": spec["currency"]},
            {"type": "boolean", "key": "rdp", "value": "false"},
        ],
        "firingTriggerId": [trigger_id],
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
    print(f"Created Ads tag {spec['tag_name']} id={created.get('tagId')}")
    return True


def publish(svc, workspace_path: str) -> dict[str, Any]:
    version = (
        svc.accounts()
        .containers()
        .workspaces()
        .create_version(
            path=workspace_path,
            body={
                "name": VERSION_NAME,
                "notes": "Finish pass: ensure Google Tag AW + linker + conversion tags",
            },
        )
        .execute()
    )
    if version.get("compilerError"):
        print("Compiler errors:", version.get("compilerError"), file=sys.stderr)
        raise RuntimeError("GTM compiler errors")
    cv = version.get("containerVersion") or version
    version_path = cv.get("path")
    if not version_path:
        parts = workspace_path.split("/")
        version_path = (
            f"accounts/{parts[1]}/containers/{parts[3]}/versions/"
            f"{cv.get('containerVersionId')}"
        )
    print(f"Created version {cv.get('name')} id={cv.get('containerVersionId')}")
    return (
        svc.accounts()
        .containers()
        .versions()
        .publish(path=version_path)
        .execute()
    )


def dump_live_version(svc, workspace_path: str) -> None:
    parts = workspace_path.split("/")
    account_id, container_id = parts[1], parts[3]
    # Live version via containers
    live = (
        svc.accounts()
        .containers()
        .versions()
        .live(parent=f"accounts/{account_id}/containers/{container_id}")
        .execute()
    )
    print(
        f"=== Live published version: name={live.get('name')} "
        f"id={live.get('containerVersionId')} ==="
    )
    tags = live.get("tag", []) or []
    triggers = live.get("trigger", []) or []
    print(f"  live tags ({len(tags)}):")
    for t in tags:
        params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
        interesting = {
            k: params[k]
            for k in (
                "tagId",
                "conversionId",
                "conversionLabel",
                "conversionValue",
                "currencyCode",
            )
            if k in params
        }
        print(f"    - {t.get('name')} type={t.get('type')} {interesting}")
    print(f"  live triggers ({len(triggers)}):")
    for t in triggers:
        print(f"    - {t.get('name')} type={t.get('type')}")


def main() -> None:
    creds = load_creds()
    svc = build("tagmanager", "v2", credentials=creds, cache_discovery=False)
    public_id, workspace_path = find_container(svc)
    print(f"Container {public_id} workspace={workspace_path}")

    triggers = list_triggers(svc, workspace_path)
    tags = list_tags(svc, workspace_path)
    print(f"Workspace tags={len(tags)} triggers={len(triggers)}")
    for t in tags:
        params = {p["key"]: p.get("value") for p in t.get("parameter", [])}
        print(f"  tag: {t.get('name')} type={t.get('type')} {params}")

    changed = False
    all_pages_id = ensure_all_pages(svc, workspace_path, triggers)
    if ensure_linker(svc, workspace_path, tags, all_pages_id):
        changed = True
    if ensure_google_tag(svc, workspace_path, tags, all_pages_id):
        changed = True

    # refresh tags/triggers after creates
    triggers = list_triggers(svc, workspace_path)
    tags = list_tags(svc, workspace_path)

    for spec in SPECS:
        tid, t_changed = ensure_custom_event(
            svc, workspace_path, triggers, spec["trigger_name"], spec["event"]
        )
        if t_changed:
            changed = True
            triggers = list_triggers(svc, workspace_path)
        if ensure_ads_tag(svc, workspace_path, tags, spec, tid):
            changed = True
            tags = list_tags(svc, workspace_path)

    if changed:
        result = publish(svc, workspace_path)
        cv = result.get("containerVersion") or {}
        print(
            f"\nPUBLISHED OK version={cv.get('name')} "
            f"id={cv.get('containerVersionId')}"
        )
    else:
        print("\nNo GTM changes needed — already complete")

    dump_live_version(svc, workspace_path)


if __name__ == "__main__":
    try:
        main()
    except HttpError as exc:
        print(f"GTM HttpError: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
