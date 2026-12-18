"""Polish PMax asset group: rename, set EN final URL, verify custom goal."""
from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client

CUSTOMER = "9092212786"
AG_RN = f"customers/{CUSTOMER}/assetGroups/6785291013"
FINAL_URL = "https://www.accountrustsvcs.com/en/"


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    # Rename asset group + fix final URL to EN landing
    svc = client.get_service("AssetGroupService")
    op = client.get_type("AssetGroupOperation")
    op.update.resource_name = AG_RN
    op.update.name = "AccounTrust – Canada"
    op.update.final_urls.append(FINAL_URL)
    op.update_mask.CopyFrom(
        field_mask_pb2.FieldMask(paths=["name", "final_urls"])
    )
    try:
        svc.mutate_asset_groups(customer_id=cid, operations=[op])
        print(f"Asset group renamed + final_urls={FINAL_URL}")
    except GoogleAdsException as ex:
        print("Asset group update failed:", "; ".join(e.message for e in ex.failure.errors))

    # Verify conversion goal configs
    print("\nConversion goal campaign configs:")
    q = """
        SELECT conversion_goal_campaign_config.campaign,
               conversion_goal_campaign_config.custom_conversion_goal,
               conversion_goal_campaign_config.goal_config_level
        FROM conversion_goal_campaign_config
    """
    for row in ga.search(customer_id=cid, query=q):
        c = row.conversion_goal_campaign_config
        print(
            f"  campaign={c.campaign} level={c.goal_config_level.name} "
            f"custom={c.custom_conversion_goal}"
        )

    # List image assets available that might not be linked
    print("\nAccount IMAGE assets (recent names):")
    q2 = """
        SELECT asset.id, asset.name, asset.type
        FROM asset
        WHERE asset.type = IMAGE
        ORDER BY asset.id DESC
        LIMIT 20
    """
    for row in ga.search(customer_id=cid, query=q2):
        print(f"  {row.asset.id} {row.asset.name}")

    # Field type coverage for asset group
    print("\nPMax field coverage:")
    from collections import Counter

    counts = Counter()
    q3 = f"""
        SELECT asset_group_asset.field_type
        FROM asset_group_asset
        WHERE asset_group.resource_name = '{AG_RN}'
          AND asset_group_asset.status != REMOVED
    """
    for row in ga.search(customer_id=cid, query=q3):
        counts[row.asset_group_asset.field_type.name] += 1
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v}")

    # Full conversion action dump for report
    print("\nConversion actions:")
    q4 = """
        SELECT conversion_action.id, conversion_action.name, conversion_action.type,
               conversion_action.status, conversion_action.primary_for_goal,
               conversion_action.include_in_conversions_metric,
               conversion_action.value_settings.default_value,
               conversion_action.value_settings.default_currency_code,
               conversion_action.tag_snippets
        FROM conversion_action
        ORDER BY conversion_action.id
    """
    for row in ga.search(customer_id=cid, query=q4):
        ca = row.conversion_action
        send = ""
        for sn in ca.tag_snippets:
            if sn.page_format.name == "HTML" and sn.type_.name == "WEBPAGE":
                for line in (sn.event_snippet or "").splitlines():
                    if "AW-" in line and "send_to" in line:
                        send = line.strip()
        print(
            f"  {ca.id} | {ca.name} | {ca.type_.name} | primary={ca.primary_for_goal} "
            f"in_metric={ca.include_in_conversions_metric} | "
            f"{ca.value_settings.default_value} {ca.value_settings.default_currency_code} | {send}"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(exc, file=sys.stderr)
        sys.exit(1)
