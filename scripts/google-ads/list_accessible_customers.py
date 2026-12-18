"""ListAccessibleCustomers + optional MCC hierarchy (read-only)."""

from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException

from lib import get_client


TARGETS = {"9092212786", "3420525486"}


def _cid(resource_name: str) -> str:
    # customers/1234567890
    return resource_name.rsplit("/", 1)[-1]


def list_accessible(client) -> list[str]:
    svc = client.get_service("CustomerService")
    resp = svc.list_accessible_customers()
    return list(resp.resource_names)


def try_customer_clients(client, manager_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    query = """
        SELECT
          customer_client.client_customer,
          customer_client.id,
          customer_client.descriptive_name,
          customer_client.manager,
          customer_client.level,
          customer_client.status
        FROM customer_client
        WHERE customer_client.level <= 1
    """
    print(f"\n--- customer_client under {manager_id} ---")
    try:
        rows = list(ga.search(customer_id=manager_id, query=query))
    except GoogleAdsException as exc:
        print(f"ERROR querying customer_client on {manager_id}:")
        for err in exc.failure.errors:
            print(f"  {err.error_code}: {err.message}")
        return
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR querying customer_client on {manager_id}: {exc}")
        return

    if not rows:
        print("(no rows)")
        return

    found_targets: set[str] = set()
    for row in rows:
        cc = row.customer_client
        cid = str(cc.id)
        if cid in TARGETS:
            found_targets.add(cid)
        print(
            f"  id={cid} name={cc.descriptive_name!r} "
            f"manager={cc.manager} level={cc.level} status={cc.status.name} "
            f"resource={cc.client_customer}"
        )
    for t in sorted(TARGETS):
        print(f"  target {t} present: {t in found_targets or any(str(r.customer_client.id) == t for r in rows)}")


def try_customer_info(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    query = """
        SELECT
          customer.id,
          customer.descriptive_name,
          customer.manager,
          customer.status,
          customer.currency_code,
          customer.time_zone
        FROM customer
        LIMIT 1
    """
    print(f"\n--- customer info for {customer_id} ---")
    try:
        rows = list(ga.search(customer_id=customer_id, query=query))
    except GoogleAdsException as exc:
        print(f"ERROR reading customer {customer_id}:")
        for err in exc.failure.errors:
            print(f"  {err.error_code}: {err.message}")
        return
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR reading customer {customer_id}: {exc}")
        return
    if not rows:
        print("(no rows)")
        return
    c = rows[0].customer
    print(
        f"  id={c.id} name={c.descriptive_name!r} manager={c.manager} "
        f"status={c.status.name} currency={c.currency_code} tz={c.time_zone}"
    )


def main() -> None:
    client, creds = get_client()
    print("Configured GOOGLE_ADS_CUSTOMER_ID:", creds["customer_id"])
    print("Configured GOOGLE_ADS_LOGIN_CUSTOMER_ID:", creds["login_customer_id"] or "(empty)")

    print("\n=== ListAccessibleCustomers ===")
    try:
        resource_names = list_accessible(client)
    except GoogleAdsException as exc:
        print("ListAccessibleCustomers FAILED:")
        for err in exc.failure.errors:
            print(f"  {err.error_code}: {err.message}")
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001
        print(f"ListAccessibleCustomers FAILED: {exc}")
        sys.exit(1)

    ids = [_cid(rn) for rn in resource_names]
    print(f"Count: {len(ids)}")
    for rn, cid in zip(resource_names, ids):
        marker = []
        if cid == "9092212786":
            marker.append("<< TARGET CLIENT")
        if cid == "3420525486":
            marker.append("<< TARGET MCC")
        suffix = " ".join(marker)
        print(f"  {rn}  ({cid}) {suffix}".rstrip())

    print("\n=== Target presence in accessible list ===")
    print(f"9092212786 accessible: {'9092212786' in ids}")
    print(f"3420525486 accessible: {'3420525486' in ids}")

    # Probe each accessible account; for managers, also list clients
    for cid in ids:
        try_customer_info(client, cid)
        # Always attempt customer_client; non-managers typically error or return self
        try_customer_clients(client, cid)

    # Explicitly probe configured targets even if not in accessible list
    for cid in sorted(TARGETS):
        if cid not in ids:
            print(f"\n=== Explicit probe for non-accessible target {cid} ===")
            try_customer_info(client, cid)
            try_customer_clients(client, cid)


if __name__ == "__main__":
    main()
