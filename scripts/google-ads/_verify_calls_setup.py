"""Final verification of call-first Search setup."""
from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print("=== Campaigns ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign.name, campaign.status,
                 campaign_budget.amount_micros,
                 campaign.geo_target_type_setting.positive_geo_target_type
          FROM campaign WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
        """,
    ):
        print(
            f"{row.campaign.id} | {row.campaign.name} | {row.campaign.status.name} | "
            f"CA${row.campaign_budget.amount_micros/1e6:.2f} | "
            f"{row.campaign.geo_target_type_setting.positive_geo_target_type.name}"
        )

    print("\n=== Geos ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.location.geo_target_constant
          FROM campaign_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_criterion.type = 'LOCATION'
            AND campaign_criterion.negative = FALSE
        """,
    ):
        print(row.campaign_criterion.location.geo_target_constant)

    print("\n=== Enabled AGs + keyword counts + RSA ===")
    kw_count = {}
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.status,
                 ad_group_criterion.keyword.text,
                 ad_group_criterion.keyword.match_type
          FROM ad_group_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
            AND ad_group_criterion.status = 'ENABLED'
            AND ad_group.status = 'ENABLED'
        """,
    ):
        kw_count.setdefault(row.ad_group.name, []).append(
            f"{row.ad_group_criterion.keyword.match_type.name}:"
            f"{row.ad_group_criterion.keyword.text}"
        )
    for name, kws in sorted(kw_count.items()):
        print(f"\n{name} ({len(kws)} keywords)")
        for k in sorted(kws):
            print(f"  {k}")

    print("\n=== RSA approval (enabled AGs) ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.status, ad_group_ad.status,
                 ad_group_ad.policy_summary.approval_status
          FROM ad_group_ad
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
            AND ad_group_ad.status != 'REMOVED'
            AND ad_group.status = 'ENABLED'
        """,
    ):
        print(
            f"{row.ad_group.name}: ad={row.ad_group_ad.status.name} "
            f"approval={row.ad_group_ad.policy_summary.approval_status.name}"
        )

    print("\n=== Assets ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign_asset.field_type, campaign_asset.status,
                 asset.call_asset.phone_number, asset.sitelink_asset.link_text
          FROM campaign_asset
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_asset.status != 'REMOVED'
            AND campaign_asset.field_type IN ('CALL', 'SITELINK')
        """,
    ):
        ft = row.campaign_asset.field_type.name
        if ft == "CALL":
            print(f"CALL {row.campaign_asset.status.name} {row.asset.call_asset.phone_number}")
        else:
            print(
                f"SITELINK {row.campaign_asset.status.name} "
                f"{row.asset.sitelink_asset.link_text}"
            )


if __name__ == "__main__":
    main()
