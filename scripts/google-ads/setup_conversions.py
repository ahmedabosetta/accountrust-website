"""
Create website conversion actions aligned with GTM events:
  - contact_form_submit  (GTM-NKKTVPJ8)
  - appointment_booked   (GTM-NKKTVPJ8)

Google Ads still needs the conversion tag / GA4 / GTM link in the UI or
via Google Tag. This script creates the Conversion Actions so you can
map GTM → Ads with the returned conversion IDs / labels.
"""

from __future__ import annotations

import sys

from lib import get_client

ACTIONS = [
    {
        "name": "AccounTrust – Contact form submit",
        "category": "SUBMIT_LEAD_FORM",
        "gtm_event": "contact_form_submit",
    },
    {
        "name": "AccounTrust – Appointment booked",
        "category": "BOOK_APPOINTMENT",
        "gtm_event": "appointment_booked",
    },
]


def existing_names(client, customer_id: str) -> set[str]:
    ga = client.get_service("GoogleAdsService")
    query = """
        SELECT conversion_action.name
        FROM conversion_action
    """
    return {row.conversion_action.name for row in ga.search(customer_id=customer_id, query=query)}


def main() -> None:
    client, creds = get_client()
    customer_id = creds["customer_id"]
    known = existing_names(client, customer_id)
    service = client.get_service("ConversionActionService")
    ops = []

    for spec in ACTIONS:
        if spec["name"] in known:
            print(f"Already exists: {spec['name']}")
            continue
        op = client.get_type("ConversionActionOperation")
        ca = op.create
        ca.name = spec["name"]
        ca.type_ = client.enums.ConversionActionTypeEnum.WEBPAGE
        ca.category = getattr(
            client.enums.ConversionActionCategoryEnum, spec["category"]
        )
        ca.status = client.enums.ConversionActionStatusEnum.ENABLED
        ca.view_through_lookback_window_days = 1
        ca.click_through_lookback_window_days = 30
        ca.primary_for_goal = True
        ca.value_settings.default_value = 50.0
        ca.value_settings.default_currency_code = "CAD"
        ca.value_settings.always_use_default_value = True
        ops.append(op)

    if not ops:
        print("No new conversion actions to create. Listing current IDs via list_campaigns.py")
        return

    response = service.mutate_conversion_actions(
        customer_id=customer_id, operations=ops
    )
    print("Created conversion actions:")
    for result in response.results:
        resource = result.resource_name
        conv_id = resource.split("/")[-1]
        print(f"  resource={resource} id={conv_id}")

    print(
        "\nNext (GTM-NKKTVPJ8): for each new action, create a Google Ads Conversion tag:\n"
        "  Trigger = Custom Event contact_form_submit / appointment_booked\n"
        "  Conversion ID = AW-18628144875\n"
        "  Conversion Label = from Ads UI / tag snippet send_to\n"
        "Also demote CODELESS 'Submit lead form' in Ads UI (API cannot mutate it).\n"
        "Re-run fix_conversions.py / _custom_goal.py after creates if needed."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
