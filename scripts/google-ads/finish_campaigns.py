"""
Inspect + finish Search + PMax campaigns as far as API allows.
"""

from __future__ import annotations

import sys

from google.protobuf import field_mask_pb2

from lib import get_client

CUSTOMER = "9092212786"
SEARCH_ID = 24629385744
PMAX_ID = 24628595429
SEARCH_RN = f"customers/{CUSTOMER}/campaigns/{SEARCH_ID}"
PMAX_RN = f"customers/{CUSTOMER}/campaigns/{PMAX_ID}"


def search(ga, customer_id: str, query: str):
    return list(ga.search(customer_id=customer_id, query=query))


def inspect_search(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    print("=== SEARCH ===")
    rows = search(
        ga,
        customer_id,
        f"""
        SELECT campaign.id, campaign.name, campaign.status, campaign.serving_status,
               campaign.bidding_strategy_type, campaign_budget.amount_micros,
               campaign.geo_target_type_setting.positive_geo_target_type,
               campaign.network_settings.target_google_search,
               campaign.network_settings.target_search_network
        FROM campaign WHERE campaign.id = {SEARCH_ID}
        """,
    )
    for row in rows:
        c = row.campaign
        print(
            f"  {c.id} | {c.name} | {c.status.name} | serving={c.serving_status.name} | "
            f"{c.bidding_strategy_type.name} | budget=CA${row.campaign_budget.amount_micros/1e6:.2f}"
        )

    print("  Ad groups / ads:")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT ad_group.id, ad_group.name, ad_group.status,
               ad_group_ad.status, ad_group_ad.ad.id, ad_group_ad.ad.type,
               ad_group_ad.ad.responsive_search_ad.headlines,
               ad_group_ad.policy_summary.approval_status
        FROM ad_group_ad
        WHERE campaign.id = {SEARCH_ID} AND ad_group_ad.status != REMOVED
        """,
    ):
        ad = row.ad_group_ad.ad
        headlines = [h.text for h in ad.responsive_search_ad.headlines][:3]
        print(
            f"    ag={row.ad_group.id} {row.ad_group.name} | ad={ad.id} "
            f"{ad.type_.name} | {row.ad_group_ad.status.name} | "
            f"approval={row.ad_group_ad.policy_summary.approval_status.name} | "
            f"hl={headlines}"
        )

    print("  Keywords (sample):")
    kw_rows = search(
        ga,
        customer_id,
        f"""
        SELECT ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type,
               ad_group_criterion.status, ad_group_criterion.negative
        FROM ad_group_criterion
        WHERE campaign.id = {SEARCH_ID}
          AND ad_group_criterion.type = KEYWORD
          AND ad_group_criterion.status != REMOVED
        LIMIT 15
        """,
    )
    for row in kw_rows:
        k = row.ad_group_criterion
        neg = "NEG" if k.negative else "POS"
        print(f"    [{neg}] {k.keyword.text} ({k.keyword.match_type.name}) {k.status.name}")

    print("  Conversion goals:")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT campaign_conversion_goal.category, campaign_conversion_goal.origin,
               campaign_conversion_goal.biddable
        FROM campaign_conversion_goal
        WHERE campaign_conversion_goal.campaign = '{SEARCH_RN}'
        """,
    ):
        g = row.campaign_conversion_goal
        print(f"    {g.category.name} / {g.origin.name} biddable={g.biddable}")


def inspect_pmax(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    print("=== PMAX ===")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT campaign.id, campaign.name, campaign.status, campaign.serving_status,
               campaign.primary_status, campaign.primary_status_reasons,
               campaign.bidding_strategy_type, campaign_budget.amount_micros
        FROM campaign WHERE campaign.id = {PMAX_ID}
        """,
    ):
        c = row.campaign
        reasons = [r.name for r in c.primary_status_reasons]
        print(
            f"  {c.id} | {c.name} | {c.status.name} | serving={c.serving_status.name} | "
            f"primary={c.primary_status.name} reasons={reasons} | "
            f"{c.bidding_strategy_type.name} | budget=CA${row.campaign_budget.amount_micros/1e6:.2f}"
        )

    print("  Asset groups:")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT asset_group.id, asset_group.name, asset_group.status,
               asset_group.primary_status, asset_group.primary_status_reasons,
               asset_group.ad_strength, asset_group.final_urls,
               asset_group.path1, asset_group.path2
        FROM asset_group
        WHERE asset_group.campaign = '{PMAX_RN}'
        """,
    ):
        ag = row.asset_group
        reasons = [r.name for r in ag.primary_status_reasons]
        print(
            f"    id={ag.id} {ag.name} | {ag.status.name} | "
            f"primary={ag.primary_status.name} reasons={reasons} | "
            f"strength={ag.ad_strength.name} | urls={list(ag.final_urls)}"
        )

    print("  Asset group assets:")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT asset_group.id, asset_group_asset.field_type,
               asset_group_asset.status, asset.id, asset.name, asset.type
        FROM asset_group_asset
        WHERE asset_group.campaign = '{PMAX_RN}'
        """,
    ):
        print(
            f"    ag={row.asset_group.id} field={row.asset_group_asset.field_type.name} "
            f"status={row.asset_group_asset.status.name} "
            f"asset={row.asset.id}/{row.asset.type_.name} {row.asset.name}"
        )

    print("  Conversion goals:")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT campaign_conversion_goal.category, campaign_conversion_goal.origin,
               campaign_conversion_goal.biddable
        FROM campaign_conversion_goal
        WHERE campaign_conversion_goal.campaign = '{PMAX_RN}'
        """,
    ):
        g = row.campaign_conversion_goal
        print(f"    {g.category.name} / {g.origin.name} biddable={g.biddable}")


def rename_campaigns(client, customer_id: str) -> None:
    svc = client.get_service("CampaignService")
    ops = []

    # Search: Canada-wide name
    op1 = client.get_type("CampaignOperation")
    op1.update.resource_name = SEARCH_RN
    op1.update.name = "AccounTrust Search – Canada"
    op1.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["name"]))
    ops.append(op1)

    # PMax rename
    op2 = client.get_type("CampaignOperation")
    op2.update.resource_name = PMAX_RN
    op2.update.name = "AccounTrust PMax – Canada"
    op2.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["name"]))
    ops.append(op2)

    try:
        svc.mutate_campaigns(customer_id=customer_id, operations=ops)
        print("Renamed Search -> AccounTrust Search – Canada")
        print("Renamed PMax  -> AccounTrust PMax – Canada")
    except Exception as exc:  # noqa: BLE001
        print(f"Rename failed: {exc}")


def set_campaign_goals(client, customer_id: str) -> None:
    """
    Ensure both campaigns bid on SUBMIT_LEAD_FORM + BOOK_APPOINTMENT from WEBSITE,
    and do not rely on broken pageview alone. CampaignConversionGoal is category+origin.
    """
    svc = client.get_service("CampaignConversionGoalService")
    ga = client.get_service("GoogleAdsService")

    desired = [
        # category, origin, biddable
        ("SUBMIT_LEAD_FORM", "WEBSITE", True),
        ("BOOK_APPOINTMENT", "WEBSITE", True),
        ("SUBMIT_LEAD_FORM", "GOOGLE_HOSTED", True),  # keep for lead form ads
        ("PHONE_CALL_LEAD", "CALL_FROM_ADS", False),  # optional: off unless call tracking ready
    ]

    for campaign_rn, label in ((SEARCH_RN, "Search"), (PMAX_RN, "PMax")):
        existing = {}
        for row in search(
            ga,
            customer_id,
            f"""
            SELECT campaign_conversion_goal.resource_name,
                   campaign_conversion_goal.category,
                   campaign_conversion_goal.origin,
                   campaign_conversion_goal.biddable
            FROM campaign_conversion_goal
            WHERE campaign_conversion_goal.campaign = '{campaign_rn}'
            """,
        ):
            g = row.campaign_conversion_goal
            existing[(g.category.name, g.origin.name)] = g

        ops = []
        for cat, origin, biddable in desired:
            key = (cat, origin)
            if key in existing:
                g = existing[key]
                if g.biddable == biddable:
                    continue
                op = client.get_type("CampaignConversionGoalOperation")
                op.update.resource_name = g.resource_name
                op.update.biddable = biddable
                op.update_mask.CopyFrom(
                    field_mask_pb2.FieldMask(paths=["biddable"])
                )
                ops.append(op)
            else:
                # Create if API allows (resource name format)
                op = client.get_type("CampaignConversionGoalOperation")
                create = op.create
                create.campaign = campaign_rn
                create.category = getattr(
                    client.enums.ConversionActionCategoryEnum, cat
                )
                create.origin = getattr(client.enums.ConversionOriginEnum, origin)
                create.biddable = biddable
                ops.append(op)

        # Disable other biddable goals we don't want (pageview-related categories stay
        # but WEBSITE SUBMIT_LEAD_FORM will now point at primary WEBPAGE actions once
        # the broken CODELESS is demoted from include_in_conversions_metric).
        for (cat, origin), g in existing.items():
            if (cat, origin) in {(d[0], d[1]) for d in desired}:
                continue
            if g.biddable:
                op = client.get_type("CampaignConversionGoalOperation")
                op.update.resource_name = g.resource_name
                op.update.biddable = False
                op.update_mask.CopyFrom(
                    field_mask_pb2.FieldMask(paths=["biddable"])
                )
                ops.append(op)

        if not ops:
            print(f"  {label} conversion goals already OK")
            continue
        try:
            svc.mutate_campaign_conversion_goals(
                customer_id=customer_id, operations=ops
            )
            print(f"  {label}: updated {len(ops)} campaign conversion goal(s)")
        except Exception as exc:  # noqa: BLE001
            print(f"  {label} goal update failed: {exc}")


def main() -> None:
    client, creds = get_client()
    customer_id = creds["customer_id"]
    inspect_search(client, customer_id)
    print()
    inspect_pmax(client, customer_id)
    print("\n=== RENAMES ===")
    rename_campaigns(client, customer_id)
    print("\n=== CAMPAIGN CONVERSION GOALS ===")
    set_campaign_goals(client, customer_id)
    print("\n=== AFTER ===")
    inspect_search(client, customer_id)
    print()
    inspect_pmax(client, customer_id)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
