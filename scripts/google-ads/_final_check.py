"""Read-only final verification of Ads recovery settings."""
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


print("CUSTOMER", cid)
print("=== CAMPAIGNS ===")
for r in rows(
    """
  SELECT campaign.id, campaign.name, campaign.status, campaign.advertising_channel_type,
         campaign_budget.amount_micros, campaign.target_spend.cpc_bid_ceiling_micros,
         campaign.network_settings.target_google_search,
         campaign.network_settings.target_search_network,
         campaign.network_settings.target_content_network,
         campaign.primary_status, campaign.primary_status_reasons,
         campaign.bidding_strategy_type
  FROM campaign
  WHERE campaign.id IN (24629385744, 24628595429)
"""
):
    c = r.campaign
    b = r.campaign_budget
    ceil = c.target_spend.cpc_bid_ceiling_micros if c.target_spend else 0
    print(f"{c.id} | {c.name} | {c.status.name} | {c.advertising_channel_type.name}")
    print(
        f"  bid={c.bidding_strategy_type.name} ceil_cpc_cad={(ceil/1e6) if ceil else None} "
        f"budget_cad={b.amount_micros/1e6}"
    )
    print(
        f"  search={c.network_settings.target_google_search} "
        f"partners={c.network_settings.target_search_network} "
        f"display={c.network_settings.target_content_network}"
    )
    print(
        f"  primary={c.primary_status.name} "
        f"reasons={[x.name for x in c.primary_status_reasons]}"
    )

print("=== AD GROUPS ===")
for r in rows(
    """
  SELECT ad_group.id, ad_group.name, ad_group.status
  FROM ad_group
  WHERE campaign.id = 24629385744
  ORDER BY ad_group.name
"""
):
    print(f"  {r.ad_group.status.name:8} {r.ad_group.name}")

enabled = 0
other = 0
for r in rows(
    """
  SELECT ad_group_criterion.status, ad_group.status
  FROM ad_group_criterion
  WHERE campaign.id = 24629385744 AND ad_group_criterion.type = KEYWORD
"""
):
    if r.ad_group.status.name == "ENABLED" and r.ad_group_criterion.status.name == "ENABLED":
        enabled += 1
    else:
        other += 1
print(f"=== KEYWORDS enabled_in_enabled_ags={enabled} other={other}")

print("=== RSAs ===")
for r in rows(
    """
  SELECT ad_group.name, ad_group_ad.status, ad_group_ad.ad.final_urls,
         ad_group_ad.policy_summary.approval_status, ad_group_ad.ad_strength,
         ad_group_ad.ad.responsive_search_ad.headlines
  FROM ad_group_ad
  WHERE campaign.id = 24629385744 AND ad_group_ad.ad.type = RESPONSIVE_SEARCH_AD
"""
):
    urls = list(r.ad_group_ad.ad.final_urls)
    heads = [h.text for h in r.ad_group_ad.ad.responsive_search_ad.headlines]
    free = any("Free 15" in h for h in heads)
    print(
        f"  {r.ad_group_ad.status.name:8} {r.ad_group.name} | "
        f"approval={r.ad_group_ad.policy_summary.approval_status.name} "
        f"strength={r.ad_group_ad.ad_strength.name} free15={free}"
    )
    print(f"    urls={urls}")

print("=== LANGUAGES ===")
for r in rows(
    """
  SELECT campaign_criterion.language.language_constant, campaign_criterion.status
  FROM campaign_criterion
  WHERE campaign.id = 24629385744 AND campaign_criterion.type = LANGUAGE
"""
):
    print(" ", r.campaign_criterion.language.language_constant, r.campaign_criterion.status.name)

print("=== CALLOUTS / SNIPPETS ===")
n_callouts = 0
for r in rows(
    """
  SELECT campaign.id, asset.type, asset.callout_asset.callout_text,
         asset.structured_snippet_asset.header, asset.structured_snippet_asset.values,
         campaign_asset.status
  FROM campaign_asset
  WHERE campaign.id = 24629385744 AND asset.type IN (CALLOUT, STRUCTURED_SNIPPET)
"""
):
    a = r.asset
    if a.type.name == "CALLOUT":
        n_callouts += 1
        print(f"  CALLOUT {r.campaign_asset.status.name}: {a.callout_asset.callout_text}")
    else:
        print(
            f"  SNIPPET {r.campaign_asset.status.name}: "
            f"{a.structured_snippet_asset.header} -> {list(a.structured_snippet_asset.values)}"
        )
print(f"  callout_count={n_callouts}")

print("=== METRICS ===")
for period in ["TODAY", "LAST_7_DAYS"]:
    for r in rows(
        f"""
      SELECT campaign.id, campaign.name, metrics.impressions, metrics.clicks,
             metrics.cost_micros, metrics.conversions, metrics.phone_calls
      FROM campaign
      WHERE campaign.id IN (24629385744, 24628595429)
      AND segments.date DURING {period}
    """
    ):
        print(
            f"  {period} {r.campaign.name}: impr={r.metrics.impressions} "
            f"clicks={r.metrics.clicks} cost={r.metrics.cost_micros/1e6:.2f} "
            f"conv={r.metrics.conversions} calls={r.metrics.phone_calls}"
        )

print("=== CONVERSION ACTIONS ===")
for r in rows(
    """
  SELECT conversion_action.id, conversion_action.name, conversion_action.status,
         conversion_action.primary_for_goal, conversion_action.type
  FROM conversion_action
  WHERE conversion_action.status != REMOVED
"""
):
    ca = r.conversion_action
    print(
        f"  {ca.id} primary={ca.primary_for_goal} {ca.status.name} "
        f"{ca.type.name}: {ca.name}"
    )

print("DONE")
