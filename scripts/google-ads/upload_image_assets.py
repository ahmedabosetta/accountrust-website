"""
Upload local JPEGs as Google Ads IMAGE assets and link them where allowed.

- Search campaign: CampaignAsset field_type AD_IMAGE (Search image assets)
- Performance Max: AssetGroupAsset field_type MARKETING_IMAGE / SQUARE_MARKETING_IMAGE
  when dimensions fit (landscape ~1.91:1, square 1:1)

Does not disable or rewrite existing PMax text assets.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lib import get_client

SEARCH_CAMPAIGN_ID = 24629385744
PMAX_CAMPAIGN_ID = 24628595429
ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _upload_image(client, customer_id: str, path: Path, name: str) -> str:
    asset_service = client.get_service("AssetService")
    op = client.get_type("AssetOperation")
    asset = op.create
    asset.name = name
    asset.type_ = client.enums.AssetTypeEnum.IMAGE
    asset.image_asset.data = path.read_bytes()
    resp = asset_service.mutate_assets(customer_id=customer_id, operations=[op])
    return resp.results[0].resource_name


def _link_search_ad_image(client, customer_id: str, campaign_resource: str, asset_resource: str) -> None:
    svc = client.get_service("CampaignAssetService")
    op = client.get_type("CampaignAssetOperation")
    link = op.create
    link.campaign = campaign_resource
    link.asset = asset_resource
    link.field_type = client.enums.AssetFieldTypeEnum.AD_IMAGE
    svc.mutate_campaign_assets(customer_id=customer_id, operations=[op])


def _pmax_asset_groups(ga, customer_id: str, campaign_id: int) -> list[tuple[str, str]]:
    rows = []
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT asset_group.resource_name, asset_group.name, campaign.id
          FROM asset_group
          WHERE campaign.id = {campaign_id}
            AND asset_group.status != 'REMOVED'
        """,
    ):
        rows.append((row.asset_group.resource_name, row.asset_group.name))
    return rows


def _link_pmax_image(
    client,
    customer_id: str,
    asset_group_resource: str,
    asset_resource: str,
    field_type_name: str,
) -> None:
    svc = client.get_service("AssetGroupAssetService")
    op = client.get_type("AssetGroupAssetOperation")
    link = op.create
    link.asset_group = asset_group_resource
    link.asset = asset_resource
    link.field_type = getattr(client.enums.AssetFieldTypeEnum, field_type_name)
    svc.mutate_asset_group_assets(customer_id=customer_id, operations=[op])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dir",
        type=Path,
        default=ASSETS_DIR,
        help="Directory of jpeg/png images",
    )
    parser.add_argument("--skip-search", action="store_true")
    parser.add_argument("--skip-pmax", action="store_true")
    args = parser.parse_args()

    files = sorted(
        list(args.dir.glob("*.jpeg"))
        + list(args.dir.glob("*.jpg"))
        + list(args.dir.glob("*.png"))
    )
    if not files:
        print(f"No images in {args.dir}")
        sys.exit(1)

    client, creds = get_client()
    customer_id = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    campaign_service = client.get_service("CampaignService")
    search_resource = campaign_service.campaign_path(customer_id, SEARCH_CAMPAIGN_ID)

    pmax_groups = []
    if not args.skip_pmax:
        pmax_groups = _pmax_asset_groups(ga, customer_id, PMAX_CAMPAIGN_ID)
        print(f"PMax asset groups: {pmax_groups}")

    for path in files:
        name = f"AccounTrust ad {path.stem}"
        print(f"Uploading {path.name} ...")
        try:
            asset_resource = _upload_image(client, customer_id, path, name)
            print(f"  asset={asset_resource}")
        except Exception as exc:  # noqa: BLE001
            print(f"  UPLOAD FAILED: {exc}")
            continue

        if not args.skip_search:
            try:
                _link_search_ad_image(client, customer_id, search_resource, asset_resource)
                print("  linked to Search as AD_IMAGE")
            except Exception as exc:  # noqa: BLE001
                print(f"  Search AD_IMAGE link failed: {exc}")

        if not args.skip_pmax and pmax_groups:
            is_square = "1x1" in path.stem or "square" in path.stem.lower()
            field = "SQUARE_MARKETING_IMAGE" if is_square else "MARKETING_IMAGE"
            for ag_resource, ag_name in pmax_groups:
                try:
                    _link_pmax_image(
                        client, customer_id, ag_resource, asset_resource, field
                    )
                    print(f"  linked to PMax asset group {ag_name!r} as {field}")
                except Exception as exc:  # noqa: BLE001
                    # retry alternate field if aspect wrong
                    alt = (
                        "MARKETING_IMAGE"
                        if field == "SQUARE_MARKETING_IMAGE"
                        else "SQUARE_MARKETING_IMAGE"
                    )
                    try:
                        _link_pmax_image(
                            client, customer_id, ag_resource, asset_resource, alt
                        )
                        print(
                            f"  linked to PMax asset group {ag_name!r} as {alt} (fallback)"
                        )
                    except Exception as exc2:  # noqa: BLE001
                        print(f"  PMax link failed ({field}/{alt}): {exc2}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"API call failed: {exc}", file=sys.stderr)
        sys.exit(1)
