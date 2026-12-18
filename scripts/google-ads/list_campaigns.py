"""List campaigns, budgets, and conversion actions for AccounTrust customer."""

from __future__ import annotations

import sys

from lib import get_client


def main() -> None:
    client, creds = get_client()
    customer_id = creds["customer_id"]
    ga_service = client.get_service("GoogleAdsService")

    print(f"Customer: {customer_id}")
    if creds["login_customer_id"]:
        print(f"Login customer (manager): {creds['login_customer_id']}")
    else:
        print("Login customer (manager): (omitted — direct access)")

    campaign_query = """
        SELECT
          campaign.id,
          campaign.name,
          campaign.status,
          campaign.advertising_channel_type,
          campaign.bidding_strategy_type,
          campaign_budget.amount_micros,
          campaign_budget.delivery_method
        FROM campaign
        ORDER BY campaign.id
    """
    print("\n=== Campaigns ===")
    rows = ga_service.search(customer_id=customer_id, query=campaign_query)
    found = False
    for row in rows:
        found = True
        budget_cad = row.campaign_budget.amount_micros / 1_000_000
        print(
            f"- id={row.campaign.id} | {row.campaign.name} | "
            f"{row.campaign.advertising_channel_type.name} | "
            f"{row.campaign.status.name} | "
            f"bidding={row.campaign.bidding_strategy_type.name} | "
            f"budget≈CA${budget_cad:.2f}/day "
            f"({row.campaign_budget.delivery_method.name})"
        )
    if not found:
        print("(none)")

    conv_query = """
        SELECT
          conversion_action.id,
          conversion_action.name,
          conversion_action.type,
          conversion_action.status,
          conversion_action.category,
          conversion_action.primary_for_goal
        FROM conversion_action
        ORDER BY conversion_action.id
    """
    print("\n=== Conversion actions ===")
    for row in ga_service.search(customer_id=customer_id, query=conv_query):
        ca = row.conversion_action
        print(
            f"- id={ca.id} | {ca.name} | {ca.type_.name} | "
            f"{ca.status.name} | category={ca.category.name} | "
            f"primary={ca.primary_for_goal}"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 — CLI surface
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
