"""One-off: resolve geo constants + dump Search campaign state."""
from __future__ import annotations

from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    print("customer", cid, "login", repr(creds["login_customer_id"]))
    ga = client.get_service("GoogleAdsService")

    names = (
        "Alberta",
        "Canada",
        "Edmonton",
        "Calgary",
        "Toronto",
        "Vancouver",
        "Montreal",
        "Ottawa",
        "Winnipeg",
        "Halifax",
        "Sherwood Park",
        "St. Albert",
        "Leduc",
        "Spruce Grove",
    )
    in_list = ", ".join(f"'{n}'" for n in names)
    q = f"""
      SELECT geo_target_constant.resource_name, geo_target_constant.name,
             geo_target_constant.country_code, geo_target_constant.target_type,
             geo_target_constant.canonical_name
      FROM geo_target_constant
      WHERE geo_target_constant.name IN ({in_list})
        AND geo_target_constant.status = 'ENABLED'
        AND geo_target_constant.country_code = 'CA'
    """
    print("=== Geos ===")
    for row in ga.search(customer_id=cid, query=q):
        g = row.geo_target_constant
        print(
            f"{g.resource_name} | {g.name} | {g.target_type} | {g.canonical_name}"
        )

    print("\n=== Campaigns ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign.name, campaign.status,
                 campaign.advertising_channel_type,
                 campaign_budget.amount_micros,
                 campaign.geo_target_type_setting.positive_geo_target_type,
                 campaign.network_settings.target_google_search
          FROM campaign
          WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
        """,
    ):
        c = row.campaign
        print(
            f"{c.id} | {c.name} | {c.status.name} | {c.advertising_channel_type.name} | "
            f"CA${row.campaign_budget.amount_micros/1e6:.2f}/day | "
            f"geo={c.geo_target_type_setting.positive_geo_target_type.name}"
        )

    print("\n=== Search ad groups ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.id, ad_group.name, ad_group.status, ad_group.cpc_bid_micros
          FROM ad_group WHERE campaign.id = {SEARCH_ID}
        """,
    ):
        print(
            f"{row.ad_group.id} | {row.ad_group.name} | {row.ad_group.status.name} | "
            f"cpc={row.ad_group.cpc_bid_micros/1e6}"
        )

    print("\n=== Search geo criteria ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.criterion_id,
                 campaign_criterion.location.geo_target_constant,
                 campaign_criterion.negative,
                 campaign_criterion.status
          FROM campaign_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_criterion.type = 'LOCATION'
        """,
    ):
        c = row.campaign_criterion
        print(
            f"id={c.criterion_id} {c.location.geo_target_constant} "
            f"neg={c.negative} {c.status.name}"
        )

    print("\n=== Call assets ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign_asset.status, campaign_asset.field_type,
                 asset.call_asset.phone_number, asset.call_asset.country_code,
                 asset.name
          FROM campaign_asset
          WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
            AND campaign_asset.field_type = 'CALL'
        """,
    ):
        print(
            f"camp={row.campaign.id} status={row.campaign_asset.status.name} "
            f"phone={row.asset.call_asset.phone_number} "
            f"cc={row.asset.call_asset.country_code} name={row.asset.name}"
        )

    print("\n=== Sitelinks ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign_asset.status,
                 asset.sitelink_asset.link_text,
                 asset.sitelink_asset.description1,
                 asset.final_urls
          FROM campaign_asset
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_asset.field_type = 'SITELINK'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        s = row.asset.sitelink_asset
        print(
            f"{row.campaign_asset.status.name} | {s.link_text} | "
            f"{s.description1} | {list(row.asset.final_urls)}"
        )

    print("\n=== Ad schedule ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.ad_schedule.day_of_week,
                 campaign_criterion.ad_schedule.start_hour,
                 campaign_criterion.ad_schedule.end_hour,
                 campaign_criterion.ad_schedule.bid_modifier,
                 campaign_criterion.status
          FROM campaign_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_criterion.type = 'AD_SCHEDULE'
        """,
    ):
        a = row.campaign_criterion.ad_schedule
        print(
            f"{a.day_of_week.name} {a.start_hour}-{a.end_hour} "
            f"mod={a.bid_modifier} {row.campaign_criterion.status.name}"
        )

    print("\n=== Keyword sample (enabled) ===")
    n = 0
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group_criterion.keyword.text,
                 ad_group_criterion.keyword.match_type,
                 ad_group_criterion.status, ad_group.status
          FROM ad_group_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
            AND ad_group_criterion.status = 'ENABLED'
            AND ad_group.status = 'ENABLED'
        """,
    ):
        n += 1
        kw = row.ad_group_criterion.keyword
        print(f"[{row.ad_group.name}] {kw.match_type.name} '{kw.text}'")
    print(f"Total enabled keywords in enabled AGs: {n}")


if __name__ == "__main__":
    main()
