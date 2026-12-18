"""
Idempotent: phone_click / whatsapp_click tracking for AccounTrust.

1. Google Ads (customer 9092212786): ensure two SECONDARY WEBPAGE conversion
   actions and read their conversion labels.
2. GTM-THSDDCQN: ensure custom event triggers, data layer variables for
   click_location / click_label, and Google Ads conversion tags.
   Publishes a new version only when something changed.
"""

from __future__ import annotations

import re
import sys

from googleapiclient.discovery import build

import _finish_gtm as gtm
from lib import get_client

VALUE_CAD = 1.0
VERSION_NAME = "Phone + WhatsApp click conversions (secondary)"

ACTIONS = [
    {
        "name": "AccounTrust – Phone click (site)",
        "category": "PHONE_CALL_LEAD",
        "event": "phone_click",
        "trigger_name": "CE - phone_click",
        "tag_name": "Google Ads Conversion - phone_click",
    },
    {
        "name": "AccounTrust – WhatsApp click",
        "category": "CONTACT",
        "event": "whatsapp_click",
        "trigger_name": "CE - whatsapp_click",
        "tag_name": "Google Ads Conversion - whatsapp_click",
    },
]
DATA_LAYER_VARS = ["click_location", "click_label"]


def list_actions(client, customer_id: str) -> dict:
    ga = client.get_service("GoogleAdsService")
    query = """
        SELECT conversion_action.resource_name, conversion_action.id,
               conversion_action.name, conversion_action.status,
               conversion_action.primary_for_goal, conversion_action.tag_snippets
        FROM conversion_action
        WHERE conversion_action.status != 'REMOVED'
    """
    return {
        row.conversion_action.name: row.conversion_action
        for row in ga.search(customer_id=customer_id, query=query)
    }


def label_of(ca) -> str | None:
    for sn in ca.tag_snippets:
        match = re.search(r"AW-\d+/([A-Za-z0-9_-]+)", sn.event_snippet or "")
        if match:
            return match.group(1)
    return None


def ensure_ads_actions(client, customer_id: str) -> dict:
    known = list_actions(client, customer_id)
    service = client.get_service("ConversionActionService")
    ops = []
    for spec in ACTIONS:
        if spec["name"] in known:
            print(f"Ads action exists: {spec['name']} id={known[spec['name']].id}")
            continue
        op = client.get_type("ConversionActionOperation")
        ca = op.create
        ca.name = spec["name"]
        ca.type_ = client.enums.ConversionActionTypeEnum.WEBPAGE
        ca.category = getattr(client.enums.ConversionActionCategoryEnum, spec["category"])
        ca.status = client.enums.ConversionActionStatusEnum.ENABLED
        ca.primary_for_goal = False
        ca.click_through_lookback_window_days = 30
        ca.view_through_lookback_window_days = 1
        ca.value_settings.default_value = VALUE_CAD
        ca.value_settings.default_currency_code = "CAD"
        ca.value_settings.always_use_default_value = True
        ca.counting_type = client.enums.ConversionActionCountingTypeEnum.ONE_PER_CLICK
        ops.append(op)
    if ops:
        resp = service.mutate_conversion_actions(customer_id=customer_id, operations=ops)
        for r in resp.results:
            print(f"Created Ads action: {r.resource_name}")
        known = list_actions(client, customer_id)

    out = {}
    for spec in ACTIONS:
        ca = known[spec["name"]]
        label = label_of(ca)
        if not label:
            raise RuntimeError(f"No conversion label in tag snippet for {spec['name']}")
        if ca.primary_for_goal:
            print(f"WARNING: {spec['name']} is primary; expected secondary", file=sys.stderr)
        out[spec["event"]] = {"id": ca.id, "label": label}
        print(f"  {spec['name']}: id={ca.id} label={label} primary={ca.primary_for_goal}")
    return out


def ensure_dl_variables(svc, workspace_path: str) -> bool:
    variables = svc.accounts().containers().workspaces().variables()
    existing = {v["name"] for v in variables.list(parent=workspace_path).execute().get("variable", [])}
    changed = False
    for key in DATA_LAYER_VARS:
        name = f"DLV - {key}"
        if name in existing:
            print(f"Variable OK: {name}")
            continue
        variables.create(
            parent=workspace_path,
            body={
                "name": name,
                "type": "v",
                "parameter": [
                    {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                    {"type": "boolean", "key": "setDefaultValue", "value": "false"},
                    {"type": "template", "key": "name", "value": key},
                ],
            },
        ).execute()
        print(f"Created variable {name}")
        changed = True
    return changed


def ensure_gtm(labels: dict) -> None:
    svc = build("tagmanager", "v2", credentials=gtm.load_creds(), cache_discovery=False)
    _public_id, workspace_path = gtm.find_container(svc)
    print(f"GTM workspace {workspace_path}")

    changed = ensure_dl_variables(svc, workspace_path)
    triggers = gtm.list_triggers(svc, workspace_path)
    tags = gtm.list_tags(svc, workspace_path)
    for spec in ACTIONS:
        trigger_id, t_changed = gtm.ensure_custom_event(
            svc, workspace_path, triggers, spec["trigger_name"], spec["event"]
        )
        if t_changed:
            changed = True
            triggers = gtm.list_triggers(svc, workspace_path)
        tag_spec = {
            "tag_name": spec["tag_name"],
            "label": labels[spec["event"]]["label"],
            "value": str(VALUE_CAD),
            "currency": "CAD",
        }
        if gtm.ensure_ads_tag(svc, workspace_path, tags, tag_spec, trigger_id):
            changed = True
            tags = gtm.list_tags(svc, workspace_path)

    if not changed:
        print("No GTM changes needed")
        gtm.dump_live_version(svc, workspace_path)
        return
    version = (
        svc.accounts()
        .containers()
        .workspaces()
        .create_version(
            path=workspace_path,
            body={
                "name": VERSION_NAME,
                "notes": "CE phone_click / whatsapp_click triggers, DLV click_location / "
                "click_label, secondary Google Ads conversion tags.",
            },
        )
        .execute()
    )
    if version.get("compilerError"):
        raise RuntimeError(f"GTM compiler errors: {version.get('compilerError')}")
    cv = version["containerVersion"]
    svc.accounts().containers().versions().publish(path=cv["path"]).execute()
    print(f"PUBLISHED version={cv.get('name')} id={cv.get('containerVersionId')}")
    gtm.dump_live_version(svc, workspace_path)


def main() -> None:
    client, creds = get_client()
    print(f"Google Ads customer {creds['customer_id']}")
    labels = ensure_ads_actions(client, creds["customer_id"])
    ensure_gtm(labels)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
