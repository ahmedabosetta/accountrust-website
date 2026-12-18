"""
Create a custom conversion goal with only the new WEBPAGE form actions,
attach it to Search + PMax, so Maximize Conversions ignores the broken pageview.
Also try pausing CODELESS via status-only mutate with explicit enum int.
"""
from __future__ import annotations

import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client

CUSTOMER = "9092212786"
CONTACT_ID = "7946578789"
APPT_ID = "7946578792"
BROKEN_ID = "7939326174"
SEARCH_RN = f"customers/{CUSTOMER}/campaigns/24629385744"
PMAX_RN = f"customers/{CUSTOMER}/campaigns/24628595429"
GOAL_NAME = "AccounTrust – Form submits only"


def ga_errors(ex: GoogleAdsException) -> str:
    return "; ".join(e.message for e in ex.failure.errors)


def try_pause_broken(client, customer_id: str) -> None:
    """WEBPAGE_CODELESS is immutable via API — document UI step only."""
    _ = (client, customer_id)
    print(
        f"CODELESS {BROKEN_ID} cannot be mutated via API "
        "(status/primary/value/name all denied)."
    )
    print(
        "  UI required: Goals > Conversions > 'Submit lead form' > "
        "set as Secondary / turn off 'Include in Conversions' / or Remove."
    )


def list_custom_goals(client, customer_id: str) -> dict[str, object]:
    ga = client.get_service("GoogleAdsService")
    q = """
        SELECT custom_conversion_goal.resource_name, custom_conversion_goal.id,
               custom_conversion_goal.name, custom_conversion_goal.status,
               custom_conversion_goal.conversion_actions
        FROM custom_conversion_goal
    """
    out = {}
    for row in ga.search(customer_id=customer_id, query=q):
        g = row.custom_conversion_goal
        out[g.name] = g
        print(
            f"  existing custom goal: id={g.id} name={g.name} "
            f"status={g.status.name} actions={list(g.conversion_actions)}"
        )
    return out


def ensure_custom_goal(client, customer_id: str) -> str:
    existing = list_custom_goals(client, customer_id)
    actions = [
        f"customers/{CUSTOMER}/conversionActions/{CONTACT_ID}",
        f"customers/{CUSTOMER}/conversionActions/{APPT_ID}",
    ]
    svc = client.get_service("CustomConversionGoalService")
    if GOAL_NAME in existing:
        g = existing[GOAL_NAME]
        op = client.get_type("CustomConversionGoalOperation")
        op.update.resource_name = g.resource_name
        op.update.status = client.enums.CustomConversionGoalStatusEnum.ENABLED
        # replace conversion_actions
        op.update.conversion_actions.extend(actions)
        op.update_mask.CopyFrom(
            field_mask_pb2.FieldMask(paths=["status", "conversion_actions"])
        )
        try:
            svc.mutate_custom_conversion_goals(
                customer_id=customer_id, operations=[op]
            )
            print(f"Updated custom goal {g.resource_name}")
        except GoogleAdsException as ex:
            print(f"Update custom goal failed: {ga_errors(ex)}")
        return g.resource_name

    op = client.get_type("CustomConversionGoalOperation")
    create = op.create
    create.name = GOAL_NAME
    create.status = client.enums.CustomConversionGoalStatusEnum.ENABLED
    create.conversion_actions.extend(actions)
    try:
        resp = svc.mutate_custom_conversion_goals(
            customer_id=customer_id, operations=[op]
        )
        rn = resp.results[0].resource_name
        print(f"Created custom goal: {rn}")
        return rn
    except GoogleAdsException as ex:
        print(f"Create custom goal failed: {ga_errors(ex)}")
        raise


def attach_goal_to_campaigns(client, customer_id: str, goal_rn: str) -> None:
    """Set ConversionGoalCampaignConfig to use custom goal."""
    ga = client.get_service("GoogleAdsService")
    svc = client.get_service("ConversionGoalCampaignConfigService")

    for campaign_rn, label in ((SEARCH_RN, "Search"), (PMAX_RN, "PMax")):
        q = f"""
            SELECT conversion_goal_campaign_config.resource_name,
                   conversion_goal_campaign_config.campaign,
                   conversion_goal_campaign_config.custom_conversion_goal,
                   conversion_goal_campaign_config.goal_config_level
            FROM conversion_goal_campaign_config
            WHERE conversion_goal_campaign_config.campaign = '{campaign_rn}'
        """
        rows = list(ga.search(customer_id=customer_id, query=q))
        if not rows:
            print(f"  {label}: no conversion_goal_campaign_config row found")
            # try create
            op = client.get_type("ConversionGoalCampaignConfigOperation")
            c = op.create
            c.campaign = campaign_rn
            c.custom_conversion_goal = goal_rn
            c.goal_config_level = client.enums.GoalConfigLevelEnum.CAMPAIGN
            try:
                svc.mutate_conversion_goal_campaign_configs(
                    customer_id=customer_id, operations=[op]
                )
                print(f"  {label}: created campaign goal config -> custom")
            except GoogleAdsException as ex:
                print(f"  {label}: create config failed: {ga_errors(ex)}")
            continue

        cfg = rows[0].conversion_goal_campaign_config
        print(
            f"  {label}: current level={cfg.goal_config_level.name} "
            f"custom={cfg.custom_conversion_goal}"
        )
        op = client.get_type("ConversionGoalCampaignConfigOperation")
        op.update.resource_name = cfg.resource_name
        op.update.custom_conversion_goal = goal_rn
        op.update.goal_config_level = client.enums.GoalConfigLevelEnum.CAMPAIGN
        op.update_mask.CopyFrom(
            field_mask_pb2.FieldMask(
                paths=["custom_conversion_goal", "goal_config_level"]
            )
        )
        try:
            svc.mutate_conversion_goal_campaign_configs(
                customer_id=customer_id, operations=[op]
            )
            print(f"  {label}: attached custom goal {goal_rn}")
        except GoogleAdsException as ex:
            print(f"  {label}: attach failed: {ga_errors(ex)}")


def enable_book_appointment_customer_goal(client, customer_id: str) -> None:
    ga = client.get_service("GoogleAdsService")
    svc = client.get_service("CustomerConversionGoalService")
    q = """
        SELECT customer_conversion_goal.resource_name,
               customer_conversion_goal.category,
               customer_conversion_goal.origin,
               customer_conversion_goal.biddable
        FROM customer_conversion_goal
    """
    found = False
    for row in ga.search(customer_id=customer_id, query=q):
        g = row.customer_conversion_goal
        print(
            f"  customer goal {g.category.name}/{g.origin.name} biddable={g.biddable}"
        )
        if g.category.name == "BOOK_APPOINTMENT" and g.origin.name == "WEBSITE":
            found = True
            if not g.biddable:
                op = client.get_type("CustomerConversionGoalOperation")
                op.update.resource_name = g.resource_name
                op.update.biddable = True
                op.update_mask.CopyFrom(
                    field_mask_pb2.FieldMask(paths=["biddable"])
                )
                try:
                    svc.mutate_customer_conversion_goals(
                        customer_id=customer_id, operations=[op]
                    )
                    print("  Enabled BOOK_APPOINTMENT/WEBSITE customer goal")
                except GoogleAdsException as ex:
                    print(f"  Enable BOOK_APPOINTMENT failed: {ga_errors(ex)}")
    if not found:
        print("  BOOK_APPOINTMENT/WEBSITE customer goal not listed yet (may appear after UI sync)")


def main() -> None:
    client, creds = get_client()
    cid = creds["customer_id"]
    print("=== Pause broken CODELESS ===")
    try_pause_broken(client, cid)
    print("\n=== Customer goals ===")
    enable_book_appointment_customer_goal(client, cid)
    print("\n=== Custom conversion goal ===")
    goal_rn = ensure_custom_goal(client, cid)
    print("\n=== Attach to campaigns ===")
    attach_goal_to_campaigns(client, cid, goal_rn)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
