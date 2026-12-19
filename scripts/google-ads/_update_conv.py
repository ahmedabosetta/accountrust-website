"""Read-only: which conversion actions fired."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import get_client  # noqa: E402

client, creds = get_client()
cid = creds["customer_id"]
ga = client.get_service("GoogleAdsService")

print("=== CONVERSIONS BY ACTION (Dec 14-19, all conv) ===")
for r in ga.search(
    customer_id=cid,
    query="""
  SELECT campaign.id, campaign.name, segments.date, segments.conversion_action_name,
         metrics.all_conversions, metrics.conversions
  FROM campaign
  WHERE campaign.id IN (24629385744, 24628595429)
  AND segments.date BETWEEN '2026-12-14' AND '2026-12-19'
  AND metrics.all_conversions > 0
""",
):
    print(
        f"{r.segments.date} {r.campaign.name[:20]} | {r.segments.conversion_action_name} | "
        f"all={r.metrics.all_conversions} conv={r.metrics.conversions}"
    )

print("=== TODAY'S ACCOUNT BUDGET SPEND CHECK ===")
for r in ga.search(
    customer_id=cid,
    query="""
  SELECT campaign.id, campaign.name, segments.date, metrics.cost_micros, metrics.average_cpc,
         metrics.clicks
  FROM campaign
  WHERE campaign.id = 24629385744
  AND segments.date BETWEEN '2026-12-17' AND '2026-12-19'
""",
):
    m = r.metrics
    print(
        f"{r.segments.date} cost={m.cost_micros/1e6:.2f} clicks={m.clicks} avgcpc={m.average_cpc/1e6:.2f}"
    )
print("DONE")
