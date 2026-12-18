"""One-shot live CPC / cost / clicks report for AccounTrust."""

from __future__ import annotations

from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429


def cad(micros: int | float) -> float:
    return micros / 1_000_000.0


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print("=== Account ===")
    for row in ga.search(
        customer_id=cid,
        query=(
            "SELECT customer.id, customer.currency_code, customer.descriptive_name "
            "FROM customer LIMIT 1"
        ),
    ):
        print(
            f"{row.customer.descriptive_name} | {row.customer.id} | "
            f"{row.customer.currency_code}"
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
        reasons = list(c.primary_status_reasons) if c.primary_status_reasons else []
        reason_names = [getattr(r, "name", str(r)) for r in reasons]
        print(
            f"{c.id} | {c.name} | status={c.status.name} | "
            f"serving={c.serving_status.name} | primary={c.primary_status.name} | "
            f"budget=CA${cad(row.campaign_budget.amount_micros):.2f}/day | "
            f"type={c.advertising_channel_type.name}"
        )
        if reason_names:
            print(f"  primary_status_reasons={reason_names}")

    def print_campaigns(label: str, date_clause: str) -> None:
        print(f"\n=== CAMPAIGNS ({label}) ===")
        q = f"""
          SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            campaign.serving_status,
            campaign.advertising_channel_type,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.average_cpc,
            metrics.conversions,
            metrics.phone_calls,
            metrics.all_conversions
          FROM campaign
          WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})
            AND {date_clause}
        """
        rows = list(ga.search(customer_id=cid, query=q))
        if not rows:
            print("  (no rows)")
            return
        for row in rows:
            c = row.campaign
            m = row.metrics
            print(
                f"{c.id} | {c.name} | status={c.status.name} | "
                f"serving={c.serving_status.name} | type={c.advertising_channel_type.name}"
            )
            print(
                f"  impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f} "
                f"conv={m.conversions:.2f} phone_calls={m.phone_calls} "
                f"all_conv={m.all_conversions:.2f}"
            )

    for label, clause in [
        ("LAST_7_DAYS", "segments.date DURING LAST_7_DAYS"),
        ("TODAY", "segments.date DURING TODAY"),
    ]:
        print_campaigns(label, clause)

    print("\n=== AD GROUPS Search LAST_7_DAYS (ENABLED with activity) ===")
    any_ag = False
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT
            ad_group.id, ad_group.name, ad_group.status,
            metrics.impressions, metrics.clicks, metrics.cost_micros,
            metrics.average_cpc, metrics.conversions, metrics.phone_calls
          FROM ad_group
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group.status = 'ENABLED'
            AND segments.date DURING LAST_7_DAYS
          ORDER BY metrics.cost_micros DESC
        """,
    ):
        m = row.metrics
        if m.impressions or m.clicks or m.cost_micros:
            any_ag = True
            print(
                f"{row.ad_group.name} | impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f} "
                f"conv={m.conversions:.2f} phone={m.phone_calls}"
            )
    if not any_ag:
        print("  (none with impressions/clicks/cost)")

    print("\n=== TOP KEYWORDS Search LAST_7_DAYS by cost ===")
    kw_rows = list(
        ga.search(
            customer_id=cid,
            query=f"""
              SELECT
                ad_group.name,
                ad_group_criterion.keyword.text,
                ad_group_criterion.keyword.match_type,
                metrics.impressions, metrics.clicks, metrics.cost_micros,
                metrics.average_cpc, metrics.conversions
              FROM keyword_view
              WHERE campaign.id = {SEARCH_ID}
                AND segments.date DURING LAST_7_DAYS
                AND metrics.impressions > 0
              ORDER BY metrics.cost_micros DESC
              LIMIT 25
            """,
        )
    )
    if not kw_rows:
        print("  (no keyword rows with impressions)")
    else:
        for row in kw_rows:
            m = row.metrics
            k = row.ad_group_criterion.keyword
            print(
                f"{k.text} [{k.match_type.name}] @ {row.ad_group.name} | "
                f"impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f} "
                f"conv={m.conversions:.2f}"
            )

    print("\n=== AD GROUPS Search TODAY (with activity) ===")
    any_ag_today = False
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT
            ad_group.name,
            metrics.impressions, metrics.clicks, metrics.cost_micros,
            metrics.average_cpc
          FROM ad_group
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group.status = 'ENABLED'
            AND segments.date DURING TODAY
          ORDER BY metrics.impressions DESC
        """,
    ):
        m = row.metrics
        if m.impressions or m.clicks or m.cost_micros:
            any_ag_today = True
            print(
                f"{row.ad_group.name} | impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f}"
            )
    if not any_ag_today:
        print("  (none with impressions/clicks/cost)")

    print("\n=== TOP KEYWORDS Search TODAY by impressions ===")
    kw_today = list(
        ga.search(
            customer_id=cid,
            query=f"""
              SELECT
                ad_group.name,
                ad_group_criterion.keyword.text,
                ad_group_criterion.keyword.match_type,
                metrics.impressions, metrics.clicks, metrics.cost_micros,
                metrics.average_cpc
              FROM keyword_view
              WHERE campaign.id = {SEARCH_ID}
                AND segments.date DURING TODAY
                AND metrics.impressions > 0
              ORDER BY metrics.impressions DESC
              LIMIT 25
            """,
        )
    )
    if not kw_today:
        print("  (no keyword rows with impressions)")
    else:
        for row in kw_today:
            m = row.metrics
            k = row.ad_group_criterion.keyword
            print(
                f"{k.text} [{k.match_type.name}] @ {row.ad_group.name} | "
                f"impr={m.impressions} clicks={m.clicks} "
                f"cost=CA${cad(m.cost_micros):.2f} "
                f"avg_cpc=CA${cad(m.average_cpc):.2f}"
            )


if __name__ == "__main__":
    main()
