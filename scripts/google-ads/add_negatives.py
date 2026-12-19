"""Add campaign-level phrase negatives to the Search campaign. Dry run unless --apply.

Usage: python add_negatives.py "term one" "term two" --apply
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import get_client  # noqa: E402

CAMPAIGN_ID = "24629385744"
NEGATIVES = [a.strip().lower() for a in sys.argv[1:] if not a.startswith("--") and a.strip()]
if not NEGATIVES:
    sys.exit("Pass at least one negative term.")

apply = "--apply" in sys.argv
client, creds = get_client()
cid = creds["customer_id"]
ga = client.get_service("GoogleAdsService")

existing = set()
for r in ga.search(
    customer_id=cid,
    query=f"""
  SELECT campaign.id, campaign_criterion.keyword.text, campaign_criterion.keyword.match_type
  FROM campaign_criterion
  WHERE campaign.id = {CAMPAIGN_ID} AND campaign_criterion.negative = TRUE
  AND campaign_criterion.type = KEYWORD
""",
):
    existing.add(r.campaign_criterion.keyword.text.lower())

keywords = set()
for r in ga.search(
    customer_id=cid,
    query=f"""
  SELECT campaign.id, ad_group_criterion.keyword.text
  FROM ad_group_criterion
  WHERE campaign.id = {CAMPAIGN_ID} AND ad_group_criterion.type = KEYWORD
  AND ad_group_criterion.negative = FALSE AND ad_group_criterion.status = ENABLED
""",
):
    keywords.add(r.ad_group_criterion.keyword.text.lower())

ops = []
svc = client.get_service("CampaignCriterionService")
for text in NEGATIVES:
    if text in existing:
        print(f"SKIP exists: {text}")
        continue
    blocked = [k for k in keywords if f" {text} " in f" {k} "]
    if blocked:
        print(f"SKIP would block {blocked}: {text}")
        continue
    op = client.get_type("CampaignCriterionOperation")
    c = op.create
    c.campaign = client.get_service("CampaignService").campaign_path(cid, CAMPAIGN_ID)
    c.negative = True
    c.keyword.text = text
    c.keyword.match_type = client.enums.KeywordMatchTypeEnum.PHRASE
    ops.append(op)
    print(f"ADD: {text}")

if apply and ops:
    res = svc.mutate_campaign_criteria(customer_id=cid, operations=ops)
    print(f"APPLIED {len(res.results)}")
elif not apply:
    print(f"DRY RUN: {len(ops)} to add (use --apply)")
