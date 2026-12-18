"""
Create (or update by name) a Search campaign for AccounTrust.

Defaults:
  - Name: AccounTrust Search – Edmonton
  - Daily budget: CA$20 (configurable)
  - Geo: Canada (country) + Edmonton, AB (city criterion when resolvable)
  - Final URLs: /en/, /en/book/, /en/contact/
  - Keywords: accounting / bookkeeping / Odoo / Edmonton intent

Does NOT raise spend above the configured daily budget.
Paused by default unless --enable is passed.

For expanding the live Search campaign (ad groups, negatives, RSAs, enable):
  python expand_search_campaign.py --enable
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from lib import get_client, micros_from_cad

CAMPAIGN_NAME = "AccounTrust Search – Edmonton"
AD_GROUP_NAME = "Accounting & Odoo – Edmonton"

KEYWORDS = [
    "accountant edmonton",
    "accounting services edmonton",
    "bookkeeping edmonton",
    "odoo partner edmonton",
    "odoo implementation canada",
    "accounting firm edmonton",
    "small business accountant edmonton",
    "bookkeeper near me edmonton",
]

# Geo criterion IDs (Google Ads geo constants)
GEO_CANADA = "geoTargetConstants/2124"
# Edmonton, Alberta — standard geo target constant
GEO_EDMONTON = "geoTargetConstants/1002192"


def _find_campaign_by_name(client, customer_id: str, name: str):
    ga = client.get_service("GoogleAdsService")
    safe_name = name.replace("'", "\\'")
    query = f"""
        SELECT campaign.id, campaign.name, campaign.status
        FROM campaign
        WHERE campaign.name = '{safe_name}'
        LIMIT 1
    """
    for row in ga.search(customer_id=customer_id, query=query):
        return row.campaign
    return None


def create_campaign(client, customer_id: str, budget_micros: int, enable: bool) -> int:
    budget_service = client.get_service("CampaignBudgetService")
    campaign_service = client.get_service("CampaignService")
    ad_group_service = client.get_service("AdGroupService")
    ad_group_ad_service = client.get_service("AdGroupAdService")
    ad_group_criterion_service = client.get_service("AdGroupCriterionService")
    campaign_criterion_service = client.get_service("CampaignCriterionService")

    # Budget
    budget_op = client.get_type("CampaignBudgetOperation")
    budget = budget_op.create
    budget.name = f"{CAMPAIGN_NAME} Budget {datetime.utcnow():%Y%m%d%H%M%S}"
    budget.amount_micros = budget_micros
    budget.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD
    budget.explicitly_shared = False
    budget_response = budget_service.mutate_campaign_budgets(
        customer_id=customer_id, operations=[budget_op]
    )
    budget_resource = budget_response.results[0].resource_name

    # Campaign
    campaign_op = client.get_type("CampaignOperation")
    campaign = campaign_op.create
    campaign.name = CAMPAIGN_NAME
    campaign.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum.SEARCH
    campaign.status = (
        client.enums.CampaignStatusEnum.ENABLED
        if enable
        else client.enums.CampaignStatusEnum.PAUSED
    )
    campaign.campaign_budget = budget_resource
    # Align with live PMax companion (MAXIMIZE_CONVERSIONS)
    client.copy_from(
        campaign.maximize_conversions,
        client.get_type("MaximizeConversions"),
    )
    campaign.network_settings.target_google_search = True
    campaign.network_settings.target_search_network = True
    campaign.network_settings.target_content_network = False
    campaign.network_settings.target_partner_search_network = False
    # Required EU political declaration field for newer API versions
    campaign.contains_eu_political_advertising = (
        client.enums.EuPoliticalAdvertisingStatusEnum.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
    )
    campaign_response = campaign_service.mutate_campaigns(
        customer_id=customer_id, operations=[campaign_op]
    )
    campaign_resource = campaign_response.results[0].resource_name
    campaign_id = int(campaign_resource.split("/")[-1])

    # Geo targeting
    geo_ops = []
    for geo in (GEO_CANADA, GEO_EDMONTON):
        op = client.get_type("CampaignCriterionOperation")
        criterion = op.create
        criterion.campaign = campaign_resource
        criterion.location.geo_target_constant = geo
        geo_ops.append(op)
    campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=geo_ops
    )

    # Ad group
    ag_op = client.get_type("AdGroupOperation")
    ag = ag_op.create
    ag.name = AD_GROUP_NAME
    ag.campaign = campaign_resource
    ag.status = client.enums.AdGroupStatusEnum.ENABLED
    ag.type_ = client.enums.AdGroupTypeEnum.SEARCH_STANDARD
    ag.cpc_bid_micros = micros_from_cad(2.0)  # starter max CPC CA$2
    ag_response = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=[ag_op]
    )
    ad_group_resource = ag_response.results[0].resource_name

    # Keywords
    kw_ops = []
    for text in KEYWORDS:
        op = client.get_type("AdGroupCriterionOperation")
        criterion = op.create
        criterion.ad_group = ad_group_resource
        criterion.status = client.enums.AdGroupCriterionStatusEnum.ENABLED
        criterion.keyword.text = text
        criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.PHRASE
        kw_ops.append(op)
    ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=kw_ops
    )

    # Responsive search ad
    final_url = os.getenv(
        "GOOGLE_ADS_FINAL_URL", "https://www.accountrustsvcs.com/en/"
    ).strip()
    book_url = os.getenv(
        "GOOGLE_ADS_BOOK_URL", "https://www.accountrustsvcs.com/en/book/"
    ).strip()
    contact_url = os.getenv(
        "GOOGLE_ADS_CONTACT_URL", "https://www.accountrustsvcs.com/en/contact/"
    ).strip()

    ad_op = client.get_type("AdGroupAdOperation")
    ad_group_ad = ad_op.create
    ad_group_ad.ad_group = ad_group_resource
    ad_group_ad.status = client.enums.AdGroupAdStatusEnum.ENABLED
    ad = ad_group_ad.ad
    ad.final_urls.extend([final_url, book_url, contact_url])
    ad.responsive_search_ad.headlines.append(
        _asset_text(client, "AccounTrust Accounting")
    )
    ad.responsive_search_ad.headlines.append(
        _asset_text(client, "Bookkeeping in Edmonton")
    )
    ad.responsive_search_ad.headlines.append(
        _asset_text(client, "Odoo Implementation Help")
    )
    ad.responsive_search_ad.descriptions.append(
        _asset_text(client, "Trusted accounting and Odoo services for Canadian businesses.")
    )
    ad.responsive_search_ad.descriptions.append(
        _asset_text(client, "Book a consultation or contact AccounTrust online today.")
    )
    ad_group_ad_service.mutate_ad_group_ads(
        customer_id=customer_id, operations=[ad_op]
    )

    return campaign_id


def _asset_text(client, text: str):
    asset = client.get_type("AdTextAsset")
    asset.text = text
    return asset


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--enable",
        action="store_true",
        help="Create campaign ENABLED (default: PAUSED)",
    )
    parser.add_argument(
        "--budget-cad",
        type=float,
        default=float(os.getenv("GOOGLE_ADS_DAILY_BUDGET_CAD", "20")),
        help="Daily budget in CAD (default 20)",
    )
    args = parser.parse_args()

    client, creds = get_client()
    customer_id = creds["customer_id"]
    existing = _find_campaign_by_name(client, customer_id, CAMPAIGN_NAME)
    if existing:
        print(
            f"Campaign already exists: id={existing.id} name={existing.name} "
            f"status={existing.status.name}. No duplicate created."
        )
        print("Use list_campaigns.py to inspect; edit further via Ads UI or extend this script.")
        return

    budget_micros = micros_from_cad(args.budget_cad)
    campaign_id = create_campaign(
        client, customer_id, budget_micros=budget_micros, enable=args.enable
    )
    status = "ENABLED" if args.enable else "PAUSED"
    print(
        f"Created Search campaign id={campaign_id} name={CAMPAIGN_NAME!r} "
        f"budget=CA${args.budget_cad:.2f}/day status={status}"
    )
    print("Geo: Canada + Edmonton | Keywords: phrase match accounting/Odoo set")
    print("Final URLs: /en/, /en/book/, /en/contact/")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
