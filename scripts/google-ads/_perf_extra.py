"""Extra breakdown: ad group statuses + PMax network mix."""
from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print("=== ALL Search ad groups since launch ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group.name, ad_group.status,
            metrics.impressions, metrics.clicks, metrics.cost_micros
          FROM ad_group
          WHERE campaign.id = {SEARCH_ID}
            AND segments.date BETWEEN '2026-12-15' AND '2026-12-17'
          ORDER BY metrics.impressions DESC
        """,
    ):
        m = row.metrics
        if not (m.impressions or m.clicks or m.cost_micros):
            continue
        print(
            f"{row.ad_group.status.name:10s} {row.ad_group.name} | "
            f"impr={m.impressions} clk={m.clicks} cost=CA${m.cost_micros/1e6:.2f}"
        )

    print("\n=== PMax by ad network Dec 17 ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT segments.ad_network_type,
            metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.average_cpc
          FROM campaign
          WHERE campaign.id = {PMAX_ID}
            AND segments.date = '2026-12-17'
        """,
    ):
        m = row.metrics
        print(
            f"{row.segments.ad_network_type.name} | "
            f"impr={m.impressions} clk={m.clicks} "
            f"cost=CA${m.cost_micros/1e6:.2f} cpc=CA${m.average_cpc/1e6:.2f}"
        )

    print("\n=== PMax by ad network since launch ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT segments.ad_network_type,
            metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.average_cpc
          FROM campaign
          WHERE campaign.id = {PMAX_ID}
            AND segments.date BETWEEN '2026-12-14' AND '2026-12-17'
        """,
    ):
        m = row.metrics
        print(
            f"{row.segments.ad_network_type.name} | "
            f"impr={m.impressions} clk={m.clicks} "
            f"cost=CA${m.cost_micros/1e6:.2f} cpc=CA${m.average_cpc/1e6:.2f}"
        )


if __name__ == "__main__":
    main()
