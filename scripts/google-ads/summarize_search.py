"""Print keyword/negative/ad counts for the AccounTrust Search campaign."""

from __future__ import annotations

import sys
from collections import Counter

from lib import get_client

CAMPAIGN_ID = 24629385744


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print("=== Campaign ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign.name, campaign.status,
                 campaign_budget.amount_micros
          FROM campaign WHERE campaign.id = {CAMPAIGN_ID}
        """,
    ):
        print(
            f"{row.campaign.id} | {row.campaign.name} | "
            f"{row.campaign.status.name} | "
            f"CA${row.campaign_budget.amount_micros / 1e6:.2f}/day"
        )

    print("\n=== Ad groups / keywords ===")
    kw_counts: Counter[str] = Counter()
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.status,
                 ad_group_criterion.keyword.text,
                 ad_group_criterion.keyword.match_type,
                 ad_group_criterion.status
          FROM ad_group_criterion
          WHERE campaign.id = {CAMPAIGN_ID}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
        """,
    ):
        if row.ad_group_criterion.status.name == "ENABLED":
            kw_counts[f"{row.ad_group.name} [{row.ad_group.status.name}]"] += 1

    for name, count in sorted(kw_counts.items()):
        print(f"- {name}: {count} keywords")

    neg = 0
    for _ in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.keyword.text
          FROM campaign_criterion
          WHERE campaign.id = {CAMPAIGN_ID}
            AND campaign_criterion.type = 'KEYWORD'
            AND campaign_criterion.negative = TRUE
        """,
    ):
        neg += 1
    print(f"\nCampaign negatives: {neg}")

    print("\n=== RSAs ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group_ad.status, ad_group_ad.ad.id
          FROM ad_group_ad
          WHERE campaign.id = {CAMPAIGN_ID}
            AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
        """,
    ):
        print(
            f"- {row.ad_group.name}: ad={row.ad_group_ad.ad.id} "
            f"{row.ad_group_ad.status.name}"
        )

    print("\n=== All campaigns ===")
    for row in ga.search(
        customer_id=cid,
        query="""
          SELECT campaign.id, campaign.name, campaign.status,
                 campaign.advertising_channel_type,
                 campaign_budget.amount_micros
          FROM campaign ORDER BY campaign.id
        """,
    ):
        print(
            f"- {row.campaign.id} | {row.campaign.name} | "
            f"{row.campaign.advertising_channel_type.name} | "
            f"{row.campaign.status.name} | "
            f"CA${row.campaign_budget.amount_micros / 1e6:.2f}/day"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
