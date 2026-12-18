"""Try minimal demotes on WEBPAGE_CODELESS Submit lead form."""
from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client

RN = "customers/9092212786/conversionActions/7939326174"


def try_update(client, customer_id: str, paths: list[str], apply) -> None:
    svc = client.get_service("ConversionActionService")
    op = client.get_type("ConversionActionOperation")
    upd = op.update
    upd.resource_name = RN
    apply(upd, client)
    op.update_mask.CopyFrom(field_mask_pb2.FieldMask(paths=paths))
    label = ",".join(paths)
    try:
        svc.mutate_conversion_actions(customer_id=customer_id, operations=[op])
        print(f"OK: {label}")
    except GoogleAdsException as ex:
        msgs = "; ".join(e.message for e in ex.failure.errors)
        print(f"FAIL [{label}]: {msgs}")


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]

    try_update(
        client,
        cid,
        ["primary_for_goal"],
        lambda u, c: setattr(u, "primary_for_goal", False),
    )
    try_update(
        client,
        cid,
        ["status"],
        lambda u, c: setattr(
            u, "status", c.enums.ConversionActionStatusEnum.PAUSED
        ),
    )
    try_update(
        client,
        cid,
        ["name"],
        lambda u, c: setattr(u, "name", "DEPRECATED – Contact pageview (do not use)"),
    )
    try_update(
        client,
        cid,
        ["value_settings.default_currency_code"],
        lambda u, c: setattr(u.value_settings, "default_currency_code", "CAD"),
    )
    try_update(
        client,
        cid,
        [
            "value_settings.default_value",
            "value_settings.default_currency_code",
            "value_settings.always_use_default_value",
        ],
        lambda u, c: (
            setattr(u.value_settings, "default_value", 0.0),
            setattr(u.value_settings, "default_currency_code", "CAD"),
            setattr(u.value_settings, "always_use_default_value", True),
        ),
    )
    # Customer conversion goal: make SUBMIT_LEAD_FORM WEBSITE still biddable
    # (new WEBPAGE actions are primary); cannot remove CODELESS URL rule via API.


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(exc, file=sys.stderr)
        sys.exit(1)
