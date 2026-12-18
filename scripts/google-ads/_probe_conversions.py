"""Dump conversion actions + PMax locations + Search negatives."""
from lib import get_client

SEARCH_ID = 24629385744
PMAX_ID = 24628595429


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")

    print("=== Conversions ===")
    for row in ga.search(
        customer_id=cid,
        query="""
          SELECT conversion_action.id, conversion_action.name, conversion_action.type,
                 conversion_action.status, conversion_action.category,
                 conversion_action.primary_for_goal
          FROM conversion_action
          WHERE conversion_action.status != 'REMOVED'
        """,
    ):
        a = row.conversion_action
        print(
            f"{a.id} | {a.name} | {a.type_.name} | {a.category.name} | "
            f"primary={a.primary_for_goal} | {a.status.name}"
        )

    print("\n=== PMax geo ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.location.geo_target_constant,
                 campaign_criterion.negative
          FROM campaign_criterion
          WHERE campaign.id = {PMAX_ID}
            AND campaign_criterion.type = 'LOCATION'
        """,
    ):
        c = row.campaign_criterion
        print(c.location.geo_target_constant, "neg=", c.negative)

    print("\n=== Search negatives ===")
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.keyword.text,
                 campaign_criterion.keyword.match_type
          FROM campaign_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_criterion.type = 'KEYWORD'
            AND campaign_criterion.negative = TRUE
        """,
    ):
        k = row.campaign_criterion.keyword
        print(f"{k.match_type.name} '{k.text}'")


if __name__ == "__main__":
    main()
