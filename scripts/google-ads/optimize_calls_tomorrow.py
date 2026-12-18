"""
Call-first Search optimization for AccounTrust (next 24–48h).

Actions (idempotent where practical):
  - Bias budget: Search CA$28 / PMax CA$12
  - Tighten Search geo to Edmonton metro + Alberta (PRESENCE)
  - Pause broad national/provincial Odoo + legacy mixed AG
  - Create/enable local call-driver ad groups (phrase+exact)
  - Ensure call asset + sitelinks + AD_CALL conversion
  - Reinforce junk negatives

Does NOT pause PMax campaign or remove PMax assets.
"""

from __future__ import annotations

import argparse
import sys
from typing import Iterable

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client, micros_from_cad

SEARCH_CAMPAIGN_ID = 24629385744
PMAX_CAMPAIGN_ID = 24628595429

SEARCH_DAILY_CAD = 28.0
PMAX_DAILY_CAD = 12.0

# Verified geo constants (CA)
GEO_KEEP = {
    "Alberta": "geoTargetConstants/20113",
    "Edmonton": "geoTargetConstants/1001808",
    "St. Albert": "geoTargetConstants/1001844",
    "Sherwood Park": "geoTargetConstants/1001841",
    "Spruce Grove": "geoTargetConstants/1001843",
    "Leduc": "geoTargetConstants/1001825",
}

PAUSE_AD_GROUPS = {
    "Odoo Cities",
    "Odoo National Canada",
    "Odoo Provinces",
    "Accounting Services",  # replaced by tighter local AGs
    "Accounting & Odoo – Edmonton",  # legacy mixed
}

FINAL_URL = "https://www.accountrustsvcs.com/en/"
BOOK_URL = "https://www.accountrustsvcs.com/en/book/"
CONTACT_URL = "https://www.accountrustsvcs.com/en/contact/"
ODOO_URL = "https://www.accountrustsvcs.com/en/odoo/"
ACCOUNTING_URL = "https://www.accountrustsvcs.com/en/accounting/"

# High-intent local call drivers only
AD_GROUPS: dict[str, dict] = {
    "Local Accounting Edmonton": {
        "cpc_cad": 4.5,
        "urls": [FINAL_URL, ACCOUNTING_URL, CONTACT_URL, BOOK_URL],
        "phrase": [
            "accountant edmonton",
            "accounting services edmonton",
            "accounting firm edmonton",
            "small business accountant edmonton",
            "business accountant edmonton",
            "accountant near me edmonton",
            "edmonton accountant",
            "edmonton accounting firm",
            "accountant alberta",
        ],
        "exact": [
            "accountant edmonton",
            "accounting services edmonton",
            "accounting firm edmonton",
            "small business accountant edmonton",
            "edmonton accountant",
        ],
        "headlines": [
            "AccounTrust Edmonton",
            "Call Our Accountants",
            "Edmonton Accounting Firm",
            "Small Business Accounting",
            "Talk to AccounTrust",
            "Local Edmonton Accountants",
            "Book a Consultation",
            "Canadian Tax & Books",
            "Trusted Local Firm",
            "Accounting Help Nearby",
            "Phone Us Today",
            "AccounTrust Services",
            "Speak With Our Team",
            "Get Accounting Help",
            "Edmonton Business Books",
        ],
        "descriptions": [
            "Edmonton accountants for small business. Call AccounTrust or book online today.",
            "Local accounting help with clear answers. Reach our Edmonton team for a consult.",
            "Books, tax and advice from AccounTrust in Edmonton, Alberta.",
            "Ready to talk? Call now or book a consultation on our site.",
        ],
    },
    "Local Tax Bookkeeping Edmonton": {
        "cpc_cad": 4.5,
        "urls": [FINAL_URL, ACCOUNTING_URL, CONTACT_URL, BOOK_URL],
        "phrase": [
            "bookkeeping edmonton",
            "bookkeeper edmonton",
            "tax accountant edmonton",
            "corporate tax edmonton",
            "t2 corporate tax edmonton",
            "personal tax edmonton",
            "payroll edmonton",
            "gst filing edmonton",
            "tax preparation edmonton",
            "bookkeeping services edmonton",
            "corporate tax returns edmonton",
            "payroll services edmonton",
        ],
        "exact": [
            "bookkeeping edmonton",
            "tax accountant edmonton",
            "corporate tax edmonton",
            "payroll edmonton",
            "gst filing edmonton",
        ],
        "headlines": [
            "Edmonton Bookkeeping",
            "Tax Accountant Edmonton",
            "T2 Corporate Tax Help",
            "Payroll & GST Filing",
            "Call AccounTrust Now",
            "Bookkeeping You Trust",
            "Personal & Corp Tax",
            "Talk to Our Tax Team",
            "AccounTrust Edmonton",
            "File With Confidence",
            "Book a Tax Consult",
            "Local Tax Specialists",
            "GST/HST Filing Help",
            "Speak With AccounTrust",
            "Call Our Edmonton Team",
        ],
        "descriptions": [
            "Bookkeeping, payroll, T1/T2 and GST filing for Edmonton businesses.",
            "Need tax help fast? Call AccounTrust at 780-652-6097 or book online.",
            "Corporate and personal tax prep from a local Edmonton accounting team.",
            "Clear books and on-time filings. Contact AccounTrust Services today.",
        ],
    },
    "Odoo Edmonton Alberta": {
        "cpc_cad": 5.5,
        "urls": [FINAL_URL, ODOO_URL, CONTACT_URL, BOOK_URL],
        "phrase": [
            "odoo edmonton",
            "odoo consultant edmonton",
            "odoo implementation edmonton",
            "odoo partner edmonton",
            "odoo alberta",
            "odoo implementation alberta",
            "odoo consultant alberta",
            "odoo partner alberta",
            "odoo erp edmonton",
            "odoo support edmonton",
        ],
        "exact": [
            "odoo edmonton",
            "odoo consultant edmonton",
            "odoo implementation edmonton",
            "odoo alberta",
            "odoo implementation alberta",
        ],
        "headlines": [
            "Odoo Edmonton Experts",
            "Odoo Alberta Partner",
            "Call About Odoo Setup",
            "Odoo Implementation",
            "AccounTrust Odoo Team",
            "ERP + Accounting",
            "Odoo Consultant Local",
            "Book Odoo Consult",
            "Migrate to Odoo",
            "Odoo Support Alberta",
            "Talk to Our Odoo Pros",
            "Canadian Odoo Help",
            "Odoo Done Right",
            "Call AccounTrust",
            "Odoo for Your Business",
        ],
        "descriptions": [
            "Odoo implementation by accountants who know Canadian books. Call today.",
            "Edmonton & Alberta Odoo setup, migration and support. Phone 780-652-6097.",
            "One team for Odoo ERP and accounting. Book a consult with AccounTrust.",
            "Ready to implement Odoo? Talk to AccounTrust Services in Edmonton.",
        ],
    },
}

EXTRA_NEGATIVES: list[tuple[str, str]] = [
    ("remote job", "PHRASE"),
    ("work from home", "PHRASE"),
    ("how to", "PHRASE"),
    ("what is odoo", "PHRASE"),
    ("odoo tutorial", "PHRASE"),
    ("odoo free", "PHRASE"),
    ("odoo download", "PHRASE"),
    ("odoo github", "PHRASE"),
    ("accounting jokes", "PHRASE"),
    ("quiz", "PHRASE"),
]

SITELINKS = [
    {
        "text": "Call / Contact Us",
        "desc1": "Speak with AccounTrust",
        "desc2": "Edmonton accounting team",
        "url": CONTACT_URL,
    },
    {
        "text": "Book a Consultation",
        "desc1": "Pick a time online",
        "desc2": "Fast local response",
        "url": BOOK_URL,
    },
    {
        "text": "Accounting Services",
        "desc1": "Books, payroll & tax",
        "desc2": "Edmonton small business",
        "url": ACCOUNTING_URL,
    },
    {
        "text": "Odoo Implementation",
        "desc1": "ERP setup & support",
        "desc2": "Alberta Odoo experts",
        "url": ODOO_URL,
    },
]


def ga_err(ex: GoogleAdsException) -> str:
    parts = [e.message for e in ex.failure.errors]
    return "; ".join(parts) if parts else str(ex)


def _asset_text(client, text: str):
    asset = client.get_type("AdTextAsset")
    asset.text = text
    return asset


def _match_enum(client, name: str):
    return getattr(client.enums.KeywordMatchTypeEnum, name)


def _set_budget(client, customer_id: str, campaign_id: int, amount_cad: float) -> str:
    ga = client.get_service("GoogleAdsService")
    budget_resource = None
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign.id, campaign.campaign_budget, campaign_budget.amount_micros
          FROM campaign WHERE campaign.id = {campaign_id}
        """,
    ):
        budget_resource = row.campaign.campaign_budget
        old = row.campaign_budget.amount_micros / 1e6
    if not budget_resource:
        raise RuntimeError(f"No budget for campaign {campaign_id}")

    svc = client.get_service("CampaignBudgetService")
    op = client.get_type("CampaignBudgetOperation")
    b = op.update
    b.resource_name = budget_resource
    b.amount_micros = micros_from_cad(amount_cad)
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["amount_micros"]))
    svc.mutate_campaign_budgets(customer_id=customer_id, operations=[op])
    return f"campaign {campaign_id}: CA${old:.2f} → CA${amount_cad:.2f}/day"


def _set_geo_presence(client, customer_id: str, campaign_id: int) -> str:
    svc = client.get_service("CampaignService")
    op = client.get_type("CampaignOperation")
    c = op.update
    c.resource_name = client.get_service("CampaignService").campaign_path(
        customer_id, campaign_id
    )
    c.geo_target_type_setting.positive_geo_target_type = (
        client.enums.PositiveGeoTargetTypeEnum.PRESENCE
    )
    c.geo_target_type_setting.negative_geo_target_type = (
        client.enums.NegativeGeoTargetTypeEnum.PRESENCE
    )
    op.update_mask.CopyFrom(
        field_mask_pb2.FieldMask(
            paths=[
                "geo_target_type_setting.positive_geo_target_type",
                "geo_target_type_setting.negative_geo_target_type",
            ]
        )
    )
    svc.mutate_campaigns(customer_id=customer_id, operations=[op])
    return "positive geo = PRESENCE (people in/regularly in location)"


def _replace_search_geos(client, customer_id: str, campaign_id: int) -> str:
    ga = client.get_service("GoogleAdsService")
    campaign_resource = client.get_service("CampaignService").campaign_path(
        customer_id, campaign_id
    )
    keep_set = set(GEO_KEEP.values())
    svc = client.get_service("CampaignCriterionService")

    have: set[str] = set()
    remove_ops = []
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign_criterion.resource_name,
                 campaign_criterion.location.geo_target_constant,
                 campaign_criterion.negative
          FROM campaign_criterion
          WHERE campaign.id = {campaign_id}
            AND campaign_criterion.type = 'LOCATION'
        """,
    ):
        geo = row.campaign_criterion.location.geo_target_constant
        if row.campaign_criterion.negative:
            continue
        if geo in keep_set:
            have.add(geo)
            continue
        op = client.get_type("CampaignCriterionOperation")
        op.remove = row.campaign_criterion.resource_name
        remove_ops.append(op)

    if remove_ops:
        for i in range(0, len(remove_ops), 100):
            svc.mutate_campaign_criteria(
                customer_id=customer_id, operations=remove_ops[i : i + 100]
            )

    add_ops = []
    for geo in keep_set:
        if geo in have:
            continue
        op = client.get_type("CampaignCriterionOperation")
        crit = op.create
        crit.campaign = campaign_resource
        crit.location.geo_target_constant = geo
        add_ops.append(op)
    if add_ops:
        svc.mutate_campaign_criteria(customer_id=customer_id, operations=add_ops)

    return (
        f"removed {len(remove_ops)} non-local geos; added {len(add_ops)}; "
        f"keep={', '.join(GEO_KEEP)}"
    )


def _set_ad_group_status(client, customer_id: str, resource: str, enable: bool) -> None:
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ag = op.update
    ag.resource_name = resource
    ag.status = (
        client.enums.AdGroupStatusEnum.ENABLED
        if enable
        else client.enums.AdGroupStatusEnum.PAUSED
    )
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
    svc.mutate_ad_groups(customer_id=customer_id, operations=[op])


def _existing_ad_groups(ga, customer_id: str, campaign_id: int) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group.id, ad_group.name, ad_group.resource_name, ad_group.status
          FROM ad_group WHERE campaign.id = {campaign_id}
        """,
    ):
        out[row.ad_group.name] = (
            row.ad_group.resource_name,
            row.ad_group.status.name,
        )
    return out


def _create_ad_group(
    client, customer_id: str, campaign_resource: str, name: str, cpc_cad: float
) -> str:
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ag = op.create
    ag.name = name
    ag.campaign = campaign_resource
    ag.status = client.enums.AdGroupStatusEnum.ENABLED
    ag.type_ = client.enums.AdGroupTypeEnum.SEARCH_STANDARD
    ag.cpc_bid_micros = micros_from_cad(cpc_cad)
    resp = svc.mutate_ad_groups(customer_id=customer_id, operations=[op])
    return resp.results[0].resource_name


def _update_ad_group_cpc(client, customer_id: str, resource: str, cpc_cad: float) -> None:
    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ag = op.update
    ag.resource_name = resource
    ag.cpc_bid_micros = micros_from_cad(cpc_cad)
    ag.status = client.enums.AdGroupStatusEnum.ENABLED
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["cpc_bid_micros", "status"]))
    svc.mutate_ad_groups(customer_id=customer_id, operations=[op])


def _existing_keywords(ga, customer_id: str, campaign_id: int) -> set[tuple[str, str, str]]:
    out: set[tuple[str, str, str]] = set()
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group.name, ad_group_criterion.keyword.text,
                 ad_group_criterion.keyword.match_type
          FROM ad_group_criterion
          WHERE campaign.id = {campaign_id}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
        """,
    ):
        out.add(
            (
                row.ad_group.name,
                row.ad_group_criterion.keyword.match_type.name,
                row.ad_group_criterion.keyword.text.lower(),
            )
        )
    return out


def _add_keywords(
    client,
    customer_id: str,
    ad_group_resource: str,
    ad_group_name: str,
    phrase: Iterable[str],
    exact: Iterable[str],
    existing: set[tuple[str, str, str]],
) -> int:
    svc = client.get_service("AdGroupCriterionService")
    ops = []
    added = 0
    for text, mt in [(t, "PHRASE") for t in phrase] + [(t, "EXACT") for t in exact]:
        key = (ad_group_name, mt, text.lower())
        if key in existing:
            continue
        op = client.get_type("AdGroupCriterionOperation")
        crit = op.create
        crit.ad_group = ad_group_resource
        crit.status = client.enums.AdGroupCriterionStatusEnum.ENABLED
        crit.keyword.text = text
        crit.keyword.match_type = _match_enum(client, mt)
        ops.append(op)
        existing.add(key)
        added += 1
    for i in range(0, len(ops), 100):
        chunk = ops[i : i + 100]
        if chunk:
            svc.mutate_ad_group_criteria(customer_id=customer_id, operations=chunk)
    return added


def _ensure_rsa(
    client,
    customer_id: str,
    ga,
    campaign_id: int,
    ad_group_resource: str,
    ad_group_name: str,
    headlines: list[str],
    descriptions: list[str],
    urls: list[str],
) -> str:
    safe_name = ad_group_name.replace("'", "\\'")
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group_ad.ad.id
          FROM ad_group_ad
          WHERE campaign.id = {campaign_id}
            AND ad_group.name = '{safe_name}'
            AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
            AND ad_group_ad.status != 'REMOVED'
          LIMIT 1
        """,
    ):
        return "RSA exists"

    for h in headlines:
        if len(h) > 30:
            raise ValueError(f"Headline too long ({len(h)}): {h!r}")
    for d in descriptions:
        if len(d) > 90:
            raise ValueError(f"Description too long ({len(d)}): {d!r}")

    svc = client.get_service("AdGroupAdService")
    op = client.get_type("AdGroupAdOperation")
    aga = op.create
    aga.ad_group = ad_group_resource
    aga.status = client.enums.AdGroupAdStatusEnum.ENABLED
    ad = aga.ad
    ad.final_urls.extend(urls)
    for h in headlines[:15]:
        ad.responsive_search_ad.headlines.append(_asset_text(client, h))
    for d in descriptions[:4]:
        ad.responsive_search_ad.descriptions.append(_asset_text(client, d))
    svc.mutate_ad_group_ads(customer_id=customer_id, operations=[op])
    return "RSA created"


def _existing_negatives(ga, customer_id: str, campaign_id: int) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign_criterion.keyword.text,
                 campaign_criterion.keyword.match_type
          FROM campaign_criterion
          WHERE campaign.id = {campaign_id}
            AND campaign_criterion.type = 'KEYWORD'
            AND campaign_criterion.negative = TRUE
        """,
    ):
        out.add(
            (
                row.campaign_criterion.keyword.match_type.name,
                row.campaign_criterion.keyword.text.lower(),
            )
        )
    return out


def _add_negatives(
    client, customer_id: str, campaign_resource: str, existing: set[tuple[str, str]]
) -> int:
    svc = client.get_service("CampaignCriterionService")
    ops = []
    for text, mt in EXTRA_NEGATIVES:
        key = (mt, text.lower())
        if key in existing:
            continue
        op = client.get_type("CampaignCriterionOperation")
        crit = op.create
        crit.campaign = campaign_resource
        crit.negative = True
        crit.keyword.text = text
        crit.keyword.match_type = _match_enum(client, mt)
        ops.append(op)
        existing.add(key)
    if ops:
        svc.mutate_campaign_criteria(customer_id=customer_id, operations=ops)
    return len(ops)


def _ensure_call_asset(client, customer_id: str, campaign_id: int, campaign_resource: str, ga) -> str:
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign_asset.resource_name, campaign_asset.status,
                 asset.call_asset.phone_number
          FROM campaign_asset
          WHERE campaign.id = {campaign_id}
            AND campaign_asset.field_type = 'CALL'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        status = row.campaign_asset.status.name
        phone = row.asset.call_asset.phone_number
        if status != "ENABLED":
            # re-enable
            svc = client.get_service("CampaignAssetService")
            op = client.get_type("CampaignAssetOperation")
            link = op.update
            link.resource_name = row.campaign_asset.resource_name
            link.status = client.enums.AssetLinkStatusEnum.ENABLED
            op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
            svc.mutate_campaign_assets(customer_id=customer_id, operations=[op])
            return f"re-enabled call asset {phone}"
        return f"call asset OK ({phone}, ENABLED)"

    asset_svc = client.get_service("AssetService")
    aop = client.get_type("AssetOperation")
    asset = aop.create
    asset.name = "AccounTrust Phone"
    asset.type_ = client.enums.AssetTypeEnum.CALL
    asset.call_asset.country_code = "CA"
    asset.call_asset.phone_number = "7806526097"
    aresp = asset_svc.mutate_assets(customer_id=customer_id, operations=[aop])
    asset_resource = aresp.results[0].resource_name

    ca_svc = client.get_service("CampaignAssetService")
    ca_op = client.get_type("CampaignAssetOperation")
    link = ca_op.create
    link.campaign = campaign_resource
    link.asset = asset_resource
    link.field_type = client.enums.AssetFieldTypeEnum.CALL
    ca_svc.mutate_campaign_assets(customer_id=customer_id, operations=[ca_op])
    return "created + linked call asset 7806526097"


def _ensure_sitelinks(client, customer_id: str, campaign_id: int, campaign_resource: str, ga) -> str:
    existing_texts: set[str] = set()
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT asset.sitelink_asset.link_text, campaign_asset.status
          FROM campaign_asset
          WHERE campaign.id = {campaign_id}
            AND campaign_asset.field_type = 'SITELINK'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        existing_texts.add(row.asset.sitelink_asset.link_text.lower())

    asset_svc = client.get_service("AssetService")
    ca_svc = client.get_service("CampaignAssetService")
    created = 0
    for sl in SITELINKS:
        if sl["text"].lower() in existing_texts:
            continue
        aop = client.get_type("AssetOperation")
        asset = aop.create
        asset.name = f"Sitelink – {sl['text']}"
        asset.type_ = client.enums.AssetTypeEnum.SITELINK
        asset.final_urls.append(sl["url"])
        asset.sitelink_asset.link_text = sl["text"]
        asset.sitelink_asset.description1 = sl["desc1"]
        asset.sitelink_asset.description2 = sl["desc2"]
        aresp = asset_svc.mutate_assets(customer_id=customer_id, operations=[aop])

        ca_op = client.get_type("CampaignAssetOperation")
        link = ca_op.create
        link.campaign = campaign_resource
        link.asset = aresp.results[0].resource_name
        link.field_type = client.enums.AssetFieldTypeEnum.SITELINK
        ca_svc.mutate_campaign_assets(customer_id=customer_id, operations=[ca_op])
        created += 1
    return f"sitelinks created={created}, already={len(existing_texts)}"


def _ensure_ad_call_conversion(client, customer_id: str) -> str:
    ga = client.get_service("GoogleAdsService")
    for row in ga.search(
        customer_id=customer_id,
        query="""
          SELECT conversion_action.name, conversion_action.type, conversion_action.status
          FROM conversion_action
          WHERE conversion_action.type = 'AD_CALL'
            AND conversion_action.status != 'REMOVED'
        """,
    ):
        return f"AD_CALL exists: {row.conversion_action.name} ({row.conversion_action.status.name})"

    svc = client.get_service("ConversionActionService")
    op = client.get_type("ConversionActionOperation")
    ca = op.create
    ca.name = "AccounTrust – Calls from ads"
    ca.type_ = client.enums.ConversionActionTypeEnum.AD_CALL
    ca.category = client.enums.ConversionActionCategoryEnum.PHONE_CALL_LEAD
    ca.status = client.enums.ConversionActionStatusEnum.ENABLED
    ca.primary_for_goal = True
    ca.phone_call_duration_seconds = 30
    ca.counting_type = client.enums.ConversionActionCountingTypeEnum.ONE_PER_CLICK
    ca.value_settings.default_value = 75.0
    ca.value_settings.default_currency_code = "CAD"
    ca.value_settings.always_use_default_value = True
    try:
        resp = svc.mutate_conversion_actions(customer_id=customer_id, operations=[op])
        return f"created AD_CALL {resp.results[0].resource_name}"
    except GoogleAdsException as ex:
        return f"AD_CALL create skipped: {ga_err(ex)}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print plan only; no mutations",
    )
    args = parser.parse_args()

    # Validate RSA lengths early
    for name, cfg in AD_GROUPS.items():
        for h in cfg["headlines"]:
            if len(h) > 30:
                raise SystemExit(f"Headline too long in {name}: {h!r} ({len(h)})")
        for d in cfg["descriptions"]:
            if len(d) > 90:
                raise SystemExit(f"Description too long in {name}: {d!r} ({len(d)})")

    client, creds = get_client()
    customer_id = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    campaign_resource = client.get_service("CampaignService").campaign_path(
        customer_id, SEARCH_CAMPAIGN_ID
    )

    print("=== Calls-tomorrow optimize ===")
    print(f"customer={customer_id} dry_run={args.dry_run}")
    print(f"Budget target: Search CA${SEARCH_DAILY_CAD} / PMax CA${PMAX_DAILY_CAD}")

    if args.dry_run:
        print("Would pause:", sorted(PAUSE_AD_GROUPS))
        print("Would enable AGs:", list(AD_GROUPS))
        print("Would keep geos:", GEO_KEEP)
        return

    # 1) Budgets
    try:
        print("Budget Search:", _set_budget(client, customer_id, SEARCH_CAMPAIGN_ID, SEARCH_DAILY_CAD))
    except GoogleAdsException as ex:
        print("Budget Search FAILED:", ga_err(ex))
    try:
        print("Budget PMax:", _set_budget(client, customer_id, PMAX_CAMPAIGN_ID, PMAX_DAILY_CAD))
    except GoogleAdsException as ex:
        print("Budget PMax FAILED:", ga_err(ex))

    # 2) Geo presence + replace locations
    try:
        print("Geo type:", _set_geo_presence(client, customer_id, SEARCH_CAMPAIGN_ID))
    except GoogleAdsException as ex:
        print("Geo type FAILED:", ga_err(ex))
    try:
        print("Geo locations:", _replace_search_geos(client, customer_id, SEARCH_CAMPAIGN_ID))
    except GoogleAdsException as ex:
        print("Geo locations FAILED:", ga_err(ex))

    # 3) Pause broad AGs
    ad_groups = _existing_ad_groups(ga, customer_id, SEARCH_CAMPAIGN_ID)
    for name in PAUSE_AD_GROUPS:
        if name in ad_groups:
            resource, status = ad_groups[name]
            if status != "PAUSED":
                try:
                    _set_ad_group_status(client, customer_id, resource, enable=False)
                    print(f"Paused AG: {name}")
                except GoogleAdsException as ex:
                    print(f"Pause {name} FAILED:", ga_err(ex))
            else:
                print(f"Already paused: {name}")
        else:
            print(f"AG not found (skip pause): {name}")

    # 4) Create/enable local AGs + keywords + RSA
    existing_kw = _existing_keywords(ga, customer_id, SEARCH_CAMPAIGN_ID)
    ad_groups = _existing_ad_groups(ga, customer_id, SEARCH_CAMPAIGN_ID)
    for name, cfg in AD_GROUPS.items():
        if name in ad_groups:
            resource, _ = ad_groups[name]
            try:
                _update_ad_group_cpc(client, customer_id, resource, cfg["cpc_cad"])
                print(f"Enabled/updated AG: {name} (cpc={cfg['cpc_cad']})")
            except GoogleAdsException as ex:
                print(f"Update AG {name} FAILED:", ga_err(ex))
                continue
        else:
            try:
                resource = _create_ad_group(
                    client, customer_id, campaign_resource, name, cfg["cpc_cad"]
                )
                ad_groups[name] = (resource, "ENABLED")
                print(f"Created AG: {name}")
            except GoogleAdsException as ex:
                print(f"Create AG {name} FAILED:", ga_err(ex))
                continue

        try:
            n = _add_keywords(
                client,
                customer_id,
                resource,
                name,
                cfg["phrase"],
                cfg["exact"],
                existing_kw,
            )
            print(f"  keywords +{n}")
        except GoogleAdsException as ex:
            print(f"  keywords FAILED:", ga_err(ex))

        try:
            msg = _ensure_rsa(
                client,
                customer_id,
                ga,
                SEARCH_CAMPAIGN_ID,
                resource,
                name,
                cfg["headlines"],
                cfg["descriptions"],
                cfg["urls"],
            )
            print(f"  {msg}")
        except GoogleAdsException as ex:
            print(f"  RSA FAILED:", ga_err(ex))
        except ValueError as ex:
            print(f"  RSA validation FAILED:", ex)

    # 5) Negatives, call asset, sitelinks, call conversion
    try:
        existing_neg = _existing_negatives(ga, customer_id, SEARCH_CAMPAIGN_ID)
        n = _add_negatives(client, customer_id, campaign_resource, existing_neg)
        print(f"Extra negatives +{n}")
    except GoogleAdsException as ex:
        print("Negatives FAILED:", ga_err(ex))

    try:
        print("Call asset:", _ensure_call_asset(client, customer_id, SEARCH_CAMPAIGN_ID, campaign_resource, ga))
    except GoogleAdsException as ex:
        print("Call asset FAILED:", ga_err(ex))

    try:
        print("Sitelinks:", _ensure_sitelinks(client, customer_id, SEARCH_CAMPAIGN_ID, campaign_resource, ga))
    except GoogleAdsException as ex:
        print("Sitelinks FAILED:", ga_err(ex))

    try:
        print("Call conversion:", _ensure_ad_call_conversion(client, customer_id))
    except GoogleAdsException as ex:
        print("Call conversion FAILED:", ga_err(ex))

    # Final snapshot
    print("\n=== Post-change snapshot ===")
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign.id, campaign.name, campaign.status,
                 campaign_budget.amount_micros,
                 campaign.geo_target_type_setting.positive_geo_target_type
          FROM campaign WHERE campaign.id IN ({SEARCH_CAMPAIGN_ID}, {PMAX_CAMPAIGN_ID})
        """,
    ):
        print(
            f"{row.campaign.id} | {row.campaign.name} | {row.campaign.status.name} | "
            f"CA${row.campaign_budget.amount_micros/1e6:.2f}/day | "
            f"geo={row.campaign.geo_target_type_setting.positive_geo_target_type.name}"
        )

    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group.name, ad_group.status
          FROM ad_group WHERE campaign.id = {SEARCH_CAMPAIGN_ID}
          ORDER BY ad_group.name
        """,
    ):
        print(f"  AG {row.ad_group.status.name}: {row.ad_group.name}")

    print("\nDone. Keyword Planner API still needs Basic+ access for true CPC volumes.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
