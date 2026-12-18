"""Fresh AccounTrust performance snapshot: today / 7d / since launch. Read-only."""

from __future__ import annotations

from collections import defaultdict

from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429
# Account timezone America/St_Johns — API date segments use account TZ.
SEARCH_LAUNCH = "2025-12-15"  # will correct if API returns 2026
PMAX_LAUNCH = "2025-12-14"


def cad(micros: int | float) -> float:
    return micros / 1_000_000.0


def ctr(impr: int, clicks: int) -> str:
    if not impr:
        return "0.00%"
    return f"{(clicks / impr) * 100:.2f}%"


def print_metrics(prefix: str, m) -> None:
    print(
        f"{prefix}"
        f"impr={m.impressions} clicks={m.clicks} ctr={ctr(m.impressions, m.clicks)} "
        f"cost=CA${cad(m.cost_micros):.2f} avg_cpc=CA${cad(m.average_cpc):.2f} "
        f"conv={m.conversions:.2f} all_conv={m.all_conversions:.2f} "
        f"phone_calls={m.phone_calls} phone_impr={m.phone_impressions}"
    )


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    assert cid == "9092212786", f"unexpected customer {cid}"
    ga = client.get_service("GoogleAdsService")

    # Detect calendar year from account "today"
    today_rows = list(
        ga.search(
            customer_id=cid,
            query="SELECT segments.date FROM customer WHERE segments.date DURING TODAY LIMIT 1",
        )
    )
    today_date = today_rows[0].segments.date if today_rows else "2026-12-18"
    year = today_date[:4]
    search_from = f"{year}-12-15"
    pmax_from = f"{year}-12-14"
    # Combined since earliest launch for account rollup
    since = pmax_from

    print(f"=== Account today (account TZ) = {today_date} | customer={cid} ===")
    for row in ga.search(
        customer_id=cid,
        query=(
            "SELECT customer.id, customer.currency_code, customer.descriptive_name, "
            "customer.time_zone FROM customer LIMIT 1"
        ),
    ):
        print(
            f"{row.customer.descriptive_name} | currency={row.customer.currency_code} | "
            f"tz={row.customer.time_zone}"
        )

    print("\n=== CURRENT STATUS ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign.id, campaign.name, campaign.status, campaign.serving_status,
                 campaign.advertising_channel_type, campaign_budget.amount_micros,
                 campaign.primary_status, campaign.primary_status_reasons
          FROM campaign WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
        """,
    ):
        c = row.campaign
        reasons = [getattr(r, "name", str(r)) for r in (c.primary_status_reasons or [])]
        print(
            f"{c.id} | {c.name} | status={c.status.name} | serving={c.serving_status.name} | "
            f"primary={c.primary_status.name} | "
            f"budget=CA${cad(row.campaign_budget.amount_micros):.2f}/day | "
            f"type={c.advertising_channel_type.name}"
        )
        if reasons:
            print(f"  reasons={reasons}")

    windows = [
        ("TODAY", "segments.date DURING TODAY", None),
        ("LAST_7_DAYS", "segments.date DURING LAST_7_DAYS", None),
        (
            f"SINCE_LAUNCH (from {since})",
            f"segments.date BETWEEN '{since}' AND '{today_date}'",
            None,
        ),
    ]

    for label, date_clause, _ in windows:
        print(f"\n=== CAMPAIGNS ({label}) ===")
        q = f"""
          SELECT
            campaign.id, campaign.name, campaign.advertising_channel_type,
            metrics.impressions, metrics.clicks, metrics.cost_micros,
            metrics.average_cpc, metrics.conversions, metrics.all_conversions,
            metrics.phone_calls, metrics.phone_impressions, metrics.ctr
          FROM campaign
          WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
            AND {date_clause}
        """
        rows = list(ga.search(customer_id=cid, query=q))
        by_id = {row.campaign.id: row for row in rows}
        totals = defaultdict(float)
        for camp_id, name in [
            (SEARCH_ID, "Search"),
            (PMAX_ID, "PMax"),
        ]:
            row = by_id.get(camp_id)
            if not row:
                print(f"  {name} ({camp_id}): no rows")
                continue
            m = row.metrics
            print_metrics(f"  {row.campaign.name} | ", m)
            totals["impr"] += m.impressions
            totals["clicks"] += m.clicks
            totals["cost"] += cad(m.cost_micros)
            totals["conv"] += m.conversions
            totals["all_conv"] += m.all_conversions
            totals["phone_calls"] += m.phone_calls
            totals["phone_impr"] += m.phone_impressions
        impr = int(totals["impr"])
        clicks = int(totals["clicks"])
        print(
            f"  TOTAL | impr={impr} clicks={clicks} ctr={ctr(impr, clicks)} "
            f"cost=CA${totals['cost']:.2f} "
            f"avg_cpc=CA${(totals['cost']/clicks) if clicks else 0:.2f} "
            f"conv={totals['conv']:.2f} all_conv={totals['all_conv']:.2f} "
            f"phone_calls={int(totals['phone_calls'])} "
            f"phone_impr={int(totals['phone_impr'])}"
        )

    # Per-campaign since own launch (Search Dec 15 / PMax Dec 14)
    print(f"\n=== SINCE OWN LAUNCH (Search>={search_from}, PMax>={pmax_from}) ===")
    for camp_id, name, start in [
        (SEARCH_ID, "Search", search_from),
        (PMAX_ID, "PMax", pmax_from),
    ]:
        rows = list(
            ga.search(
                customer_id=cid,
                query=f"""
                  SELECT campaign.name,
                    metrics.impressions, metrics.clicks, metrics.cost_micros,
                    metrics.average_cpc, metrics.conversions, metrics.all_conversions,
                    metrics.phone_calls, metrics.phone_impressions
                  FROM campaign
                  WHERE campaign.id = {camp_id}
                    AND segments.date BETWEEN '{start}' AND '{today_date}'
                """,
            )
        )
        if not rows:
            print(f"  {name}: no rows")
            continue
        print_metrics(f"  {rows[0].campaign.name} (from {start}) | ", rows[0].metrics)

    # Daily breakdown since launch
    print(f"\n=== DAILY BY CAMPAIGN ({since} → {today_date}) ===")
    daily = list(
        ga.search(
            customer_id=cid,
            query=f"""
              SELECT segments.date, campaign.id, campaign.name,
                metrics.impressions, metrics.clicks, metrics.cost_micros,
                metrics.average_cpc, metrics.conversions,
                metrics.phone_calls, metrics.phone_impressions
              FROM campaign
              WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
                AND segments.date BETWEEN '{since}' AND '{today_date}'
              ORDER BY segments.date, campaign.id
            """,
        )
    )
    if not daily:
        print("  (none)")
    for row in daily:
        m = row.metrics
        if not (m.impressions or m.clicks or m.cost_micros or m.conversions or m.phone_calls):
            continue
        print(
            f"  {row.segments.date} | {row.campaign.name[:40]:40s} | "
            f"impr={m.impressions} clk={m.clicks} "
            f"cost=CA${cad(m.cost_micros):.2f} cpc=CA${cad(m.average_cpc):.2f} "
            f"conv={m.conversions:.1f} phone={m.phone_calls}/{m.phone_impressions}"
        )

    print("\n=== AD GROUPS Search SINCE_LAUNCH (ENABLED, with activity) ===")
    any_ag = False
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.status,
            metrics.impressions, metrics.clicks, metrics.cost_micros,
            metrics.average_cpc, metrics.conversions, metrics.phone_calls
          FROM ad_group
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group.status = 'ENABLED'
            AND segments.date BETWEEN '{search_from}' AND '{today_date}'
          ORDER BY metrics.cost_micros DESC
        """,
    ):
        m = row.metrics
        if m.impressions or m.clicks or m.cost_micros:
            any_ag = True
            print(
                f"  {row.ad_group.name} | impr={m.impressions} clicks={m.clicks} "
                f"ctr={ctr(m.impressions, m.clicks)} cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f} conv={m.conversions:.2f} "
                f"phone={m.phone_calls}"
            )
    if not any_ag:
        print("  (none with activity)")

    print("\n=== TOP KEYWORDS Search SINCE_LAUNCH (impr>0) ===")
    kws = list(
        ga.search(
            customer_id=cid,
            query=f"""
              SELECT ad_group.name,
                ad_group_criterion.keyword.text,
                ad_group_criterion.keyword.match_type,
                metrics.impressions, metrics.clicks, metrics.cost_micros,
                metrics.average_cpc, metrics.conversions
              FROM keyword_view
              WHERE campaign.id = {SEARCH_ID}
                AND segments.date BETWEEN '{search_from}' AND '{today_date}'
                AND metrics.impressions > 0
              ORDER BY metrics.cost_micros DESC
              LIMIT 30
            """,
        )
    )
    if not kws:
        print("  (none)")
    for row in kws:
        m = row.metrics
        k = row.ad_group_criterion.keyword
        print(
            f"  {k.text} [{k.match_type.name}] @ {row.ad_group.name} | "
            f"impr={m.impressions} clicks={m.clicks} "
            f"cost=CA${cad(m.cost_micros):.2f} avg_cpc=CA${cad(m.average_cpc):.2f} "
            f"conv={m.conversions:.2f}"
        )

    print("\n=== SEARCH TERMS Search SINCE_LAUNCH (impr>0) ===")
    try:
        terms = list(
            ga.search(
                customer_id=cid,
                query=f"""
                  SELECT search_term_view.search_term,
                    metrics.impressions, metrics.clicks, metrics.cost_micros,
                    metrics.average_cpc, metrics.conversions
                  FROM search_term_view
                  WHERE campaign.id = {SEARCH_ID}
                    AND segments.date BETWEEN '{search_from}' AND '{today_date}'
                    AND metrics.impressions > 0
                  ORDER BY metrics.cost_micros DESC
                  LIMIT 30
                """,
            )
        )
        if not terms:
            print("  (none)")
        for row in terms:
            m = row.metrics
            print(
                f"  '{row.search_term_view.search_term}' | "
                f"impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} avg_cpc=CA${cad(m.average_cpc):.2f} "
                f"conv={m.conversions:.2f}"
            )
    except Exception as e:
        print(f"  (search terms query failed: {e})")

    print("\n=== CONVERSION ACTIONS (config) ===")
    for row in ga.search(
        customer_id=cid,
        query="""
          SELECT conversion_action.id, conversion_action.name, conversion_action.type,
                 conversion_action.status, conversion_action.category,
                 conversion_action.primary_for_goal,
                 conversion_action.include_in_conversions_metric
          FROM conversion_action
          WHERE conversion_action.status != 'REMOVED'
        """,
    ):
        a = row.conversion_action
        print(
            f"  {a.id} | {a.name} | {a.type_.name} | {a.category.name} | "
            f"primary={a.primary_for_goal} | in_conv={a.include_in_conversions_metric} | "
            f"{a.status.name}"
        )

    print(f"\n=== CONVERSIONS BY ACTION ({since} → {today_date}) ===")
    try:
        conv_rows = list(
            ga.search(
                customer_id=cid,
                query=f"""
                  SELECT segments.conversion_action_name, segments.conversion_action,
                    metrics.conversions, metrics.all_conversions,
                    metrics.conversions_value, metrics.all_conversions_value
                  FROM campaign
                  WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
                    AND segments.date BETWEEN '{since}' AND '{today_date}'
                    AND metrics.all_conversions > 0
                """,
            )
        )
        if not conv_rows:
            print("  (no conversions recorded)")
        for row in conv_rows:
            print(
                f"  {row.segments.conversion_action_name} | "
                f"conv={row.metrics.conversions:.2f} "
                f"all={row.metrics.all_conversions:.2f} "
                f"value={row.metrics.conversions_value:.2f}"
            )
    except Exception as e:
        print(f"  (conversion breakdown failed: {e})")

    # Account-level conversion stats
    print(f"\n=== ACCOUNT CONVERSION STATS ({since} → {today_date}) ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT metrics.conversions, metrics.all_conversions,
            metrics.conversions_value, metrics.all_conversions_value,
            metrics.impressions, metrics.clicks, metrics.cost_micros
          FROM customer
          WHERE segments.date BETWEEN '{since}' AND '{today_date}'
        """,
    ):
        m = row.metrics
        print(
            f"  account | impr={m.impressions} clicks={m.clicks} "
            f"cost=CA${cad(m.cost_micros):.2f} "
            f"conv={m.conversions:.2f} all_conv={m.all_conversions:.2f} "
            f"value={m.conversions_value:.2f}"
        )


if __name__ == "__main__":
    main()
