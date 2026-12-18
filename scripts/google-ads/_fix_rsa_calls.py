"""Fix RSA policy issues + sitelinks/call asset for call-first AGs."""
from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client

SEARCH_ID = 24629385744
FINAL_URL = "https://www.accountrustsvcs.com/en/"
BOOK_URL = "https://www.accountrustsvcs.com/en/book/"
CONTACT_URL = "https://www.accountrustsvcs.com/en/contact/"
ODOO_URL = "https://www.accountrustsvcs.com/en/odoo/"
ACCOUNTING_URL = "https://www.accountrustsvcs.com/en/accounting/"

# Safer copy: avoid CPA trademark / phone digits in headlines
RSAS = {
    "Local Accounting Edmonton": {
        "urls": [FINAL_URL, ACCOUNTING_URL, CONTACT_URL, BOOK_URL],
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
        "urls": [FINAL_URL, ACCOUNTING_URL, CONTACT_URL, BOOK_URL],
        "headlines": [
            "Edmonton Bookkeeping",
            "Tax Help in Edmonton",
            "Corporate Tax Support",
            "Payroll & GST Filing",
            "Call AccounTrust Now",
            "Bookkeeping You Trust",
            "Personal & Corp Tax",
            "Talk to Our Tax Team",
            "AccounTrust Edmonton",
            "File With Confidence",
            "Book a Tax Consult",
            "Local Tax Specialists",
            "GST Filing Help",
            "Speak With AccounTrust",
            "Call Our Edmonton Team",
        ],
        "descriptions": [
            "Bookkeeping, payroll, T1/T2 and GST filing for Edmonton businesses.",
            "Need tax help fast? Call AccounTrust or book a consultation online.",
            "Corporate and personal tax prep from a local Edmonton accounting team.",
            "Clear books and on-time filings. Contact AccounTrust Services today.",
        ],
    },
    "Odoo Edmonton Alberta": {
        "urls": [FINAL_URL, ODOO_URL, CONTACT_URL, BOOK_URL],
        "headlines": [
            "Odoo Edmonton Experts",
            "Odoo Alberta Support",
            "Call About Odoo Setup",
            "Odoo Implementation",
            "AccounTrust Odoo Team",
            "ERP + Accounting",
            "Local Odoo Consultants",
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
            "Edmonton and Alberta Odoo setup, migration and support from AccounTrust.",
            "One team for Odoo ERP and accounting. Book a consult with AccounTrust.",
            "Ready to implement Odoo? Talk to AccounTrust Services in Edmonton.",
        ],
    },
}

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
        "desc1": "Books, payroll and tax",
        "desc2": "Edmonton small business",
        "url": ACCOUNTING_URL,
    },
    {
        "text": "Odoo Implementation",
        "desc1": "ERP setup and support",
        "desc2": "Alberta Odoo experts",
        "url": ODOO_URL,
    },
]


def asset_text(client, text: str):
    a = client.get_type("AdTextAsset")
    a.text = text
    return a


def ga_err(ex: GoogleAdsException) -> str:
    bits = []
    for e in ex.failure.errors:
        bits.append(e.message)
        if e.details and e.details.policy_violation_details:
            bits.append(str(e.details.policy_violation_details))
        if e.details and e.details.policy_finding_details:
            pfd = e.details.policy_finding_details
            for te in pfd.policy_topic_entries:
                bits.append(f"topic={te.topic} type={te.type_.name}")
    return " | ".join(bits)


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    campaign_resource = client.get_service("CampaignService").campaign_path(
        cid, SEARCH_ID
    )

    # Map AG name -> resource
    ag_map = {}
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.resource_name, ad_group.id
          FROM ad_group WHERE campaign.id = {SEARCH_ID}
        """,
    ):
        ag_map[row.ad_group.name] = row.ad_group.resource_name

    # Existing RSAs per AG
    has_rsa = set()
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group_ad.status, ad_group_ad.policy_summary.approval_status
          FROM ad_group_ad
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
            AND ad_group_ad.status != 'REMOVED'
        """,
    ):
        print(
            f"Existing RSA [{row.ad_group.name}] {row.ad_group_ad.status.name} "
            f"approval={row.ad_group_ad.policy_summary.approval_status.name}"
        )
        has_rsa.add(row.ad_group.name)

    ad_svc = client.get_service("AdGroupAdService")
    for name, cfg in RSAS.items():
        if name not in ag_map:
            print(f"Missing AG: {name}")
            continue
        if name in has_rsa:
            print(f"Skip RSA (exists): {name}")
            continue
        for h in cfg["headlines"]:
            assert len(h) <= 30, h
        for d in cfg["descriptions"]:
            assert len(d) <= 90, d
        op = client.get_type("AdGroupAdOperation")
        aga = op.create
        aga.ad_group = ag_map[name]
        aga.status = client.enums.AdGroupAdStatusEnum.ENABLED
        ad = aga.ad
        ad.final_urls.extend(cfg["urls"])
        for h in cfg["headlines"][:15]:
            ad.responsive_search_ad.headlines.append(asset_text(client, h))
        for d in cfg["descriptions"][:4]:
            ad.responsive_search_ad.descriptions.append(asset_text(client, d))
        try:
            ad_svc.mutate_ad_group_ads(customer_id=cid, operations=[op])
            print(f"RSA created: {name}")
        except GoogleAdsException as ex:
            print(f"RSA FAIL {name}: {ga_err(ex)}")

    # Call asset check/fix
    print("\n=== Call asset ===")
    call_ok = False
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign_asset.resource_name, campaign_asset.status,
                 asset.call_asset.phone_number
          FROM campaign_asset
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_asset.field_type = 'CALL'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        print(
            f"call {row.asset.call_asset.phone_number} "
            f"{row.campaign_asset.status.name}"
        )
        call_ok = True
        if row.campaign_asset.status.name != "ENABLED":
            svc = client.get_service("CampaignAssetService")
            op = client.get_type("CampaignAssetOperation")
            link = op.update
            link.resource_name = row.campaign_asset.resource_name
            link.status = client.enums.AssetLinkStatusEnum.ENABLED
            op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=["status"]))
            svc.mutate_campaign_assets(customer_id=cid, operations=[op])
            print("re-enabled")
    if not call_ok:
        asset_svc = client.get_service("AssetService")
        aop = client.get_type("AssetOperation")
        asset = aop.create
        asset.name = "AccounTrust Phone"
        asset.type_ = client.enums.AssetTypeEnum.CALL
        asset.call_asset.country_code = "CA"
        asset.call_asset.phone_number = "7806526097"
        aresp = asset_svc.mutate_assets(customer_id=cid, operations=[aop])
        ca_svc = client.get_service("CampaignAssetService")
        ca_op = client.get_type("CampaignAssetOperation")
        link = ca_op.create
        link.campaign = campaign_resource
        link.asset = aresp.results[0].resource_name
        link.field_type = client.enums.AssetFieldTypeEnum.CALL
        ca_svc.mutate_campaign_assets(customer_id=cid, operations=[ca_op])
        print("created call asset")

    # Sitelinks
    print("\n=== Sitelinks ===")
    existing = set()
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, asset.sitelink_asset.link_text, campaign_asset.status
          FROM campaign_asset
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_asset.field_type = 'SITELINK'
            AND campaign_asset.status != 'REMOVED'
        """,
    ):
        existing.add(row.asset.sitelink_asset.link_text.lower())
        print("have", row.asset.sitelink_asset.link_text, row.campaign_asset.status.name)

    asset_svc = client.get_service("AssetService")
    ca_svc = client.get_service("CampaignAssetService")
    for sl in SITELINKS:
        if sl["text"].lower() in existing:
            continue
        aop = client.get_type("AssetOperation")
        asset = aop.create
        asset.name = f"Sitelink – {sl['text']}"
        asset.type_ = client.enums.AssetTypeEnum.SITELINK
        asset.final_urls.append(sl["url"])
        asset.sitelink_asset.link_text = sl["text"]
        asset.sitelink_asset.description1 = sl["desc1"]
        asset.sitelink_asset.description2 = sl["desc2"]
        try:
            aresp = asset_svc.mutate_assets(customer_id=cid, operations=[aop])
            ca_op = client.get_type("CampaignAssetOperation")
            link = ca_op.create
            link.campaign = campaign_resource
            link.asset = aresp.results[0].resource_name
            link.field_type = client.enums.AssetFieldTypeEnum.SITELINK
            ca_svc.mutate_campaign_assets(customer_id=cid, operations=[ca_op])
            print("created sitelink", sl["text"])
        except GoogleAdsException as ex:
            print("sitelink FAIL", sl["text"], ga_err(ex))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(exc, file=sys.stderr)
        sys.exit(1)
