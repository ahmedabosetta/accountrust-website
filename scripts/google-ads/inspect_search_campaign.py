"""Inspect Search campaign structure (ad groups, keywords, geo, ads, assets)."""

from __future__ import annotations

import argparse
import sys

from lib import get_client

DEFAULT_CAMPAIGN_ID = 24629385744


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-id", type=int, default=DEFAULT_CAMPAIGN_ID)
    args = parser.parse_args()
    camp = args.campaign_id

    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print(f"=== Ad groups (campaign {camp}) ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.id, ad_group.name, ad_group.status, ad_group.cpc_bid_micros
          FROM ad_group WHERE campaign.id = {camp}
        """,
    ):
        print(
            f"- {row.ad_group.id} | {row.ad_group.name} | "
            f"{row.ad_group.status.name} | cpc={row.ad_group.cpc_bid_micros / 1e6}"
        )

    print("\n=== Keywords ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group_criterion.keyword.text,
                 ad_group_criterion.keyword.match_type, ad_group_criterion.status
          FROM ad_group_criterion
          WHERE campaign.id = {camp} AND ad_group_criterion.type = 'KEYWORD'
        """,
    ):
        kw = row.ad_group_criterion.keyword
        print(
            f"- [{row.ad_group.name}] {kw.match_type.name} "
            f"'{kw.text}' {row.ad_group_criterion.status.name}"
        )

    print("\n=== Campaign keyword criteria (incl. negatives) ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.keyword.text,
                 campaign_criterion.keyword.match_type,
                 campaign_criterion.negative
          FROM campaign_criterion
          WHERE campaign.id = {camp} AND campaign_criterion.type = 'KEYWORD'
        """,
    ):
        c = row.campaign_criterion
        print(f"- neg={c.negative} {c.keyword.match_type.name} '{c.keyword.text}'")

    print("\n=== Geo ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.location.geo_target_constant,
                 campaign_criterion.negative
          FROM campaign_criterion
          WHERE campaign.id = {camp} AND campaign_criterion.type = 'LOCATION'
        """,
    ):
        c = row.campaign_criterion
        print(f"- {c.location.geo_target_constant} neg={c.negative}")

    print("\n=== Ads ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group_ad.ad.id, ad_group_ad.status,
                 ad_group_ad.ad.type, ad_group_ad.ad.final_urls,
                 ad_group_ad.ad.responsive_search_ad.headlines,
                 ad_group_ad.ad.responsive_search_ad.descriptions
          FROM ad_group_ad WHERE campaign.id = {camp}
        """,
    ):
        ad = row.ad_group_ad.ad
        print(
            f"- ag={row.ad_group.name} ad={ad.id} "
            f"{row.ad_group_ad.status.name} {row.ad_group_ad.ad.type_.name}"
        )
        print(f"  urls={list(ad.final_urls)}")
        for h in ad.responsive_search_ad.headlines:
            print(f"  H: {h.text}")
        for d in ad.responsive_search_ad.descriptions:
            print(f"  D: {d.text}")

    print("\n=== Campaign assets (extensions) ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_asset.asset, campaign_asset.field_type, campaign_asset.status,
                 asset.type, asset.name
          FROM campaign_asset
          WHERE campaign.id = {camp}
        """,
    ):
        print(
            f"- {row.campaign_asset.field_type.name} "
            f"{row.asset.type_.name} status={row.campaign_asset.status.name} "
            f"asset={row.campaign_asset.asset}"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
