"""Read-only day report for the Search campaign. Usage: python _day_report.py 2026-12-19"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import get_client  # noqa: E402

DAY = sys.argv[1] if len(sys.argv) > 1 else "2026-12-19"
CAMPAIGN_ID = "24629385744"

client, creds = get_client()
cid = creds["customer_id"]
ga = client.get_service("GoogleAdsService")


def rows(q: str):
    return list(ga.search(customer_id=cid, query=q))


where = f"campaign.id = {CAMPAIGN_ID} AND segments.date = '{DAY}'"

print(f"=== {DAY} CAMPAIGN ===")
for r in rows(
    f"""SELECT campaign.id, metrics.impressions, metrics.clicks, metrics.cost_micros,
    metrics.average_cpc, metrics.ctr, metrics.conversions, metrics.all_conversions,
    metrics.phone_calls, metrics.phone_impressions FROM campaign WHERE {where}"""
):
    m = r.metrics
    print(
        f"impr={m.impressions} clicks={m.clicks} cost=CA${m.cost_micros/1e6:.2f} "
        f"cpc=CA${m.average_cpc/1e6:.2f} ctr={m.ctr:.2%} conv={m.conversions} "
        f"all_conv={m.all_conversions} calls={m.phone_calls} phone_impr={m.phone_impressions}"
    )

print("=== CONVERSIONS BY ACTION ===")
for r in rows(
    f"""SELECT campaign.id, segments.conversion_action_name, metrics.all_conversions
    FROM campaign WHERE {where} AND metrics.all_conversions > 0"""
):
    print(f"{r.segments.conversion_action_name}: {r.metrics.all_conversions}")

print("=== AD GROUPS ===")
for r in rows(
    f"""SELECT campaign.id, ad_group.name, metrics.impressions, metrics.clicks,
    metrics.cost_micros, metrics.conversions FROM ad_group WHERE {where}"""
):
    m = r.metrics
    if m.impressions:
        print(
            f"{r.ad_group.name}: impr={m.impressions} clicks={m.clicks} "
            f"cost=CA${m.cost_micros/1e6:.2f} conv={m.conversions}"
        )

print("=== KEYWORDS ===")
for r in rows(
    f"""SELECT campaign.id, ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type,
    metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
    FROM keyword_view WHERE {where} ORDER BY metrics.cost_micros DESC"""
):
    m = r.metrics
    if m.impressions:
        print(
            f"{r.ad_group_criterion.keyword.text} [{r.ad_group_criterion.keyword.match_type.name}] "
            f"impr={m.impressions} clicks={m.clicks} cost=CA${m.cost_micros/1e6:.2f} conv={m.conversions}"
        )

print("=== SEARCH TERMS ===")
for r in rows(
    f"""SELECT campaign.id, search_term_view.search_term, search_term_view.status,
    metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
    FROM search_term_view WHERE {where} ORDER BY metrics.impressions DESC"""
):
    m = r.metrics
    print(
        f"{r.search_term_view.search_term} | impr={m.impressions} clicks={m.clicks} "
        f"cost=CA${m.cost_micros/1e6:.2f} conv={m.conversions}"
    )
print("DONE")
