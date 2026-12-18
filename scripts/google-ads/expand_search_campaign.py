"""
Expand AccounTrust Search campaign 24629385744:
  - Multiple themed ad groups + phrase/exact keywords
  - Campaign-level negative keywords
  - Stronger RSAs per ad group
  - Call asset (phone)
  - Ensure Canada geo
  - Optionally enable campaign

Idempotent where practical: skips existing ad groups / keywords / negatives by text.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Iterable

from lib import get_client, micros_from_cad

SEARCH_CAMPAIGN_ID = 24629385744
GEO_CANADA = "geoTargetConstants/2124"
# Major metros (Canada already covers; adds explicit presence for reporting)
GEO_EXTRA = [
    "geoTargetConstants/1002192",  # Edmonton
    "geoTargetConstants/1002191",  # Calgary
    "geoTargetConstants/1002065",  # Toronto
    "geoTargetConstants/1002413",  # Vancouver
    "geoTargetConstants/1002275",  # Montreal
    "geoTargetConstants/1002265",  # Ottawa
    "geoTargetConstants/1002340",  # Winnipeg
    "geoTargetConstants/1002302",  # Halifax
]

PHONE = "7806526097"  # E.164-ish digits for Canada; display formatted separately
PHONE_COUNTRY = "CA"

FINAL_URL = os.getenv("GOOGLE_ADS_FINAL_URL", "https://www.accountrustsvcs.com/en/").strip()
BOOK_URL = os.getenv("GOOGLE_ADS_BOOK_URL", "https://www.accountrustsvcs.com/en/book/").strip()
CONTACT_URL = os.getenv(
    "GOOGLE_ADS_CONTACT_URL", "https://www.accountrustsvcs.com/en/contact/"
).strip()
ODOO_URL = os.getenv(
    "GOOGLE_ADS_ODOO_URL", "https://www.accountrustsvcs.com/en/odoo/"
).strip()
ACCOUNTING_URL = os.getenv(
    "GOOGLE_ADS_ACCOUNTING_URL", "https://www.accountrustsvcs.com/en/accounting/"
).strip()

# Ad group definitions: name -> {phrase, exact, headlines, descriptions, urls}
AD_GROUPS: dict[str, dict] = {
    "Accounting Services": {
        "urls": [FINAL_URL, ACCOUNTING_URL, BOOK_URL, CONTACT_URL],
        "phrase": [
            "Accounting Services",
            "Small Business Accounting",
            "Corporate Tax Services",
            "Corporate Tax Returns T2",
            "Personal Tax Services",
            "Personal Tax Returns T1",
            "Bookkeeping Services",
            "Payroll Services",
            "GST/HST Filing",
            "Income Tax Preparation",
            "accountant edmonton",
            "accounting services edmonton",
            "bookkeeping edmonton",
            "accounting firm edmonton",
            "small business accountant edmonton",
        ],
        "exact": [
            "accounting services",
            "bookkeeping services",
            "corporate tax returns",
            "personal tax returns",
            "gst/hst filing",
        ],
        "headlines": [
            "AccounTrust Accounting",
            "Canadian Tax & Bookkeeping",
            "T1 & T2 Tax Returns",
            "Small Business Accounting",
            "Payroll & GST/HST Filing",
            "Bookkeeping You Can Trust",
            "Edmonton Accounting Firm",
            "Corporate Tax Services",
            "Personal Tax Preparation",
            "Book a Consultation",
            "AccounTrust Services",
            "Books Done Right",
            "Tax Prep for Businesses",
            "Canadian Accounting Help",
            "Talk to Our Edmonton Team",
        ],
        "descriptions": [
            "Accounting, bookkeeping, payroll and tax returns for Canadian businesses.",
            "T1, T2 and GST/HST filing from AccounTrust in Edmonton, Alberta.",
            "One team for your books and taxes. Book a consultation online today.",
            "Trusted Canadian accounting for small businesses and corporations.",
        ],
    },
    "Odoo Cities": {
        "urls": [FINAL_URL, ODOO_URL, BOOK_URL, CONTACT_URL],
        "phrase": [
            "Odoo Toronto",
            "Odoo Vancouver",
            "Odoo Calgary",
            "Odoo Edmonton",
            "Odoo Montreal",
            "odoo partner edmonton",
        ],
        "exact": [
            "odoo edmonton",
            "odoo calgary",
            "odoo toronto",
            "odoo vancouver",
            "odoo montreal",
        ],
        "headlines": [
            "Odoo by AccounTrust",
            "Odoo Implementation",
            "Odoo Partner Canada",
            "Odoo Edmonton Experts",
            "Odoo Calgary Support",
            "Odoo Toronto Setup",
            "Odoo Vancouver Help",
            "ERP + Accounting Team",
            "Canadian Odoo Firm",
            "Book Odoo Consultation",
            "Odoo for Your City",
            "AccounTrust Services",
            "Implement Odoo Right",
            "Odoo + Canadian Tax",
            "Talk to Our Odoo Team",
        ],
        "descriptions": [
            "Odoo ERP implemented by accountants who understand Canadian books.",
            "Serving businesses across Canada from AccounTrust in Edmonton.",
            "Setup, migration and support for Odoo — book a consultation today.",
            "One team for Odoo and accounting. Contact AccounTrust Services.",
        ],
    },
    "Odoo Provinces": {
        "urls": [FINAL_URL, ODOO_URL, BOOK_URL, CONTACT_URL],
        "phrase": [
            "Odoo Ontario",
            "Odoo Alberta",
            "Odoo British Columbia",
            "Odoo Quebec",
            "Odoo Manitoba",
            "Odoo Saskatchewan",
            "Odoo Nova Scotia",
            "Odoo New Brunswick",
            "Odoo Newfoundland and Labrador",
            "Odoo Prince Edward Island",
        ],
        "exact": [
            "odoo alberta",
            "odoo ontario",
            "odoo british columbia",
            "odoo quebec",
        ],
        "headlines": [
            "Odoo Across Canada",
            "Odoo Alberta Experts",
            "Odoo Ontario Setup",
            "Odoo BC Implementation",
            "Odoo Quebec Support",
            "Provincial Odoo Help",
            "AccounTrust Odoo Team",
            "Canadian Odoo Partner",
            "ERP for Your Province",
            "Odoo + Bookkeeping",
            "Book a Consultation",
            "AccounTrust Services",
            "Odoo Done by Accountants",
            "Migrate to Odoo",
            "Talk to Our Odoo Team",
        ],
        "descriptions": [
            "Odoo implementation and support for businesses in every Canadian province.",
            "Configured with Canadian tax and accounting by AccounTrust Services.",
            "From Alberta to Atlantic Canada — talk to our Odoo team today.",
            "Implementation, migration and ongoing Odoo support. Book online.",
        ],
    },
    "Odoo National Canada": {
        "urls": [FINAL_URL, ODOO_URL, BOOK_URL, CONTACT_URL],
        "phrase": [
            "Odoo Canada",
            "Odoo ERP Canada",
            "Odoo Implementation Canada",
            "Odoo Consultant Canada",
            "Odoo Consulting Services Canada",
            "Odoo Accounting Canada",
            "Odoo Integration Canada",
            "Odoo Customization Canada",
            "Odoo Support Canada",
            "Odoo Training Canada",
            "Odoo Migration Canada",
            "Odoo Developer Canada",
            "Odoo Software Canada",
            "Odoo ERP Solutions Canada",
            "Odoo for Small Business Canada",
            "odoo implementation canada",
        ],
        "exact": [
            "odoo canada",
            "odoo erp canada",
            "odoo implementation canada",
            "odoo consultant canada",
            "odoo migration canada",
            "odoo accounting canada",
        ],
        "headlines": [
            "Odoo Implementation CA",
            "Odoo ERP for Canada",
            "Canadian Odoo Partner",
            "Odoo Migration Experts",
            "Odoo Consulting Canada",
            "Odoo Accounting Setup",
            "Odoo Support & Training",
            "Odoo Integration Help",
            "AccounTrust Odoo Team",
            "Odoo for Small Business",
            "Customize Odoo Canada",
            "Book Odoo Consultation",
            "ERP + Canadian Tax",
            "AccounTrust Services",
            "Talk to Our Odoo Team",
        ],
        "descriptions": [
            "Odoo ERP implementation, migration and support for Canadian businesses.",
            "Accountants who configure Odoo so your books and tax stay aligned.",
            "Consulting, customization, training and ongoing support across Canada.",
            "Talk to AccounTrust about Odoo for your company. Book online today.",
        ],
    },
}

# Campaign-level negatives: (text, match_type) where match_type is PHRASE or EXACT
NEGATIVE_KEYWORDS: list[tuple[str, str]] = [
    # Jobs / career seekers
    ("jobs", "PHRASE"),
    ("job", "EXACT"),
    ("career", "PHRASE"),
    ("careers", "PHRASE"),
    ("salary", "PHRASE"),
    ("hiring", "PHRASE"),
    ("internship", "PHRASE"),
    ("intern", "EXACT"),
    ("resume", "PHRASE"),
    ("recruitment", "PHRASE"),
    ("vacancy", "PHRASE"),
    ("indeed", "PHRASE"),
    ("glassdoor", "PHRASE"),
    ("how to become", "PHRASE"),
    # Education / DIY (not B2B buyer)
    ("course", "PHRASE"),
    ("certification", "PHRASE"),
    ("certificate", "PHRASE"),
    ("degree", "PHRASE"),
    ("university", "PHRASE"),
    ("college", "PHRASE"),
    ("diy", "PHRASE"),
    ("do it yourself", "PHRASE"),
    ("template", "PHRASE"),
    ("templates", "PHRASE"),
    ("spreadsheet", "PHRASE"),
    ("excel template", "PHRASE"),
    ("wiki", "PHRASE"),
    ("wikipedia", "PHRASE"),
    ("reddit", "PHRASE"),
    ("youtube", "PHRASE"),
    ("tutorial for beginners", "PHRASE"),
    # Free / pirate / junk
    ("free", "PHRASE"),
    ("freeware", "PHRASE"),
    ("pirate", "PHRASE"),
    ("crack", "PHRASE"),
    ("cracked", "PHRASE"),
    ("torrent", "PHRASE"),
    ("download", "PHRASE"),
    ("nulled", "PHRASE"),
    ("warez", "PHRASE"),
    # Cheap / scam patterns
    ("cheap", "PHRASE"),
    ("cheapest", "PHRASE"),
    ("scam", "PHRASE"),
    ("scams", "PHRASE"),
    ("fraud", "PHRASE"),
    ("complaint", "PHRASE"),
    ("reviews scam", "PHRASE"),
    # Competitor products AccounTrust does not sell (they migrate FROM QB/Sage)
    ("xero", "PHRASE"),
    ("xero accounting", "PHRASE"),
    ("buy quickbooks", "PHRASE"),
    ("quickbooks online login", "PHRASE"),
    ("quickbooks download", "PHRASE"),
    ("quickbooks desktop", "PHRASE"),
    ("intuit login", "PHRASE"),
    ("sage 50 download", "PHRASE"),
    ("freshbooks", "PHRASE"),
    ("wave accounting", "PHRASE"),
    # Irrelevant intents
    ("definition", "PHRASE"),
    ("what is accounting", "PHRASE"),
    ("meaning", "EXACT"),
    ("sample", "PHRASE"),
    ("example", "PHRASE"),
    ("pdf", "EXACT"),
    ("login", "EXACT"),
    ("customer portal", "PHRASE"),
]


def _asset_text(client, text: str):
    asset = client.get_type("AdTextAsset")
    asset.text = text
    return asset


def _validate_rsa(headlines: list[str], descriptions: list[str]) -> None:
    for h in headlines:
        if len(h) > 30:
            raise ValueError(f"Headline too long ({len(h)}): {h!r}")
    for d in descriptions:
        if len(d) > 90:
            raise ValueError(f"Description too long ({len(d)}): {d!r}")
    if len(headlines) < 3 or len(descriptions) < 2:
        raise ValueError("RSA needs >=3 headlines and >=2 descriptions")


def _existing_ad_groups(ga, customer_id: str, campaign_id: int) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group.id, ad_group.name, ad_group.resource_name
          FROM ad_group WHERE campaign.id = {campaign_id}
        """,
    ):
        out[row.ad_group.name] = row.ad_group.resource_name
    return out


def _existing_keywords(ga, customer_id: str, campaign_id: int) -> set[tuple[str, str, str]]:
    """Set of (ad_group_name, match_type, text_lower)."""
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


def _existing_campaign_negatives(ga, customer_id: str, campaign_id: int) -> set[tuple[str, str]]:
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


def _existing_geos(ga, customer_id: str, campaign_id: int) -> set[str]:
    out: set[str] = set()
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign_criterion.location.geo_target_constant
          FROM campaign_criterion
          WHERE campaign.id = {campaign_id}
            AND campaign_criterion.type = 'LOCATION'
            AND campaign_criterion.negative = FALSE
        """,
    ):
        out.add(row.campaign_criterion.location.geo_target_constant)
    return out


def _match_enum(client, name: str):
    return getattr(client.enums.KeywordMatchTypeEnum, name)


def _create_ad_group(client, customer_id: str, campaign_resource: str, name: str) -> str:
    ad_group_service = client.get_service("AdGroupService")
    ag_op = client.get_type("AdGroupOperation")
    ag = ag_op.create
    ag.name = name
    ag.campaign = campaign_resource
    ag.status = client.enums.AdGroupStatusEnum.ENABLED
    ag.type_ = client.enums.AdGroupTypeEnum.SEARCH_STANDARD
    ag.cpc_bid_micros = micros_from_cad(2.0)
    resp = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=[ag_op]
    )
    return resp.results[0].resource_name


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
        criterion = op.create
        criterion.ad_group = ad_group_resource
        criterion.status = client.enums.AdGroupCriterionStatusEnum.ENABLED
        criterion.keyword.text = text
        criterion.keyword.match_type = _match_enum(client, mt)
        ops.append(op)
        existing.add(key)
        added += 1
    # Batch in chunks of 100
    for i in range(0, len(ops), 100):
        chunk = ops[i : i + 100]
        if chunk:
            svc.mutate_ad_group_criteria(customer_id=customer_id, operations=chunk)
    return added


def _add_rsa(
    client,
    customer_id: str,
    ad_group_resource: str,
    headlines: list[str],
    descriptions: list[str],
    urls: list[str],
    skip_if_has_rsa: bool,
    ga,
    ad_group_name: str,
    campaign_id: int,
) -> bool:
    if skip_if_has_rsa:
        for row in ga.search(
            customer_id=customer_id,
            query=f"""
              SELECT ad_group_ad.ad.id
              FROM ad_group_ad
              WHERE campaign.id = {campaign_id}
                AND ad_group.name = '{ad_group_name.replace(chr(39), chr(92)+chr(39))}'
                AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
                AND ad_group_ad.status != 'REMOVED'
              LIMIT 1
            """,
        ):
            print(f"  RSA already exists for {ad_group_name!r} — skip")
            return False

    _validate_rsa(headlines, descriptions)
    svc = client.get_service("AdGroupAdService")
    ad_op = client.get_type("AdGroupAdOperation")
    ad_group_ad = ad_op.create
    ad_group_ad.ad_group = ad_group_resource
    ad_group_ad.status = client.enums.AdGroupAdStatusEnum.ENABLED
    ad = ad_group_ad.ad
    ad.final_urls.extend(urls)
    for h in headlines[:15]:
        ad.responsive_search_ad.headlines.append(_asset_text(client, h))
    for d in descriptions[:4]:
        ad.responsive_search_ad.descriptions.append(_asset_text(client, d))
    svc.mutate_ad_group_ads(customer_id=customer_id, operations=[ad_op])
    return True


def _add_negatives(
    client,
    customer_id: str,
    campaign_resource: str,
    existing: set[tuple[str, str]],
) -> int:
    svc = client.get_service("CampaignCriterionService")
    ops = []
    added = 0
    for text, mt in NEGATIVE_KEYWORDS:
        key = (mt, text.lower())
        if key in existing:
            continue
        op = client.get_type("CampaignCriterionOperation")
        criterion = op.create
        criterion.campaign = campaign_resource
        criterion.negative = True
        criterion.keyword.text = text
        criterion.keyword.match_type = _match_enum(client, mt)
        ops.append(op)
        existing.add(key)
        added += 1
    for i in range(0, len(ops), 100):
        chunk = ops[i : i + 100]
        if chunk:
            svc.mutate_campaign_criteria(customer_id=customer_id, operations=chunk)
    return added


def _ensure_geo(
    client,
    customer_id: str,
    campaign_resource: str,
    existing: set[str],
) -> int:
    svc = client.get_service("CampaignCriterionService")
    ops = []
    for geo in [GEO_CANADA, *GEO_EXTRA]:
        if geo in existing:
            continue
        op = client.get_type("CampaignCriterionOperation")
        criterion = op.create
        criterion.campaign = campaign_resource
        criterion.location.geo_target_constant = geo
        ops.append(op)
        existing.add(geo)
    if ops:
        svc.mutate_campaign_criteria(customer_id=customer_id, operations=ops)
    return len(ops)


def _ensure_call_asset(client, customer_id: str, campaign_resource: str, ga) -> str:
    """Create call asset + link to campaign if missing. Returns status message."""
    # Check existing call campaign assets
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT campaign.id, campaign_asset.resource_name, asset.call_asset.phone_number
          FROM campaign_asset
          WHERE campaign.id = {SEARCH_CAMPAIGN_ID}
            AND campaign_asset.field_type = 'CALL'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        phone = row.asset.call_asset.phone_number
        return f"Call asset already linked ({phone})"

    asset_service = client.get_service("AssetService")
    asset_op = client.get_type("AssetOperation")
    asset = asset_op.create
    asset.name = "AccounTrust Phone"
    asset.type_ = client.enums.AssetTypeEnum.CALL
    asset.call_asset.country_code = PHONE_COUNTRY
    asset.call_asset.phone_number = PHONE
    asset_resp = asset_service.mutate_assets(
        customer_id=customer_id, operations=[asset_op]
    )
    asset_resource = asset_resp.results[0].resource_name

    ca_service = client.get_service("CampaignAssetService")
    ca_op = client.get_type("CampaignAssetOperation")
    link = ca_op.create
    link.campaign = campaign_resource
    link.asset = asset_resource
    link.field_type = client.enums.AssetFieldTypeEnum.CALL
    ca_service.mutate_campaign_assets(customer_id=customer_id, operations=[ca_op])
    return f"Created and linked call asset {PHONE}"


def _pause_legacy_ad_group(client, customer_id: str, resource_name: str | None) -> None:
    if not resource_name:
        return
    from google.protobuf import field_mask_pb2

    svc = client.get_service("AdGroupService")
    op = client.get_type("AdGroupOperation")
    ag = op.update
    ag.resource_name = resource_name
    ag.status = client.enums.AdGroupStatusEnum.PAUSED
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
    svc.mutate_ad_groups(customer_id=customer_id, operations=[op])


def _set_campaign_status(client, customer_id: str, campaign_resource: str, enable: bool) -> None:
    svc = client.get_service("CampaignService")
    op = client.get_type("CampaignOperation")
    c = op.update
    c.resource_name = campaign_resource
    c.status = (
        client.enums.CampaignStatusEnum.ENABLED
        if enable
        else client.enums.CampaignStatusEnum.PAUSED
    )
    from google.protobuf import field_mask_pb2

    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
    svc.mutate_campaigns(customer_id=customer_id, operations=[op])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--enable",
        action="store_true",
        help="Enable the Search campaign after expanding",
    )
    parser.add_argument(
        "--pause-legacy",
        action="store_true",
        default=True,
        help="Pause old mixed ad group (default True)",
    )
    parser.add_argument(
        "--keep-legacy",
        action="store_true",
        help="Do not pause Accounting & Odoo – Edmonton",
    )
    args = parser.parse_args()

    # Validate RSA copy lengths before any API writes
    for name, cfg in AD_GROUPS.items():
        _validate_rsa(cfg["headlines"], cfg["descriptions"])

    client, creds = get_client()
    customer_id = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    campaign_resource = client.get_service("CampaignService").campaign_path(
        customer_id, SEARCH_CAMPAIGN_ID
    )

    print(f"Expanding Search campaign {SEARCH_CAMPAIGN_ID} for customer {customer_id}")

    ad_groups = _existing_ad_groups(ga, customer_id, SEARCH_CAMPAIGN_ID)
    existing_kw = _existing_keywords(ga, customer_id, SEARCH_CAMPAIGN_ID)
    existing_neg = _existing_campaign_negatives(ga, customer_id, SEARCH_CAMPAIGN_ID)
    existing_geo = _existing_geos(ga, customer_id, SEARCH_CAMPAIGN_ID)

    geo_added = _ensure_geo(client, customer_id, campaign_resource, existing_geo)
    print(f"Geo locations added: {geo_added} (Canada + major metros)")

    neg_added = _add_negatives(client, customer_id, campaign_resource, existing_neg)
    print(f"Campaign negatives added: {neg_added} (total defined: {len(NEGATIVE_KEYWORDS)})")

    summary: list[tuple[str, int, bool]] = []
    for name, cfg in AD_GROUPS.items():
        if name in ad_groups:
            ag_resource = ad_groups[name]
            print(f"Ad group exists: {name}")
        else:
            ag_resource = _create_ad_group(client, customer_id, campaign_resource, name)
            ad_groups[name] = ag_resource
            print(f"Created ad group: {name}")

        kw_added = _add_keywords(
            client,
            customer_id,
            ag_resource,
            name,
            cfg["phrase"],
            cfg["exact"],
            existing_kw,
        )
        rsa_added = _add_rsa(
            client,
            customer_id,
            ag_resource,
            cfg["headlines"],
            cfg["descriptions"],
            cfg["urls"],
            skip_if_has_rsa=True,
            ga=ga,
            ad_group_name=name,
            campaign_id=SEARCH_CAMPAIGN_ID,
        )
        print(f"  keywords added: {kw_added}; RSA created: {rsa_added}")
        summary.append((name, kw_added, rsa_added))

    try:
        call_msg = _ensure_call_asset(client, customer_id, campaign_resource, ga)
        print(f"Call asset: {call_msg}")
    except Exception as exc:  # noqa: BLE001
        print(f"Call asset skipped/failed: {exc}")

    legacy_name = "Accounting & Odoo – Edmonton"
    if not args.keep_legacy and legacy_name in ad_groups:
        try:
            _pause_legacy_ad_group(client, customer_id, ad_groups[legacy_name])
            print(f"Paused legacy ad group: {legacy_name}")
        except Exception as exc:  # noqa: BLE001
            print(f"Could not pause legacy ad group: {exc}")

    if args.enable:
        _set_campaign_status(client, customer_id, campaign_resource, enable=True)
        print("Campaign status set to ENABLED")
    else:
        print("Campaign left unchanged (pass --enable to enable)")

    print("\n=== Summary ===")
    for name, kw_added, rsa_added in summary:
        print(f"- {name}: +{kw_added} keywords, RSA={rsa_added}")
    print(f"Negatives added this run: {neg_added}")
    print(f"Geo added this run: {geo_added}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
