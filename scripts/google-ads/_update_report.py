"""Read-only performance snapshot."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import get_client  # noqa: E402

client, creds = get_client()
cid = creds["customer_id"]
ga = client.get_service("GoogleAdsService")


def rows(q: str):
    return list(ga.search(customer_id=cid, query=q))


print("=== CAMPAIGN STATUS ===")
for r in rows(
    """
  SELECT campaign.id, campaign.name, campaign.status, campaign.primary_status,
         campaign.primary_status_reasons, campaign_budget.amount_micros
  FROM campaign
  WHERE campaign.id IN (24629385744, 24628595429)
"""
):
    c = r.campaign
    print(
        f"{c.name} | {c.status.name} | {c.primary_status.name} "
        f"{[x.name for x in c.primary_status_reasons]} | CA${r.campaign_budget.amount_micros/1e6:.0f}/day"
    )

print("=== BY DAY (since Dec 14) ===")
for r in rows(
    """
  SELECT campaign.id, campaign.name, segments.date, metrics.impressions, metrics.clicks,
         metrics.cost_micros, metrics.conversions, metrics.phone_calls
  FROM campaign
  WHERE campaign.id IN (24629385744, 24628595429)
  AND segments.date BETWEEN '2026-12-14' AND '2026-12-19'
  ORDER BY segments.date
"""
):
    m = r.metrics
    if m.impressions or m.clicks:
        print(
            f"{r.segments.date} {r.campaign.name[:22]:22} impr={m.impressions} "
            f"clicks={m.clicks} cost={m.cost_micros/1e6:.2f} conv={m.conversions} calls={m.phone_calls}"
        )

print("=== TOTALS SINCE LAUNCH ===")
tot = {}
for r in rows(
    """
  SELECT campaign.id, campaign.name, metrics.impressions, metrics.clicks, metrics.cost_micros,
         metrics.conversions, metrics.phone_calls, metrics.search_impression_share,
         metrics.search_rank_lost_impression_share, metrics.search_budget_lost_impression_share
  FROM campaign
  WHERE campaign.id IN (24629385744, 24628595429)
  AND segments.date BETWEEN '2026-12-14' AND '2026-12-19'
"""
):
    m = r.metrics
    t = tot.setdefault(r.campaign.name, [0, 0, 0, 0, 0])
    t[0] += m.impressions
    t[1] += m.clicks
    t[2] += m.cost_micros
    t[3] += m.conversions
    t[4] += m.phone_calls
for name, t in tot.items():
    print(f"{name}: impr={t[0]} clicks={t[1]} cost=CA${t[2]/1e6:.2f} conv={t[3]} calls={t[4]}")

print("=== SEARCH IS (Search campaign, last 3 days) ===")
for r in rows(
    """
  SELECT campaign.id, segments.date, metrics.search_impression_share,
         metrics.search_rank_lost_impression_share, metrics.search_budget_lost_impression_share
  FROM campaign
  WHERE campaign.id = 24629385744 AND segments.date BETWEEN '2026-12-16' AND '2026-12-19'
  ORDER BY segments.date
"""
):
    m = r.metrics
    print(
        f"{r.segments.date} IS={m.search_impression_share:.2f} "
        f"lostRank={m.search_rank_lost_impression_share:.2f} "
        f"lostBudget={m.search_budget_lost_impression_share:.2f}"
    )

print("=== AD GROUPS (Search, since Dec 18) ===")
for r in rows(
    """
  SELECT campaign.id, ad_group.name, ad_group.status, metrics.impressions, metrics.clicks,
         metrics.cost_micros, metrics.average_cpc, metrics.conversions, metrics.phone_calls
  FROM ad_group
  WHERE campaign.id = 24629385744 AND segments.date BETWEEN '2026-12-18' AND '2026-12-19'
"""
):
    m = r.metrics
    if m.impressions or m.clicks:
        print(
            f"{r.ad_group.name} [{r.ad_group.status.name}] impr={m.impressions} clicks={m.clicks} "
            f"cost={m.cost_micros/1e6:.2f} cpc={m.average_cpc/1e6:.2f} conv={m.conversions} calls={m.phone_calls}"
        )

print("=== TOP KEYWORDS (since Dec 18) ===")
for r in rows(
    """
  SELECT campaign.id, ad_group.name, ad_group_criterion.keyword.text,
         ad_group_criterion.keyword.match_type, metrics.impressions, metrics.clicks,
         metrics.cost_micros
  FROM keyword_view
  WHERE campaign.id = 24629385744 AND segments.date BETWEEN '2026-12-18' AND '2026-12-19'
  ORDER BY metrics.impressions DESC
  LIMIT 15
"""
):
    m = r.metrics
    if m.impressions:
        print(
            f"{r.ad_group_criterion.keyword.text} [{r.ad_group_criterion.keyword.match_type.name}] "
            f"impr={m.impressions} clicks={m.clicks} cost={m.cost_micros/1e6:.2f}"
        )

print("=== SEARCH TERMS (since Dec 18) ===")
for r in rows(
    """
  SELECT campaign.id, search_term_view.search_term, metrics.impressions, metrics.clicks,
         metrics.cost_micros
  FROM search_term_view
  WHERE campaign.id = 24629385744 AND segments.date BETWEEN '2026-12-18' AND '2026-12-19'
  ORDER BY metrics.impressions DESC
  LIMIT 20
"""
):
    m = r.metrics
    print(
        f"{r.search_term_view.search_term}: impr={m.impressions} clicks={m.clicks} "
        f"cost={m.cost_micros/1e6:.2f}"
    )

print("DONE")

