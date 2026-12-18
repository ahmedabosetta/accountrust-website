"""
Fix AccounTrust conversion setup via Google Ads API:
  1. Create WEBPAGE conversions for contact_form_submit / appointment_booked (CAD).
  2. Demote / pause broken pageview WEBPAGE_CODELESS "Submit lead form" (EGP).
  3. Prefer new form-submit actions as primary for Maximize Conversions.
"""

from __future__ import annotations

import sys

from google.protobuf import field_mask_pb2

from lib import get_client

NEW_ACTIONS = [
    {
        "name": "AccounTrust – Contact form submit",
        "category": "SUBMIT_LEAD_FORM",
        "value": 50.0,
        "gtm_event": "contact_form_submit",
    },
    {
        "name": "AccounTrust – Appointment booked",
        "category": "BOOK_APPOINTMENT",
        "value": 75.0,
        "gtm_event": "appointment_booked",
    },
]

BROKEN_NAME = "Submit lead form"


def list_actions(client, customer_id: str) -> dict[str, object]:
    ga = client.get_service("GoogleAdsService")
    query = """
        SELECT
          conversion_action.resource_name,
          conversion_action.id,
          conversion_action.name,
          conversion_action.type,
          conversion_action.status,
          conversion_action.category,
          conversion_action.primary_for_goal,
          conversion_action.include_in_conversions_metric,
          conversion_action.value_settings.default_value,
          conversion_action.value_settings.default_currency_code,
          conversion_action.value_settings.always_use_default_value,
          conversion_action.tag_snippets
        FROM conversion_action
        ORDER BY conversion_action.id
    """
    out = {}
    for row in ga.search(customer_id=customer_id, query=query):
        ca = row.conversion_action
        out[ca.name] = ca
    return out


def print_action(ca) -> None:
    print(
        f"  id={ca.id} | {ca.name} | type={ca.type_.name} | "
        f"status={ca.status.name} | cat={ca.category.name} | "
        f"primary={ca.primary_for_goal} | in_metric={ca.include_in_conversions_metric} | "
        f"value={ca.value_settings.default_value} {ca.value_settings.default_currency_code} "
        f"always_default={ca.value_settings.always_use_default_value}"
    )
    for sn in ca.tag_snippets:
        if sn.page_format.name == "HTML" and sn.type_.name == "WEBPAGE":
            es = sn.event_snippet or ""
            # Extract send_to label
            for line in es.splitlines():
                if "send_to" in line:
                    print(f"    tag: {line.strip()}")


def create_new(client, customer_id: str, known: dict) -> list[str]:
    service = client.get_service("ConversionActionService")
    ops = []
    for spec in NEW_ACTIONS:
        if spec["name"] in known:
            print(f"Already exists: {spec['name']} id={known[spec['name']].id}")
            continue
        op = client.get_type("ConversionActionOperation")
        ca = op.create
        ca.name = spec["name"]
        ca.type_ = client.enums.ConversionActionTypeEnum.WEBPAGE
        ca.category = getattr(
            client.enums.ConversionActionCategoryEnum, spec["category"]
        )
        ca.status = client.enums.ConversionActionStatusEnum.ENABLED
        ca.primary_for_goal = True
        ca.view_through_lookback_window_days = 1
        ca.click_through_lookback_window_days = 30
        ca.value_settings.default_value = spec["value"]
        ca.value_settings.default_currency_code = "CAD"
        ca.value_settings.always_use_default_value = True
        ca.counting_type = client.enums.ConversionActionCountingTypeEnum.ONE_PER_CLICK
        ops.append(op)

    if not ops:
        return []

    resp = service.mutate_conversion_actions(customer_id=customer_id, operations=ops)
    created = []
    for r in resp.results:
        created.append(r.resource_name)
        print(f"Created: {r.resource_name}")
    return created


def demote_broken(client, customer_id: str, known: dict) -> None:
    """WEBPAGE_CODELESS cannot be mutated via API — campaigns use a custom goal instead."""
    _ = (client, customer_id)
    if BROKEN_NAME not in known:
        print(f"Broken action '{BROKEN_NAME}' not found — skip")
        return
    ca = known[BROKEN_NAME]
    print(
        f"CODELESS id={ca.id} is API-immutable (cannot change primary/value/status/name)."
    )
    print(
        "Workaround applied separately: custom conversion goal "
        "'AccounTrust – Form submits only' on Search + PMax "
        "(excludes this pageview action)."
    )
    print(
        "Still do in Ads UI when convenient: Goals > Conversions > "
        f"'{BROKEN_NAME}' > Secondary / exclude from 'Conversions' (or Remove)."
    )


def ensure_new_primary(client, customer_id: str, known: dict) -> None:
    service = client.get_service("ConversionActionService")
    ops = []
    for spec in NEW_ACTIONS:
        if spec["name"] not in known:
            continue
        ca = known[spec["name"]]
        needs = (
            not ca.primary_for_goal
            or not ca.include_in_conversions_metric
            or ca.value_settings.default_currency_code != "CAD"
            or ca.status.name != "ENABLED"
        )
        if not needs:
            print(f"OK primary CAD: {spec['name']} id={ca.id}")
            continue
        op = client.get_type("ConversionActionOperation")
        upd = op.update
        upd.resource_name = ca.resource_name
        upd.primary_for_goal = True
        upd.include_in_conversions_metric = True
        upd.status = client.enums.ConversionActionStatusEnum.ENABLED
        upd.value_settings.default_currency_code = "CAD"
        if ca.value_settings.default_value < 1:
            upd.value_settings.default_value = spec["value"]
            upd.value_settings.always_use_default_value = True
        paths = [
            "primary_for_goal",
            "include_in_conversions_metric",
            "status",
            "value_settings.default_currency_code",
        ]
        if ca.value_settings.default_value < 1:
            paths.extend(
                [
                    "value_settings.default_value",
                    "value_settings.always_use_default_value",
                ]
            )
        op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=paths))
        ops.append(op)
    if ops:
        service.mutate_conversion_actions(customer_id=customer_id, operations=ops)
        print(f"Updated {len(ops)} new action(s) to primary CAD")


def demote_google_hosted_if_needed(client, customer_id: str, known: dict) -> None:
    """Keep Google Hosted lead form as secondary (not wrong, but not website submit)."""
    for name, ca in known.items():
        if ca.type_.name != "LEAD_FORM_SUBMIT":
            continue
        if not ca.primary_for_goal and not ca.include_in_conversions_metric:
            print(f"Google hosted already secondary: {name}")
            continue
        # Keep include_in_conversions_metric True if they use lead form ads;
        # only ensure website WEBPAGE actions are the main ones.
        # Leave primary as-is for GOOGLE_HOSTED — category SUBMIT_LEAD_FORM is shared.
        print(
            f"Note: Google-hosted '{name}' id={ca.id} primary={ca.primary_for_goal} "
            f"(leave enabled for lead form ads)"
        )


def main() -> None:
    client, creds = get_client()
    customer_id = creds["customer_id"]
    print(f"Customer {customer_id}\n=== BEFORE ===")
    known = list_actions(client, customer_id)
    for ca in known.values():
        print_action(ca)

    print("\n=== CREATE ===")
    create_new(client, customer_id, known)

    known = list_actions(client, customer_id)
    print("\n=== DEMOTE BROKEN PAGEVIEW ===")
    demote_broken(client, customer_id, known)

    known = list_actions(client, customer_id)
    print("\n=== ENSURE NEW PRIMARY ===")
    ensure_new_primary(client, customer_id, known)
    demote_google_hosted_if_needed(client, customer_id, known)

    known = list_actions(client, customer_id)
    print("\n=== AFTER ===")
    for ca in known.values():
        print_action(ca)

    print("\n=== GTM MAPPING (manual) ===")
    for spec in NEW_ACTIONS:
        ca = known.get(spec["name"])
        if not ca:
            continue
        label = None
        for sn in ca.tag_snippets:
            if sn.page_format.name == "HTML" and sn.type_.name == "WEBPAGE":
                es = sn.event_snippet or ""
                for line in es.splitlines():
                    if "send_to" in line and "AW-" in line:
                        label = line.strip().strip(",").strip("'\"")
        print(f"  GTM event '{spec['gtm_event']}' -> id={ca.id} {label or '(see Ads UI)'}")
        print(
            "    Tag type: Google Ads Conversion Tracking | "
            f"Conversion ID AW-18628144875 | use Conversion Label from send_to"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
