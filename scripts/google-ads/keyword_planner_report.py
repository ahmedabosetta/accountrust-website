"""
Keyword Planner research for AccounTrust call-first Search (Edmonton / Alberta).

Uses KeywordPlanIdeaService:
  - generate_keyword_ideas (seed expansion)
  - generate_keyword_historical_metrics (exact seed volumes/CPC)
  - generate_keyword_forecast_metrics (rough click/cost at daily budget)

Writes CSV + JSON under scripts/google-ads/reports/ (no secrets).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from google.ads.googleads.errors import GoogleAdsException

from lib import get_client, micros_from_cad

REPORTS_DIR = Path(__file__).resolve().parent / "reports"
LANGUAGE_EN = "languageConstants/1000"
NETWORK_SEARCH = "GOOGLE_SEARCH"

# Correct Canada geos (verified via geo_target_constant)
GEOS = {
    "canada": "geoTargetConstants/2124",
    "alberta": "geoTargetConstants/20113",
    "edmonton": "geoTargetConstants/1001808",
    "calgary": "geoTargetConstants/1001801",
    "st_albert": "geoTargetConstants/1001844",
    "sherwood_park": "geoTargetConstants/1001841",
    "spruce_grove": "geoTargetConstants/1001843",
    "leduc": "geoTargetConstants/1001825",
}

# High-intent CALL seeds (commercial / transactional)
SEED_BATCHES: list[tuple[str, list[str]]] = [
    (
        "local_accounting",
        [
            "accountant edmonton",
            "accounting services edmonton",
            "accounting firm edmonton",
            "small business accountant edmonton",
            "cpa edmonton",
            "chartered accountant edmonton",
            "accountant near me edmonton",
            "business accountant edmonton",
            "accountant alberta",
            "accounting services alberta",
        ],
    ),
    (
        "local_tax_bookkeeping",
        [
            "bookkeeping edmonton",
            "bookkeeper edmonton",
            "tax accountant edmonton",
            "corporate tax edmonton",
            "t2 corporate tax edmonton",
            "personal tax edmonton",
            "payroll edmonton",
            "gst filing edmonton",
            "hst filing edmonton",
            "bookkeeping services edmonton",
            "tax preparation edmonton",
            "corporate tax returns edmonton",
        ],
    ),
    (
        "odoo_local",
        [
            "odoo edmonton",
            "odoo consultant edmonton",
            "odoo implementation edmonton",
            "odoo partner edmonton",
            "odoo alberta",
            "odoo implementation alberta",
            "odoo consultant alberta",
            "odoo canada",
            "odoo implementation canada",
            "odoo consultant canada",
        ],
    ),
]

JUNK_RE = re.compile(
    r"\b("
    r"job|jobs|career|careers|salary|hiring|internship|resume|indeed|"
    r"course|courses|certification|degree|university|college|tutorial|"
    r"diy|template|templates|spreadsheet|wikipedia|wiki|reddit|youtube|"
    r"free|freeware|download|crack|cracked|torrent|cheap|cheapest|"
    r"definition|meaning|what is|sample|example|login|pdf"
    r")\b",
    re.I,
)


def _micros_to_cad(micros: int | None) -> float | None:
    if micros is None:
        return None
    return round(micros / 1_000_000, 2)


def _has_field(msg, name: str) -> bool:
    try:
        return msg._pb.HasField(name)  # type: ignore[attr-defined]
    except (ValueError, AttributeError):
        return getattr(msg, name, None) not in (None, 0, "")


def _metrics_dict(m) -> dict[str, Any]:
    if m is None:
        return {
            "avg_monthly_searches": None,
            "competition": None,
            "competition_index": None,
            "cpc_low_cad": None,
            "cpc_high_cad": None,
            "avg_cpc_cad": None,
        }
    comp = None
    try:
        comp = m.competition.name
    except Exception:  # noqa: BLE001
        comp = str(getattr(m, "competition", None))
    return {
        "avg_monthly_searches": (
            int(m.avg_monthly_searches) if _has_field(m, "avg_monthly_searches") else None
        ),
        "competition": comp,
        "competition_index": (
            int(m.competition_index) if _has_field(m, "competition_index") else None
        ),
        "cpc_low_cad": _micros_to_cad(
            int(m.low_top_of_page_bid_micros)
            if _has_field(m, "low_top_of_page_bid_micros")
            else None
        ),
        "cpc_high_cad": _micros_to_cad(
            int(m.high_top_of_page_bid_micros)
            if _has_field(m, "high_top_of_page_bid_micros")
            else None
        ),
        "avg_cpc_cad": _micros_to_cad(
            int(m.average_cpc_micros) if _has_field(m, "average_cpc_micros") else None
        ),
    }


def _theme_for(text: str) -> str:
    t = text.lower()
    if "odoo" in t:
        return "odoo"
    if any(x in t for x in ("tax", "t2", "t1", "gst", "hst", "payroll", "bookkeep")):
        return "tax_bookkeeping"
    return "accounting"


def _intent_ok(text: str) -> bool:
    return not bool(JUNK_RE.search(text))


def generate_ideas(client, customer_id: str, geo_key: str, seeds: list[str]) -> list[dict]:
    idea_svc = client.get_service("KeywordPlanIdeaService")
    request = client.get_type("GenerateKeywordIdeasRequest")
    request.customer_id = customer_id
    request.language = LANGUAGE_EN
    request.geo_target_constants.append(GEOS[geo_key])
    request.include_adult_keywords = False
    request.keyword_plan_network = client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH
    request.historical_metrics_options.include_average_cpc = True
    request.keyword_seed.keywords.extend(seeds[:20])

    out: list[dict] = []
    try:
        for page in idea_svc.generate_keyword_ideas(request=request):
            # pager yields GenerateKeywordIdeaResult
            text = page.text
            metrics = _metrics_dict(page.keyword_idea_metrics)
            out.append(
                {
                    "source": "ideas",
                    "geo": geo_key,
                    "seed_batch": ",".join(seeds[:3]),
                    "keyword": text,
                    "theme": _theme_for(text),
                    "intent_ok": _intent_ok(text),
                    **metrics,
                }
            )
    except GoogleAdsException as ex:
        print(f"  ideas failed geo={geo_key}: {ex.failure.errors[0].message}", file=sys.stderr)
    return out


def historical_metrics(
    client, customer_id: str, geo_key: str, keywords: list[str]
) -> list[dict]:
    idea_svc = client.get_service("KeywordPlanIdeaService")
    request = client.get_type("GenerateKeywordHistoricalMetricsRequest")
    request.customer_id = customer_id
    request.language = LANGUAGE_EN
    request.geo_target_constants.append(GEOS[geo_key])
    request.include_adult_keywords = False
    request.keyword_plan_network = client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH
    request.historical_metrics_options.include_average_cpc = True
    # API allows up to 10k; keep batches modest
    out: list[dict] = []
    for i in range(0, len(keywords), 500):
        chunk = keywords[i : i + 500]
        request.keywords.clear()
        request.keywords.extend(chunk)
        try:
            resp = idea_svc.generate_keyword_historical_metrics(request=request)
        except GoogleAdsException as ex:
            print(
                f"  hist failed geo={geo_key}: {ex.failure.errors[0].message}",
                file=sys.stderr,
            )
            continue
        for row in resp.results:
            metrics = _metrics_dict(row.keyword_metrics)
            out.append(
                {
                    "source": "historical",
                    "geo": geo_key,
                    "seed_batch": "seed_list",
                    "keyword": row.text,
                    "theme": _theme_for(row.text),
                    "intent_ok": _intent_ok(row.text),
                    "close_variants": list(row.close_variants),
                    **metrics,
                }
            )
    return out


def forecast_budget(
    client,
    customer_id: str,
    geo_keys: list[str],
    keywords: list[str],
    daily_budget_cad: float,
    max_cpc_cad: float,
) -> dict[str, Any]:
    """Rough Search forecast for a keyword list at a daily budget."""
    idea_svc = client.get_service("KeywordPlanIdeaService")
    request = client.get_type("GenerateKeywordForecastMetricsRequest")
    request.customer_id = customer_id
    request.currency_code = "CAD"

    campaign = request.campaign
    campaign.language_constants.append(LANGUAGE_EN)
    for gk in geo_keys:
        campaign.geo_target_constants.append(GEOS[gk])

    # Maximize clicks with daily target ≈ budget (good for call volume)
    mcb = campaign.bidding_strategy.maximize_clicks_bidding_strategy
    mcb.daily_target_spend_micros = micros_from_cad(daily_budget_cad)
    mcb.max_cpc_bid_ceiling_micros = micros_from_cad(max_cpc_cad)

    ag = client.get_type("ForecastAdGroup")
    for text in keywords[:50]:
        ki = client.get_type("KeywordInfo")
        ki.text = text
        ki.match_type = client.enums.KeywordMatchTypeEnum.PHRASE
        ag.keywords.append(ki)
    campaign.ad_groups.append(ag)

    try:
        resp = idea_svc.generate_keyword_forecast_metrics(request=request)
    except GoogleAdsException as ex:
        return {"error": ex.failure.errors[0].message}

    m = resp.campaign_forecast_metrics
    return {
        "daily_budget_cad": daily_budget_cad,
        "max_cpc_cad": max_cpc_cad,
        "impressions": getattr(m, "impressions", None),
        "clicks": _micros_safe_float(getattr(m, "clicks", None)),
        "average_cpc_cad": _micros_to_cad(
            int(m.average_cpc_micros) if _has_field(m, "average_cpc_micros") else None
        ),
        "cost_cad": _micros_to_cad(
            int(m.cost_micros) if _has_field(m, "cost_micros") else None
        ),
        "click_through_rate": getattr(m, "click_through_rate", None),
        "conversions": getattr(m, "conversions", None),
        "conversion_rate": getattr(m, "conversion_rate", None),
    }


def _micros_safe_float(v) -> float | None:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_live_keywords(client, customer_id: str, campaign_id: int) -> set[str]:
    ga = client.get_service("GoogleAdsService")
    out: set[str] = set()
    for row in ga.search(
        customer_id=customer_id,
        query=f"""
          SELECT ad_group_criterion.keyword.text
          FROM ad_group_criterion
          WHERE campaign.id = {campaign_id}
            AND ad_group_criterion.type = 'KEYWORD'
            AND ad_group_criterion.negative = FALSE
        """,
    ):
        out.add(row.ad_group_criterion.keyword.text.lower())
    return out


def write_reports(rows: list[dict], forecasts: dict, meta: dict) -> tuple[Path, Path]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = REPORTS_DIR / f"keyword_planner_calls_{stamp}.json"
    csv_path = REPORTS_DIR / f"keyword_planner_calls_{stamp}.csv"
    latest_json = REPORTS_DIR / "keyword_planner_calls_latest.json"
    latest_csv = REPORTS_DIR / "keyword_planner_calls_latest.csv"

    payload = {"meta": meta, "forecasts": forecasts, "keywords": rows}
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    latest_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    fields = [
        "source",
        "geo",
        "theme",
        "keyword",
        "intent_ok",
        "avg_monthly_searches",
        "competition",
        "competition_index",
        "cpc_low_cad",
        "cpc_high_cad",
        "avg_cpc_cad",
        "in_live_campaign",
        "seed_batch",
    ]
    for path in (csv_path, latest_csv):
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow(r)
    return json_path, csv_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--campaign-id",
        type=int,
        default=24629385744,
        help="Search campaign to mark in_live_campaign",
    )
    args = parser.parse_args()

    client, creds = get_client()
    customer_id = creds["customer_id"]
    print(f"Keyword Planner report for customer {customer_id}")

    live = load_live_keywords(client, customer_id, args.campaign_id)
    print(f"Live Search keywords: {len(live)}")

    all_rows: list[dict] = []
    seed_texts: list[str] = []
    for batch_name, seeds in SEED_BATCHES:
        seed_texts.extend(seeds)
        print(f"\n=== Historical metrics: {batch_name} (Edmonton) ===")
        hist = historical_metrics(client, customer_id, "edmonton", seeds)
        print(f"  got {len(hist)} rows")
        all_rows.extend(hist)

        print(f"=== Ideas: {batch_name} (Edmonton) ===")
        ideas = generate_ideas(client, customer_id, "edmonton", seeds)
        print(f"  got {len(ideas)} ideas")
        all_rows.extend(ideas)

        print(f"=== Ideas: {batch_name} (Alberta) ===")
        ideas_ab = generate_ideas(client, customer_id, "alberta", seeds)
        print(f"  got {len(ideas_ab)} ideas")
        all_rows.extend(ideas_ab)

    # Deduplicate: prefer edmonton historical > edmonton ideas > alberta
    best: dict[tuple[str, str], dict] = {}
    priority = {"historical": 0, "ideas": 1}

    def rank(r: dict) -> tuple:
        return (
            0 if r["geo"] == "edmonton" else 1,
            priority.get(r["source"], 9),
            -(r.get("avg_monthly_searches") or 0),
        )

    for r in sorted(all_rows, key=rank):
        key = (r["geo"], r["keyword"].lower())
        if key not in best:
            best[key] = r

    rows = list(best.values())
    for r in rows:
        r["in_live_campaign"] = r["keyword"].lower() in live

    rows.sort(
        key=lambda r: (
            0 if r.get("intent_ok") else 1,
            0 if r.get("geo") == "edmonton" else 1,
            -(r.get("avg_monthly_searches") or 0),
            r.get("cpc_low_cad") or 999,
        )
    )

    # Forecasts for call-first keyword set (edmonton presence)
    call_kw = [
        "accountant edmonton",
        "accounting services edmonton",
        "accounting firm edmonton",
        "small business accountant edmonton",
        "bookkeeping edmonton",
        "bookkeeper edmonton",
        "tax accountant edmonton",
        "corporate tax edmonton",
        "payroll edmonton",
        "gst filing edmonton",
        "odoo edmonton",
        "odoo consultant edmonton",
        "odoo implementation edmonton",
        "odoo partner edmonton",
        "odoo alberta",
        "odoo implementation alberta",
    ]
    forecasts: dict[str, Any] = {}
    for budget in (20.0, 28.0, 30.0):
        print(f"\n=== Forecast Edmonton @ CA${budget}/day ===")
        forecasts[f"edmonton_max_clicks_{int(budget)}"] = forecast_budget(
            client,
            customer_id,
            ["edmonton", "st_albert", "sherwood_park", "spruce_grove", "leduc"],
            call_kw,
            daily_budget_cad=budget,
            max_cpc_cad=8.0,
        )
        print(forecasts[f"edmonton_max_clicks_{int(budget)}"])

    # Alberta Odoo-only forecast slice
    forecasts["alberta_odoo_20"] = forecast_budget(
        client,
        customer_id,
        ["alberta"],
        [
            "odoo edmonton",
            "odoo alberta",
            "odoo consultant edmonton",
            "odoo implementation alberta",
            "odoo partner edmonton",
            "odoo canada",
        ],
        daily_budget_cad=20.0,
        max_cpc_cad=12.0,
    )

    api_blocked = any(
        isinstance(v, dict) and v.get("error") and "explorer access" in str(v.get("error")).lower()
        for v in forecasts.values()
    ) or len(rows) == 0

    # Industry-informed planning estimates when Keyword Planner API is Explorer-blocked.
    # Labeled clearly — NOT official Keyword Planner pulls.
    planning_estimates = {
        "disclaimer": (
            "Google Ads developer token is on Explorer access; KeywordPlanIdeaService "
            "(ideas / historical metrics / forecast) is blocked until Basic or Standard "
            "access is approved. Figures below are planning ranges for Edmonton/Alberta "
            "commercial intent (accounting/tax/Odoo), not live Keyword Planner API data."
        ),
        "themes": {
            "local_accounting_edmonton": {
                "example_keywords": [
                    "accountant edmonton",
                    "accounting services edmonton",
                    "accounting firm edmonton",
                    "small business accountant edmonton",
                ],
                "est_avg_monthly_searches_note": "Low–mid hundreds combined local variants (city-intent)",
                "est_cpc_low_cad": 3.0,
                "est_cpc_high_cad": 12.0,
                "est_typical_cpc_cad": "5–9",
                "competition": "MEDIUM–HIGH",
            },
            "local_tax_bookkeeping_edmonton": {
                "example_keywords": [
                    "bookkeeping edmonton",
                    "tax accountant edmonton",
                    "corporate tax edmonton",
                    "payroll edmonton",
                    "gst filing edmonton",
                ],
                "est_avg_monthly_searches_note": "Seasonal; tax terms spike Jan–Apr",
                "est_cpc_low_cad": 2.5,
                "est_cpc_high_cad": 14.0,
                "est_typical_cpc_cad": "4–10",
                "competition": "MEDIUM–HIGH",
            },
            "odoo_edmonton_alberta": {
                "example_keywords": [
                    "odoo edmonton",
                    "odoo consultant edmonton",
                    "odoo implementation alberta",
                    "odoo partner edmonton",
                ],
                "est_avg_monthly_searches_note": "Very low volume locally; high intent when searched",
                "est_cpc_low_cad": 4.0,
                "est_cpc_high_cad": 18.0,
                "est_typical_cpc_cad": "6–14",
                "competition": "LOW–MEDIUM volume / HIGH value",
            },
        },
        "budget_scenarios_cad": {
            "search_20_day": {
                "daily": 20,
                "monthly_approx": 600,
                "est_clicks_day": "2–5",
                "est_calls_day_note": "0–1 qualified calls typical early; not guaranteed",
                "impression_share_note": "Limited; loses auctions to higher bids on head terms",
            },
            "search_28_day_recommended": {
                "daily": 28,
                "monthly_approx": 840,
                "est_clicks_day": "3–7",
                "est_calls_day_note": "Slightly better auction presence for local call intent",
                "impression_share_note": "Still partial coverage of Edmonton accounting demand",
            },
            "search_30_plus_pmax_10": {
                "daily_total": 40,
                "search": 30,
                "pmax": 10,
                "note": "Best near-term call bias within CA$40 total",
            },
            "meaningful_odoo_canada_later": {
                "daily_search_suggested": "60–100",
                "note": "National Odoo coverage needs higher budget; defer past 48h call push",
            },
        },
        "api_access": {
            "status": "explorer_blocked" if api_blocked else "ok",
            "fix": "python keyword_planner_report.py",
            "upgrade": "Apply for Basic access in Google Ads API Center, then re-run",
        },
    }

    meta = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "customer_id": customer_id,
        "currency": "CAD",
        "language": "en",
        "network": "GOOGLE_SEARCH",
        "objective": "maximize_qualified_calls_24_48h",
        "seed_count": len(seed_texts),
        "row_count": len(rows),
        "live_keyword_count": len(live),
        "geos": GEOS,
        "keyword_planner_api_blocked": api_blocked,
        "planning_estimates": planning_estimates,
    }
    json_path, csv_path = write_reports(rows, forecasts, meta)
    print(f"\nWrote {json_path}")
    print(f"Wrote {csv_path}")

    # Console summary tables
    print("\n=== TOP Edmonton intent-ok by volume ===")
    shown = 0
    for r in rows:
        if r["geo"] != "edmonton" or not r["intent_ok"]:
            continue
        print(
            f"{r['avg_monthly_searches'] or 0:>6} | "
            f"CPC {r['cpc_low_cad']}-{r['cpc_high_cad']} | "
            f"{r['competition']} | {r['keyword']}"
            f"{' [LIVE]' if r['in_live_campaign'] else ''}"
        )
        shown += 1
        if shown >= 40:
            break


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Failed: {exc}", file=sys.stderr)
        sys.exit(1)
