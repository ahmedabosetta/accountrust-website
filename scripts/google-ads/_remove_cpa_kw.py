"""Remove CPA trademark-risk keywords from Search."""
from lib import get_client

SEARCH_ID = 24629385744


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    svc = client.get_service("AdGroupCriterionService")
    ops = []
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT ad_group_criterion.resource_name, ad_group_criterion.keyword.text,
                 ad_group.name
          FROM ad_group_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
            AND ad_group_criterion.keyword.text LIKE '%cpa%'
        """,
    ):
        print(
            f"Removing [{row.ad_group.name}] '{row.ad_group_criterion.keyword.text}'"
        )
        op = client.get_type("AdGroupCriterionOperation")
        op.remove = row.ad_group_criterion.resource_name
        ops.append(op)
    if ops:
        svc.mutate_ad_group_criteria(customer_id=cid, operations=ops)
        print(f"Removed {len(ops)}")
    else:
        print("None found")


if __name__ == "__main__":
    main()
