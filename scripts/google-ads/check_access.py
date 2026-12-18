"""Quick probe: can this machine call Google Ads API right now?"""

from __future__ import annotations

import sys

from lib import ENV_CANDIDATES, WORKSPACE_ROOT, get_client, load_env


def main() -> None:
    env_path = load_env()
    print("Workspace:", WORKSPACE_ROOT)
    print("Env file loaded:", env_path or "(none — using process env only)")
    print("Searched:", ", ".join(str(p) for p in ENV_CANDIDATES))
    try:
        client, creds = get_client()
    except SystemExit:
        print("RESULT: NO — credentials missing. API cannot be used yet.")
        raise

    customer_id = creds["customer_id"]
    login = creds["login_customer_id"] or "(omitted — direct access)"
    print(f"Customer ID: {customer_id}")
    print(f"Login customer ID: {login}")
    ga = client.get_service("GoogleAdsService")
    query = "SELECT customer.id, customer.descriptive_name FROM customer LIMIT 1"
    rows = list(ga.search(customer_id=customer_id, query=query))
    if not rows:
        print("RESULT: PARTIAL — auth worked but no customer row returned")
        sys.exit(1)
    c = rows[0].customer
    print(f"RESULT: YES — authenticated as customer {c.id} ({c.descriptive_name})")
    print("Next: python list_campaigns.py")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"RESULT: NO — API error: {exc}", file=sys.stderr)
        sys.exit(1)
