"""
Autonomous finish-pass: waste control + deep audit for AccounTrust Search/PMax.
Does NOT pause campaigns. Pauses legacy Edmonton-only ad group if still ENABLED.
"""
from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client

CUSTOMER = "9092212786"
SEARCH_ID = 24629385744
PMAX_ID = 24628595429
SEARCH_RN = f"customers/{CUSTOMER}/campaigns/{SEARCH_ID}"
EDMONTON_AG_ID = 211319489948  # Accounting & Odoo – Edmonton (legacy)
EDMONTON_AG_RN = f"customers/{CUSTOMER}/adGroups/{EDMONTON_AG_ID}"

BRAND_SAFE_NEGATIVES = [
    "free",
    "diy",
    "template",
    "course",
    "salary",
    "job",
    "jobs",
    "hiring",
    "career",
    "careers",
    "internship",
    "reddit",
    "glassdoor",
    "indeed",
    "craigslist",
    "cheap",
    "torrent",
    "pirate",
    "crack",
    "login",
    "password",
]


def ga_errors(ex: GoogleAdsException) -> str:
    return "; ".join(e.message for e in ex.failure.errors)


def search(ga, customer_id: str, query: str):
    return list(ga.search(customer_id=customer_id, query=query))


def audit_geo(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    canada_rn = "geoTargetConstants/2124"

    def list_locations(campaign_id: int, label: str) -> list[str]:
        print(f"=== Campaign geo ({label}) ===")
        rows = search(
            ga,
            customer_id,
            f"""
            SELECT campaign_criterion.location.geo_target_constant,
                   campaign_criterion.negative,
                   campaign_criterion.status
            FROM campaign_criterion
            WHERE campaign.id = {campaign_id}
              AND campaign_criterion.type = LOCATION
              AND campaign_criterion.status != REMOVED
            """,
        )
        rns: list[str] = []
        for row in rows:
            rn = row.campaign_criterion.location.geo_target_constant
            neg = "NEG" if row.campaign_criterion.negative else "POS"
            print(f"  [{neg}] {rn}")
            if not row.campaign_criterion.negative:
                rns.append(rn)
        return rns

    search_locs = list_locations(SEARCH_ID, "Search")
    if canada_rn in search_locs:
        print("  OK: Canada country targeting present")
    else:
        print("  WARNING: Canada country geo missing — adding")
        svc = client.get_service("CampaignCriterionService")
        op = client.get_type("CampaignCriterionOperation")
        crit = op.create
        crit.campaign = SEARCH_RN
        crit.location.geo_target_constant = canada_rn
        try:
            svc.mutate_campaign_criteria(customer_id=customer_id, operations=[op])
            print("  Added Canada geo")
        except GoogleAdsException as ex:
            print(f"  Add Canada failed: {ga_errors(ex)}")

    pmax_locs = list_locations(PMAX_ID, "PMax")
    if canada_rn in pmax_locs:
        print("  OK: Canada country targeting present on PMax")
    else:
        print("  WARNING: PMax missing Canada country geo")


def audit_negatives(client, customer_id: str) -> set[str]:
    ga = client.get_service("GoogleAdsService")
    print("=== Campaign negative keywords (Search) ===")
    existing: set[str] = set()
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT campaign_criterion.keyword.text,
               campaign_criterion.keyword.match_type,
               campaign_criterion.negative
        FROM campaign_criterion
        WHERE campaign.id = {SEARCH_ID}
          AND campaign_criterion.type = KEYWORD
          AND campaign_criterion.negative = TRUE
          AND campaign_criterion.status != REMOVED
        """,
    ):
        text = row.campaign_criterion.keyword.text.lower()
        existing.add(text)
        print(
            f"  - {row.campaign_criterion.keyword.text} "
            f"({row.campaign_criterion.keyword.match_type.name})"
        )
    if not existing:
        print("  (none)")
    return existing


def ensure_brand_safe_negatives(client, customer_id: str, existing: set[str]) -> None:
    missing = [n for n in BRAND_SAFE_NEGATIVES if n.lower() not in existing]
    if not missing:
        print("=== Brand-safe negatives: already present ===")
        return
    print(f"=== Adding {len(missing)} brand-safe negatives ===")
    svc = client.get_service("CampaignCriterionService")
    ops = []
    for text in missing:
        op = client.get_type("CampaignCriterionOperation")
        crit = op.create
        crit.campaign = SEARCH_RN
        crit.negative = True
        crit.keyword.text = text
        crit.keyword.match_type = client.enums.KeywordMatchTypeEnum.BROAD
        ops.append(op)
    try:
        svc.mutate_campaign_criteria(customer_id=customer_id, operations=ops)
        print(f"  Added: {', '.join(missing)}")
    except GoogleAdsException as ex:
        print(f"  Add negatives failed: {ga_errors(ex)}")


def pause_legacy_edmonton_ad_group(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    rows = search(
        ga,
        customer_id,
        f"""
        SELECT ad_group.id, ad_group.name, ad_group.status
        FROM ad_group
        WHERE ad_group.id = {EDMONTON_AG_ID}
        """,
    )
    if not rows:
        print("=== Legacy Edmonton AG: not found ===")
        return
    ag = rows[0].ad_group
    print(f"=== Legacy Edmonton AG: {ag.id} {ag.name} status={ag.status.name} ===")
    if ag.status.name == "PAUSED":
        print("  Already paused — OK")
        return
    if ag.status.name == "REMOVED":
        print("  Removed — OK")
        return
    # Pause to reduce cannibalization with Accounting Services / Odoo Cities
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    op.update.resource_name = EDMONTON_AG_RN
    op.update.status = client.enums.AdGroupStatusEnum.PAUSED
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
    try:
        svc.mutate_ad_groups(customer_id=customer_id, operations=[op])
        print("  PAUSED (legacy Edmonton-only; covered by themed ad groups)")
    except GoogleAdsException as ex:
        print(f"  Pause failed: {ga_errors(ex)}")


def demote_customer_phone_goal(client, customer_id: str) -> None:
    """Phone call leads shouldn't drive Maximize Conversions until call tracking is ready."""
    ga = client.get_service("GoogleAdsService")
    svc = client.get_service("CustomerConversionGoalService")
    print("=== Customer conversion goals ===")
    for row in search(
        ga,
        customer_id,
        """
        SELECT customer_conversion_goal.resource_name,
               customer_conversion_goal.category,
               customer_conversion_goal.origin,
               customer_conversion_goal.biddable
        FROM customer_conversion_goal
        """,
    ):
        g = row.customer_conversion_goal
        print(f"  {g.category.name}/{g.origin.name} biddable={g.biddable}")
        if (
            g.category.name == "PHONE_CALL_LEAD"
            and g.origin.name == "CALL_FROM_ADS"
            and g.biddable
        ):
            op = client.get_type("CustomerConversionGoalOperation")
            op.update.resource_name = g.resource_name
            op.update.biddable = False
            op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["biddable"]))
            try:
                svc.mutate_customer_conversion_goals(
                    customer_id=customer_id, operations=[op]
                )
                print("  Demoted PHONE_CALL_LEAD/CALL_FROM_ADS to non-biddable")
            except GoogleAdsException as ex:
                print(f"  Demote phone goal failed: {ga_errors(ex)}")


def ensure_call_asset(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    print("=== Call assets linked to Search ===")
    found = False
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT campaign.id, campaign_asset.asset, campaign_asset.field_type,
               campaign_asset.status, asset.call_asset.phone_number,
               asset.call_asset.country_code
        FROM campaign_asset
        WHERE campaign.id = {SEARCH_ID}
          AND campaign_asset.field_type = CALL
          AND campaign_asset.status != REMOVED
        """,
    ):
        found = True
        a = row.asset.call_asset
        print(
            f"  {row.campaign_asset.status.name} "
            f"+{a.country_code} {a.phone_number} field={row.campaign_asset.field_type.name}"
        )
    if found:
        return

    print("  Missing — creating call asset 780-652-6097 and linking to Search")
    asset_svc = client.get_service("AssetService")
    camp_asset_svc = client.get_service("CampaignAssetService")
    asset_op = client.get_type("AssetOperation")
    asset = asset_op.create
    asset.name = "AccounTrust phone"
    asset.call_asset.country_code = "CA"
    asset.call_asset.phone_number = "7806526097"
    try:
        resp = asset_svc.mutate_assets(customer_id=customer_id, operations=[asset_op])
        asset_rn = resp.results[0].resource_name
        link_op = client.get_type("CampaignAssetOperation")
        link = link_op.create
        link.campaign = SEARCH_RN
        link.asset = asset_rn
        link.field_type = client.enums.AssetFieldTypeEnum.CALL
        camp_asset_svc.mutate_campaign_assets(
            customer_id=customer_id, operations=[link_op]
        )
        print(f"  Linked call asset {asset_rn}")
    except GoogleAdsException as ex:
        print(f"  Call asset create/link failed: {ga_errors(ex)}")


def audit_custom_goal_config(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    print("=== Custom conversion goal + campaign config ===")
    for row in search(
        ga,
        customer_id,
        """
        SELECT custom_conversion_goal.id, custom_conversion_goal.name,
               custom_conversion_goal.status, custom_conversion_goal.conversion_actions
        FROM custom_conversion_goal
        """,
    ):
        g = row.custom_conversion_goal
        print(
            f"  goal {g.id} {g.name} {g.status.name} actions={list(g.conversion_actions)}"
        )
    for campaign_rn, label in (
        (SEARCH_RN, "Search"),
        (f"customers/{CUSTOMER}/campaigns/{PMAX_ID}", "PMax"),
    ):
        for row in search(
            ga,
            customer_id,
            f"""
            SELECT conversion_goal_campaign_config.goal_config_level,
                   conversion_goal_campaign_config.custom_conversion_goal
            FROM conversion_goal_campaign_config
            WHERE conversion_goal_campaign_config.campaign = '{campaign_rn}'
            """,
        ):
            cfg = row.conversion_goal_campaign_config
            print(
                f"  {label}: level={cfg.goal_config_level.name} "
                f"custom={cfg.custom_conversion_goal}"
            )


def audit_ad_groups(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    print("=== Search ad groups (final) ===")
    for row in search(
        ga,
        customer_id,
        f"""
        SELECT ad_group.id, ad_group.name, ad_group.status
        FROM ad_group
        WHERE campaign.id = {SEARCH_ID}
          AND ad_group.status != REMOVED
        ORDER BY ad_group.name
        """,
    ):
        print(f"  {row.ad_group.id} | {row.ad_group.name} | {row.ad_group.status.name}")


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    audit_custom_goal_config(client, cid)
    demote_customer_phone_goal(client, cid)
    audit_geo(client, cid)
    existing = audit_negatives(client, cid)
    ensure_brand_safe_negatives(client, cid, existing)
    pause_legacy_edmonton_ad_group(client, cid)
    ensure_call_asset(client, cid)
    audit_ad_groups(client, cid)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
