from lib import get_client

SEARCH_ID = 24629385744


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    ga = client.get_service("GoogleAdsService")
    have = False
    for row in ga.search(
        customer_id=cid,
        query=f"""
          SELECT campaign_criterion.keyword.text, campaign_criterion.keyword.match_type
          FROM campaign_criterion
          WHERE campaign.id = {SEARCH_ID}
            AND campaign_criterion.type = 'KEYWORD'
            AND campaign_criterion.negative = TRUE
        """,
    ):
        if row.campaign_criterion.keyword.text.lower() == "cpa":
            have = True
            print("already", row.campaign_criterion.keyword.match_type.name)
    if have:
        return
    camp = client.get_service("CampaignService").campaign_path(cid, SEARCH_ID)
    svc = client.get_service("CampaignCriterionService")
    op = client.get_type("CampaignCriterionOperation")
    c = op.create
    c.campaign = camp
    c.negative = True
    c.keyword.text = "cpa"
    c.keyword.match_type = client.enums.KeywordMatchTypeEnum.PHRASE
    svc.mutate_campaign_criteria(customer_id=cid, operations=[op])
    print("added phrase negative cpa")


if __name__ == "__main__":
    main()
