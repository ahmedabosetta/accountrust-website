"""AccounTrust Google Ads recovery — Phase 1 (idempotent).

Dry-run by default: every mutate is sent with validate_only=True so the API
checks it without changing anything. Pass --apply to mutate for real.

    python recovery_phase1.py            # validate only
    python recovery_phase1.py --apply    # apply changes
"""
from __future__ import annotations

import argparse
import re
import sys

from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

from lib import get_client, micros_from_cad

SEARCH_ID = 24629385744
PMAX_ID = 24628595429
CUSTOM_GOAL_ID = 6460534630
CALL_ACTION_ID = 179
CPC_CEILING_CAD = 8.00
SEARCH_BUDGET_CAD = 40.00
CALL_VALUE_CAD = 60.0
LANGUAGES = {"English": 1000, "French": 1002}

ACCOUNTING_URL = "https://www.accountrustsvcs.com/en/accounting/"
ODOO_URL = "https://www.accountrustsvcs.com/en/odoo/"

INTRO_HEADLINE = "Free 15-Min Intro Call"
INTRO_RE = re.compile(r"free 15-minute intro call", re.I)
BANNED_RE = re.compile(r"odoo partner|\bpartner\b.*odoo|\bcertified\b", re.I)

AD_GROUPS = {
    "Local Accounting Edmonton": {
        "url": ACCOUNTING_URL,
        "keywords": [
            "accountant", "small business accountant", "accounting firm",
            "accounting services", "accountant near me", "year end accounting",
            "corporate accountant",
        ],
        # Weakest existing line is swapped out when the intro line is missing.
        "replace_headline": "Phone Us Today",
        "replace_description": "Ready to talk? Call now or book a consultation on our site.",
        "intro_description": "Book a free 15-minute intro call with an Edmonton accountant. No obligation.",
        "spare_headlines": ["Fixed Monthly Pricing", "Year-End & T2 Filing"],
    },
    "Local Tax Bookkeeping Edmonton": {
        "url": ACCOUNTING_URL,
        "keywords": [
            "bookkeeping services", "bookkeeper", "small business bookkeeping",
            "corporate tax accountant", "t2 corporate tax return", "corporate tax return",
            "payroll services", "gst return filing", "tax accountant",
        ],
        "replace_headline": "Call Our Edmonton Team",
        "replace_description": "Need tax help fast? Call AccounTrust or book a consultation online.",
        "intro_description": "Need tax help? Book a free 15-minute intro call with our Edmonton tax team.",
        "spare_headlines": ["Fixed Monthly Pricing", "T2 & GST Filing Help"],
    },
    "Odoo Edmonton Alberta": {
        "url": ODOO_URL,
        "keywords": [
            "odoo implementation", "odoo consultant", "odoo accounting", "odoo erp",
            "odoo implementation services",
        ],
        "replace_headline": "Call AccounTrust",
        "replace_description": "Ready to implement Odoo? Talk to AccounTrust Services in Edmonton.",
        "intro_description": "Planning Odoo? Book a free 15-minute intro call with our Edmonton team.",
        "spare_headlines": ["Odoo Set Up by Accountants", "Odoo + Canadian Tax"],
    },
}

NEGATIVES = [
    "h&r block", "h and r block", "hr block", "liberty tax", "turbotax",
    "wealthsimple tax", "simpletax", "ufile", "software", "app", "login", "sign in",
    "download", "free software", "jobs", "job", "career", "salary", "hiring", "course",
    "certification", "degree", "template", "excel", "diy", "how to", "reddit", "wiki",
    "government of canada", "cra login", "my account",
]

CALLOUTS = [
    "Free 15-Min Intro Call", "Fixed Monthly Pricing", "Edmonton-Based Team",
    "Year-End & T2 Filing", "Odoo Setup by Accountants", "Payroll & GST Filing",
]
SNIPPET_HEADER = "Services"
SNIPPET_VALUES = [
    "Bookkeeping", "Corporate Tax (T2)", "Personal Tax (T1)", "Payroll",
    "GST/HST Filing", "Odoo ERP",
]


class Runner:
    def __init__(self, apply: bool) -> None:
        self.apply = apply
        self.client, creds = get_client()
        self.cid = creds["customer_id"]
        self.ga = self.client.get_service("GoogleAdsService")
        self.results: list[tuple[str, str, str, str]] = []
        self.campaign_rn = f"customers/{self.cid}/campaigns/{SEARCH_ID}"

    # ---------- helpers ----------
    def search(self, query: str):
        return list(self.ga.search(customer_id=self.cid, query=query))

    def record(self, step: str, item: str, status: str, detail: str = "") -> None:
        self.results.append((step, item, status, detail))
        print(f"[{status:>9}] {step} | {item} {('— ' + detail) if detail else ''}")

    def enum(self, name: str):
        return getattr(self.client.enums, name)

    def mask(self, *paths: str):
        return field_mask_pb2.FieldMask(paths=list(paths))

    @staticmethod
    def err(ex: GoogleAdsException) -> str:
        bits = []
        for e in ex.failure.errors:
            code = next(
                (f"{k}={v}" for k, v in _error_code_items(e.error_code)), ""
            )
            msg = f"{code}: {e.message}" if code else e.message
            if e.details and e.details.policy_violation_details:
                pvd = e.details.policy_violation_details
                msg += f" [policy={pvd.key.policy_name} text={pvd.key.violating_text!r}]"
            if e.details and e.details.policy_finding_details:
                topics = [
                    f"{t.topic}/{t.type_.name}"
                    for t in e.details.policy_finding_details.policy_topic_entries
                ]
                msg += f" [topics={','.join(topics)}]"
            bits.append(msg)
        return " | ".join(bits)

    def mutate(self, service: str, method: str, operations: list, **extra):
        svc = self.client.get_service(service)
        request = {
            "customer_id": self.cid,
            "operations": operations,
            "validate_only": not self.apply,
            **extra,
        }
        return getattr(svc, method)(request=request)

    def run_op(self, step: str, item: str, service: str, method: str, ops: list) -> object | None:
        try:
            resp = self.mutate(service, method, ops)
        except GoogleAdsException as ex:
            self.record(step, item, "FAILED", self.err(ex))
            return None
        self.record(step, item, "APPLIED" if self.apply else "VALIDATED")
        return resp

    # ---------- 1. bidding / networks / languages ----------
    def bidding(self) -> None:
        step = "1 Bidding"
        row = self.search(f"""
            SELECT campaign.bidding_strategy_type, campaign.target_spend.cpc_bid_ceiling_micros,
                   campaign.network_settings.target_google_search,
                   campaign.network_settings.target_search_network,
                   campaign.network_settings.target_content_network
            FROM campaign WHERE campaign.id = {SEARCH_ID}""")[0].campaign
        ceiling = micros_from_cad(CPC_CEILING_CAD)
        if (
            row.bidding_strategy_type.name == "TARGET_SPEND"
            and row.target_spend.cpc_bid_ceiling_micros == ceiling
        ):
            self.record(step, "Maximize Clicks, CPC ceiling CA$8.00", "SKIPPED", "already set")
        else:
            op = self.client.get_type("CampaignOperation")
            op.update.resource_name = self.campaign_rn
            op.update.target_spend.cpc_bid_ceiling_micros = ceiling
            op.update_mask.CopyFrom(self.mask("target_spend.cpc_bid_ceiling_micros"))
            self.run_op(step, f"{row.bidding_strategy_type.name} -> Maximize Clicks, ceiling CA$8.00",
                        "CampaignService", "mutate_campaigns", [op])

        ns = row.network_settings
        if ns.target_google_search and not ns.target_search_network and not ns.target_content_network:
            self.record(step, "Networks: Google Search only", "SKIPPED", "already set")
        else:
            op = self.client.get_type("CampaignOperation")
            op.update.resource_name = self.campaign_rn
            op.update.network_settings.target_google_search = True
            op.update.network_settings.target_search_network = False
            op.update.network_settings.target_content_network = False
            op.update_mask.CopyFrom(self.mask(
                "network_settings.target_google_search",
                "network_settings.target_search_network",
                "network_settings.target_content_network",
            ))
            self.run_op(step, "Search Partners OFF, Display OFF, Google Search ON",
                        "CampaignService", "mutate_campaigns", [op])

        have = {
            r.campaign_criterion.language.language_constant
            for r in self.search(f"""
                SELECT campaign.id, campaign_criterion.language.language_constant
                FROM campaign_criterion
                WHERE campaign.id = {SEARCH_ID} AND campaign_criterion.type = 'LANGUAGE'""")
        }
        for name, lid in LANGUAGES.items():
            rn = f"languageConstants/{lid}"
            if rn in have:
                self.record(step, f"Language {name}", "SKIPPED", "already targeted")
                continue
            op = self.client.get_type("CampaignCriterionOperation")
            op.create.campaign = self.campaign_rn
            op.create.language.language_constant = rn
            self.run_op(step, f"Language {name} ({lid})",
                        "CampaignCriterionService", "mutate_campaign_criteria", [op])

    # ---------- 2. keywords ----------
    def ad_groups(self) -> dict[str, str]:
        return {
            r.ad_group.name: r.ad_group.resource_name
            for r in self.search(f"""
                SELECT ad_group.name, ad_group.resource_name FROM ad_group
                WHERE campaign.id = {SEARCH_ID} AND ad_group.status = 'ENABLED'""")
        }

    def keywords(self) -> None:
        step = "2 Keywords"
        ags = self.ad_groups()
        existing: dict[str, set[tuple[str, str]]] = {}
        for r in self.search(f"""
            SELECT ad_group.name, ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type
            FROM ad_group_criterion
            WHERE campaign.id = {SEARCH_ID} AND ad_group_criterion.type = 'KEYWORD'
              AND ad_group_criterion.negative = FALSE AND ad_group_criterion.status != 'REMOVED'"""):
            existing.setdefault(r.ad_group.name, set()).add(
                (r.ad_group_criterion.keyword.text.lower(), r.ad_group_criterion.keyword.match_type.name)
            )
        for ag_name, cfg in AD_GROUPS.items():
            if ag_name not in ags:
                self.record(step, ag_name, "FAILED", "enabled ad group not found")
                continue
            for text in cfg["keywords"]:
                for match in ("PHRASE", "EXACT"):
                    item = f"{ag_name}: [{match}] {text}"
                    if (text, match) in existing.get(ag_name, set()):
                        self.record(step, item, "SKIPPED", "duplicate")
                        continue
                    op = self.client.get_type("AdGroupCriterionOperation")
                    c = op.create
                    c.ad_group = ags[ag_name]
                    c.status = self.enum("AdGroupCriterionStatusEnum").ENABLED
                    c.keyword.text = text
                    c.keyword.match_type = getattr(self.enum("KeywordMatchTypeEnum"), match)
                    self.run_op(step, item, "AdGroupCriterionService", "mutate_ad_group_criteria", [op])

    # ---------- 3. negatives ----------
    def negatives(self) -> None:
        step = "3 Negatives"
        existing = {
            (r.campaign_criterion.keyword.text.lower(), r.campaign_criterion.keyword.match_type.name)
            for r in self.search(f"""
                SELECT campaign.id, campaign_criterion.keyword.text, campaign_criterion.keyword.match_type
                FROM campaign_criterion
                WHERE campaign.id = {SEARCH_ID} AND campaign_criterion.type = 'KEYWORD'
                  AND campaign_criterion.negative = TRUE""")
        }
        positives = [
            r.ad_group_criterion.keyword.text.lower()
            for r in self.search(f"""
                SELECT ad_group_criterion.keyword.text FROM ad_group_criterion
                WHERE campaign.id = {SEARCH_ID} AND ad_group.status = 'ENABLED'
                  AND ad_group_criterion.type = 'KEYWORD' AND ad_group_criterion.negative = FALSE
                  AND ad_group_criterion.status != 'REMOVED'""")
        ]
        positives += [k for cfg in AD_GROUPS.values() for k in cfg["keywords"]]
        for neg in NEGATIVES:
            item = f'"{neg}" (phrase)'
            if (neg, "PHRASE") in existing:
                self.record(step, item, "SKIPPED", "already exists")
                continue
            blocked = [p for p in set(positives) if _phrase_blocks(neg, p)]
            if blocked:
                self.record(step, item, "SKIPPED", f"would block keyword(s): {', '.join(sorted(blocked))}")
                continue
            op = self.client.get_type("CampaignCriterionOperation")
            op.create.campaign = self.campaign_rn
            op.create.negative = True
            op.create.keyword.text = neg
            op.create.keyword.match_type = self.enum("KeywordMatchTypeEnum").PHRASE
            note = ""
            if any(t == neg for t, _ in existing):
                note = " (only non-phrase version existed)"
            self.run_op(step, item + note, "CampaignCriterionService", "mutate_campaign_criteria", [op])

    # ---------- 4. RSAs ----------
    def rsas(self) -> None:
        step = "4 RSAs"
        rows = self.search(f"""
            SELECT ad_group.name, ad_group.resource_name, ad_group_ad.resource_name, ad_group_ad.status,
                   ad_group_ad.ad.resource_name, ad_group_ad.ad.final_urls,
                   ad_group_ad.ad.responsive_search_ad.headlines,
                   ad_group_ad.ad.responsive_search_ad.descriptions,
                   ad_group_ad.ad.responsive_search_ad.path1, ad_group_ad.ad.responsive_search_ad.path2
            FROM ad_group_ad
            WHERE campaign.id = {SEARCH_ID} AND ad_group.status = 'ENABLED'
              AND ad_group_ad.status = 'ENABLED' AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'""")
        for r in rows:
            ag = r.ad_group.name
            cfg = AD_GROUPS.get(ag)
            if not cfg:
                continue
            ad = r.ad_group_ad.ad
            rsa = ad.responsive_search_ad
            headlines = [(h.text, h.pinned_field) for h in rsa.headlines]
            descriptions = [(d.text, d.pinned_field) for d in rsa.descriptions]
            changes: list[str] = []

            def fix_banned(lines, spares, kind):
                out = []
                for text, pin in lines:
                    if BANNED_RE.search(text):
                        used = {t for t, _ in lines} | {t for t, _ in out}
                        repl = next((s for s in spares if s not in used), None)
                        if repl is None:
                            raise RuntimeError(f"no spare {kind} to replace {text!r}")
                        changes.append(f"replaced {kind} {text!r} -> {repl!r}")
                        out.append((repl, pin))
                    else:
                        out.append((text, pin))
                return out

            headlines = fix_banned(headlines, cfg["spare_headlines"], "headline")
            descriptions = fix_banned(descriptions, [cfg["intro_description"]], "description")

            if not any(t == INTRO_HEADLINE for t, _ in headlines):
                if len(headlines) < 15:
                    headlines.append((INTRO_HEADLINE, None))
                    changes.append(f"added headline {INTRO_HEADLINE!r}")
                else:
                    idx = next((i for i, (t, _) in enumerate(headlines) if t == cfg["replace_headline"]), len(headlines) - 1)
                    changes.append(f"headline {headlines[idx][0]!r} -> {INTRO_HEADLINE!r}")
                    headlines[idx] = (INTRO_HEADLINE, headlines[idx][1])
            if not any(INTRO_RE.search(t) for t, _ in descriptions):
                if len(descriptions) < 4:
                    descriptions.append((cfg["intro_description"], None))
                    changes.append("added intro-call description")
                else:
                    idx = next((i for i, (t, _) in enumerate(descriptions) if t == cfg["replace_description"]), len(descriptions) - 1)
                    changes.append(f"description {descriptions[idx][0]!r} -> intro-call line")
                    descriptions[idx] = (cfg["intro_description"], descriptions[idx][1])

            urls_ok = list(ad.final_urls) == [cfg["url"]]
            if not urls_ok:
                changes.append(f"final_urls {list(ad.final_urls)} -> [{cfg['url']}]")

            for t, _ in headlines:
                assert len(t) <= 30 and not re.search(r"\d{3}\D?\d{3}\D?\d{4}", t), t
            for t, _ in descriptions:
                assert len(t) <= 90, t

            item = f"{ag} ad {ad.resource_name.split('/')[-1]}"
            if not changes:
                self.record(step, item, "SKIPPED", "already compliant")
                continue

            op = self.client.get_type("AdOperation")
            upd = op.update
            upd.resource_name = ad.resource_name
            upd.final_urls.append(cfg["url"])
            self._fill_rsa(upd.responsive_search_ad, headlines, descriptions)
            op.update_mask.CopyFrom(self.mask(
                "final_urls", "responsive_search_ad.headlines", "responsive_search_ad.descriptions",
            ))
            try:
                self.mutate("AdService", "mutate_ads", [op])
                self.record(step, item + " (updated in place)", "APPLIED" if self.apply else "VALIDATED",
                            "; ".join(changes))
                continue
            except GoogleAdsException as ex:
                in_place_err = self.err(ex)
                print(f"   in-place update rejected, falling back to copy: {in_place_err}")

            create = self.client.get_type("AdGroupAdOperation")
            new = create.create
            new.ad_group = r.ad_group.resource_name
            new.status = self.enum("AdGroupAdStatusEnum").ENABLED
            new.ad.final_urls.append(cfg["url"])
            new.ad.responsive_search_ad.path1 = rsa.path1
            new.ad.responsive_search_ad.path2 = rsa.path2
            self._fill_rsa(new.ad.responsive_search_ad, headlines, descriptions)
            if self.run_op(step, item + " -> new RSA copy", "AdGroupAdService", "mutate_ad_group_ads", [create]) is None:
                continue
            pause = self.client.get_type("AdGroupAdOperation")
            pause.update.resource_name = r.ad_group_ad.resource_name
            pause.update.status = self.enum("AdGroupAdStatusEnum").PAUSED
            pause.update_mask.CopyFrom(self.mask("status"))
            self.run_op(step, item + " old RSA paused", "AdGroupAdService", "mutate_ad_group_ads", [pause])

    def _fill_rsa(self, rsa, headlines, descriptions) -> None:
        for text, pin in headlines:
            a = self.client.get_type("AdTextAsset")
            a.text = text
            if pin:
                a.pinned_field = pin
            rsa.headlines.append(a)
        for text, pin in descriptions:
            a = self.client.get_type("AdTextAsset")
            a.text = text
            if pin:
                a.pinned_field = pin
            rsa.descriptions.append(a)

    # ---------- 5. assets ----------
    def assets(self) -> None:
        step = "5 Assets"
        rows = self.search(f"""
            SELECT campaign.id, campaign_asset.field_type, campaign_asset.status, asset.resource_name,
                   asset.callout_asset.callout_text, asset.structured_snippet_asset.header,
                   asset.structured_snippet_asset.values,
                   asset.call_asset.phone_number, asset.call_asset.call_conversion_reporting_state,
                   asset.call_asset.call_conversion_action, asset.call_asset.ad_schedule_targets
            FROM campaign_asset
            WHERE campaign.id = {SEARCH_ID} AND campaign_asset.status != 'REMOVED'
              AND campaign_asset.field_type IN ('CALLOUT', 'STRUCTURED_SNIPPET', 'CALL')""")
        callouts = {r.asset.callout_asset.callout_text for r in rows if r.campaign_asset.field_type.name == "CALLOUT"}
        snippets = {r.asset.structured_snippet_asset.header for r in rows if r.campaign_asset.field_type.name == "STRUCTURED_SNIPPET"}

        for text in CALLOUTS:
            assert len(text) <= 25, text
            if text in callouts:
                self.record(step, f"Callout {text!r}", "SKIPPED", "already linked")
                continue
            aop = self.client.get_type("AssetOperation")
            aop.create.callout_asset.callout_text = text
            self._create_and_link(step, f"Callout {text!r}", aop, "CALLOUT")

        if SNIPPET_HEADER in snippets:
            self.record(step, f"Snippet {SNIPPET_HEADER}", "SKIPPED", "already linked")
        else:
            aop = self.client.get_type("AssetOperation")
            aop.create.structured_snippet_asset.header = SNIPPET_HEADER
            aop.create.structured_snippet_asset.values.extend(SNIPPET_VALUES)
            self._create_and_link(step, f"Snippet {SNIPPET_HEADER}: {', '.join(SNIPPET_VALUES)}", aop, "STRUCTURED_SNIPPET")

    def _create_and_link(self, step: str, item: str, aop, field_type: str) -> None:
        try:
            resp = self.mutate("AssetService", "mutate_assets", [aop])
        except GoogleAdsException as ex:
            self.record(step, item, "FAILED", self.err(ex))
            return
        if not self.apply:
            self.record(step, item, "VALIDATED", "asset ok; link validated on --apply")
            return
        lop = self.client.get_type("CampaignAssetOperation")
        lop.create.campaign = self.campaign_rn
        lop.create.asset = resp.results[0].resource_name
        lop.create.field_type = getattr(self.enum("AssetFieldTypeEnum"), field_type)
        self.run_op(step, item, "CampaignAssetService", "mutate_campaign_assets", [lop])

    def call_asset(self, call_action_rn: str, resource_level: bool) -> None:
        step = "5 Assets"
        rows = self.search(f"""
            SELECT campaign.id, asset.resource_name, asset.call_asset.phone_number,
                   asset.call_asset.call_conversion_reporting_state,
                   asset.call_asset.call_conversion_action, asset.call_asset.ad_schedule_targets
            FROM campaign_asset
            WHERE campaign.id = {SEARCH_ID} AND campaign_asset.field_type = 'CALL'
              AND campaign_asset.status != 'REMOVED'""")
        if not rows:
            self.record(step, "Call asset", "FAILED", "no call asset linked to Search")
            return
        state_enum = self.enum("CallConversionReportingStateEnum")
        # Resource-level only when the action is a real, editable resource;
        # otherwise account level, which customer.call_reporting_setting points at 179.
        if resource_level:
            state = state_enum.USE_RESOURCE_LEVEL_CALL_CONVERSION_ACTION
            label = f"resource-level {call_action_rn.split('/')[-1]}"
        else:
            state = state_enum.USE_ACCOUNT_LEVEL_CALL_CONVERSION_ACTION
            label = f"account-level (customer call setting -> {CALL_ACTION_ID})"
        for r in rows:
            ca = r.asset.call_asset
            item = f"Call asset {ca.phone_number} -> {label}"
            if (
                ca.call_conversion_reporting_state == state
                and (not resource_level or ca.call_conversion_action == call_action_rn)
                and not ca.ad_schedule_targets
            ):
                self.record(step, item, "SKIPPED", "already set, no ad schedule")
                continue
            op = self.client.get_type("AssetOperation")
            op.update.resource_name = r.asset.resource_name
            op.update.call_asset.call_conversion_reporting_state = state
            paths = ["call_asset.call_conversion_reporting_state"]
            if resource_level:
                op.update.call_asset.call_conversion_action = call_action_rn
                paths.append("call_asset.call_conversion_action")
            if ca.ad_schedule_targets:
                paths.append("call_asset.ad_schedule_targets")
            op.update_mask.CopyFrom(self.mask(*paths))
            self.run_op(step, item, "AssetService", "mutate_assets", [op])

    # ---------- 6. calls as conversions ----------
    def call_conversion(self) -> bool:
        """Configure action 179. Returns True if the API accepted it.

        179 is the account's system "Calls from ads" action: it is referenced by
        customer.call_reporting_setting but is not a conversion_action resource,
        and AD_CALL actions cannot be created via the API, so there is no fallback.
        """
        step = "6 Calls"
        rn179 = f"customers/{self.cid}/conversionActions/{CALL_ACTION_ID}"
        op = self.client.get_type("ConversionActionOperation")
        u = op.update
        u.resource_name = rn179
        u.phone_call_duration_seconds = 60
        u.primary_for_goal = True
        u.counting_type = self.enum("ConversionActionCountingTypeEnum").ONE_PER_CLICK
        u.value_settings.default_value = CALL_VALUE_CAD
        u.value_settings.default_currency_code = "CAD"
        u.value_settings.always_use_default_value = True
        op.update_mask.CopyFrom(self.mask(
            "phone_call_duration_seconds", "primary_for_goal", "counting_type",
            "value_settings.default_value", "value_settings.default_currency_code",
            "value_settings.always_use_default_value",
        ))
        return self.run_op(step, f"Conversion action {CALL_ACTION_ID} 'Calls from ads' (60s, primary, one, CA$60)",
                           "ConversionActionService", "mutate_conversion_actions", [op]) is not None

    def call_goals(self, call_action_rn: str) -> None:
        step = "6 Calls"
        cust = self.search("""
            SELECT customer_conversion_goal.resource_name, customer_conversion_goal.biddable
            FROM customer_conversion_goal
            WHERE customer_conversion_goal.category = 'PHONE_CALL_LEAD'
              AND customer_conversion_goal.origin = 'CALL_FROM_ADS'""")
        for r in cust:
            g = r.customer_conversion_goal
            if g.biddable:
                self.record(step, "Customer goal PHONE_CALL_LEAD/CALL_FROM_ADS biddable", "SKIPPED", "already biddable")
                continue
            op = self.client.get_type("CustomerConversionGoalOperation")
            op.update.resource_name = g.resource_name
            op.update.biddable = True
            op.update_mask.CopyFrom(self.mask("biddable"))
            self.run_op(step, "Customer goal PHONE_CALL_LEAD/CALL_FROM_ADS biddable=true",
                        "CustomerConversionGoalService", "mutate_customer_conversion_goals", [op])
        if not cust:
            self.record(step, "Customer goal PHONE_CALL_LEAD/CALL_FROM_ADS", "FAILED", "goal row not found")

        camp = self.search(f"""
            SELECT campaign.id, campaign_conversion_goal.resource_name, campaign_conversion_goal.biddable
            FROM campaign_conversion_goal
            WHERE campaign.id = {SEARCH_ID}
              AND campaign_conversion_goal.category = 'PHONE_CALL_LEAD'
              AND campaign_conversion_goal.origin = 'CALL_FROM_ADS'""")
        for r in camp:
            g = r.campaign_conversion_goal
            if g.biddable:
                self.record(step, "Search campaign goal PHONE_CALL_LEAD biddable", "SKIPPED", "already biddable")
                continue
            op = self.client.get_type("CampaignConversionGoalOperation")
            op.update.resource_name = g.resource_name
            op.update.biddable = True
            op.update_mask.CopyFrom(self.mask("biddable"))
            self.run_op(step, "Search campaign goal PHONE_CALL_LEAD biddable=true",
                        "CampaignConversionGoalService", "mutate_campaign_conversion_goals", [op])

        goal_rn = f"customers/{self.cid}/customConversionGoals/{CUSTOM_GOAL_ID}"
        goal = self.search(f"""
            SELECT custom_conversion_goal.conversion_actions FROM custom_conversion_goal
            WHERE custom_conversion_goal.id = {CUSTOM_GOAL_ID}""")
        if not goal:
            self.record(step, f"Custom goal {CUSTOM_GOAL_ID}", "FAILED", "not found")
            return
        actions = list(goal[0].custom_conversion_goal.conversion_actions)
        item = f"Custom goal {CUSTOM_GOAL_ID} += {call_action_rn.split('/')[-1]}"
        if call_action_rn in actions:
            self.record(step, item, "SKIPPED", "already included")
            return
        op = self.client.get_type("CustomConversionGoalOperation")
        op.update.resource_name = goal_rn
        op.update.conversion_actions.extend(actions + [call_action_rn])
        op.update_mask.CopyFrom(self.mask("conversion_actions"))
        self.run_op(step, item, "CustomConversionGoalService", "mutate_custom_conversion_goals", [op])

    # ---------- 7. PMax + budget ----------
    def pmax_and_budget(self) -> None:
        step = "7 PMax/Budget"
        rows = {
            r.campaign.id: r
            for r in self.search(f"""
                SELECT campaign.id, campaign.status, campaign.campaign_budget,
                       campaign_budget.amount_micros, campaign_budget.explicitly_shared,
                       campaign_budget.reference_count
                FROM campaign WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})""")
        }
        pmax = rows[PMAX_ID]
        if pmax.campaign.status.name == "PAUSED":
            self.record(step, f"PMax {PMAX_ID} paused", "SKIPPED", "already paused")
        else:
            op = self.client.get_type("CampaignOperation")
            op.update.resource_name = f"customers/{self.cid}/campaigns/{PMAX_ID}"
            op.update.status = self.enum("CampaignStatusEnum").PAUSED
            op.update_mask.CopyFrom(self.mask("status"))
            self.run_op(step, f"PMax {PMAX_ID} ENABLED -> PAUSED", "CampaignService", "mutate_campaigns", [op])

        s = rows[SEARCH_ID]
        target = micros_from_cad(SEARCH_BUDGET_CAD)
        item = f"Search budget {s.campaign.campaign_budget.split('/')[-1]}"
        if s.campaign_budget.explicitly_shared or s.campaign_budget.reference_count > 1:
            self.record(step, item, "FAILED", "budget is shared; refusing to change")
        elif s.campaign_budget.amount_micros == target:
            self.record(step, item + " CA$40/day", "SKIPPED", "already set")
        else:
            op = self.client.get_type("CampaignBudgetOperation")
            op.update.resource_name = s.campaign.campaign_budget
            op.update.amount_micros = target
            op.update_mask.CopyFrom(self.mask("amount_micros"))
            self.run_op(step, f"{item} CA${s.campaign_budget.amount_micros / 1e6:.2f} -> CA$40.00/day",
                        "CampaignBudgetService", "mutate_campaign_budgets", [op])

    # ---------- verification ----------
    def verify(self) -> None:
        print("\n================ VERIFICATION (read-only) ================")
        c = self.search(f"""
            SELECT campaign.id, campaign.name, campaign.status, campaign.bidding_strategy_type,
                   campaign.target_spend.cpc_bid_ceiling_micros,
                   campaign.network_settings.target_google_search,
                   campaign.network_settings.target_search_network,
                   campaign.network_settings.target_content_network, campaign_budget.amount_micros
            FROM campaign WHERE campaign.id IN ({SEARCH_ID}, {PMAX_ID})""")
        for r in c:
            k = r.campaign
            print(f"Campaign {k.id} {k.name}: status={k.status.name} bidding={k.bidding_strategy_type.name} "
                  f"ceiling=CA${k.target_spend.cpc_bid_ceiling_micros / 1e6:.2f} "
                  f"google={k.network_settings.target_google_search} partners={k.network_settings.target_search_network} "
                  f"display={k.network_settings.target_content_network} budget=CA${r.campaign_budget.amount_micros / 1e6:.2f}")
        langs = [r.campaign_criterion.language.language_constant for r in self.search(f"""
            SELECT campaign.id, campaign_criterion.language.language_constant FROM campaign_criterion
            WHERE campaign.id = {SEARCH_ID} AND campaign_criterion.type = 'LANGUAGE'""")]
        print("Languages:", langs)
        kw = {}
        for r in self.search(f"""
            SELECT ad_group.name, ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type,
                   ad_group_criterion.approval_status
            FROM ad_group_criterion WHERE campaign.id = {SEARCH_ID} AND ad_group.status = 'ENABLED'
              AND ad_group_criterion.type = 'KEYWORD' AND ad_group_criterion.negative = FALSE
              AND ad_group_criterion.status != 'REMOVED'"""):
            kw.setdefault(r.ad_group.name, []).append(
                (r.ad_group_criterion.keyword.text, r.ad_group_criterion.approval_status.name))
        for ag, items in kw.items():
            not_ok = [f"{t}={s}" for t, s in items if s not in ("APPROVED", "UNKNOWN", "UNSPECIFIED")]
            print(f"Keywords {ag}: {len(items)} total; non-approved: {not_ok or 'none'}")
        negs = [r.campaign_criterion.keyword.text for r in self.search(f"""
            SELECT campaign.id, campaign_criterion.keyword.text, campaign_criterion.keyword.match_type
            FROM campaign_criterion WHERE campaign.id = {SEARCH_ID} AND campaign_criterion.type = 'KEYWORD'
              AND campaign_criterion.negative = TRUE""")]
        print(f"Campaign negatives: {len(negs)}; missing from plan: "
              f"{[n for n in NEGATIVES if n not in [x.lower() for x in negs]] or 'none'}")
        for r in self.search(f"""
            SELECT ad_group.name, ad_group_ad.status, ad_group_ad.ad.id, ad_group_ad.ad.final_urls,
                   ad_group_ad.policy_summary.approval_status, ad_group_ad.policy_summary.review_status,
                   ad_group_ad.ad.responsive_search_ad.headlines, ad_group_ad.ad.responsive_search_ad.descriptions
            FROM ad_group_ad WHERE campaign.id = {SEARCH_ID} AND ad_group.status = 'ENABLED'
              AND ad_group_ad.status != 'REMOVED'"""):
            a = r.ad_group_ad
            hs = [h.text for h in a.ad.responsive_search_ad.headlines]
            ds = [d.text for d in a.ad.responsive_search_ad.descriptions]
            print(f"RSA {r.ad_group.name} {a.ad.id} {a.status.name} {a.policy_summary.approval_status.name}/"
                  f"{a.policy_summary.review_status.name} urls={list(a.ad.final_urls)} "
                  f"intro_h={INTRO_HEADLINE in hs} intro_d={any(INTRO_RE.search(d) for d in ds)} "
                  f"banned={[t for t in hs + ds if BANNED_RE.search(t)] or 'none'}")
        for r in self.search(f"""
            SELECT campaign.id, campaign_asset.field_type, campaign_asset.status,
                   asset.callout_asset.callout_text, asset.structured_snippet_asset.header,
                   asset.structured_snippet_asset.values, asset.call_asset.phone_number,
                   asset.call_asset.call_conversion_reporting_state, asset.call_asset.call_conversion_action,
                   asset.call_asset.ad_schedule_targets
            FROM campaign_asset WHERE campaign.id = {SEARCH_ID} AND campaign_asset.status != 'REMOVED'
              AND campaign_asset.field_type IN ('CALLOUT', 'STRUCTURED_SNIPPET', 'CALL')"""):
            ft = r.campaign_asset.field_type.name
            a = r.asset
            if ft == "CALLOUT":
                print(f"Callout: {a.callout_asset.callout_text} ({r.campaign_asset.status.name})")
            elif ft == "STRUCTURED_SNIPPET":
                print(f"Snippet {a.structured_snippet_asset.header}: {list(a.structured_snippet_asset.values)}")
            else:
                print(f"Call {a.call_asset.phone_number}: {a.call_asset.call_conversion_reporting_state.name} "
                      f"action={a.call_asset.call_conversion_action} schedule={len(a.call_asset.ad_schedule_targets)}")
        for r in self.search("""
            SELECT conversion_action.id, conversion_action.name, conversion_action.type,
                   conversion_action.phone_call_duration_seconds, conversion_action.primary_for_goal,
                   conversion_action.counting_type, conversion_action.value_settings.default_value,
                   conversion_action.value_settings.default_currency_code
            FROM conversion_action WHERE conversion_action.category = 'PHONE_CALL_LEAD'
              AND conversion_action.status != 'REMOVED'"""):
            k = r.conversion_action
            print(f"Call action {k.id} {k.name} {k.type_.name} dur={k.phone_call_duration_seconds}s "
                  f"primary={k.primary_for_goal} {k.counting_type.name} "
                  f"value={k.value_settings.default_value} {k.value_settings.default_currency_code}")
        for r in self.search("""
            SELECT customer_conversion_goal.category, customer_conversion_goal.origin, customer_conversion_goal.biddable
            FROM customer_conversion_goal WHERE customer_conversion_goal.category = 'PHONE_CALL_LEAD'"""):
            g = r.customer_conversion_goal
            print(f"Customer goal {g.category.name}/{g.origin.name} biddable={g.biddable}")
        for r in self.search(f"""
            SELECT campaign.id, campaign_conversion_goal.category, campaign_conversion_goal.origin,
                   campaign_conversion_goal.biddable
            FROM campaign_conversion_goal WHERE campaign.id = {SEARCH_ID}
              AND campaign_conversion_goal.category = 'PHONE_CALL_LEAD'"""):
            g = r.campaign_conversion_goal
            print(f"Search campaign goal {g.category.name}/{g.origin.name} biddable={g.biddable}")
        for r in self.search(f"""
            SELECT custom_conversion_goal.name, custom_conversion_goal.conversion_actions
            FROM custom_conversion_goal WHERE custom_conversion_goal.id = {CUSTOM_GOAL_ID}"""):
            print(f"Custom goal {r.custom_conversion_goal.name}: "
                  f"{[a.split('/')[-1] for a in r.custom_conversion_goal.conversion_actions]}")

    def summary(self) -> None:
        print("\n================ SUMMARY ================")
        print(f"{'Step':<14} {'Status':<10} Item / detail")
        for step, item, status, detail in self.results:
            print(f"{step:<14} {status:<10} {item}{(' — ' + detail) if detail else ''}")
        counts: dict[str, int] = {}
        for _, _, s, _ in self.results:
            counts[s] = counts.get(s, 0) + 1
        print("Totals:", counts)


def _error_code_items(error_code):
    for field in error_code._pb.DESCRIPTOR.fields:
        if error_code._pb.HasField(field.name):
            value = getattr(error_code, field.name)
            yield field.name, getattr(value, "name", value)


def _phrase_blocks(negative: str, keyword: str) -> bool:
    neg = negative.lower().split()
    kw = keyword.lower().split()
    return any(kw[i:i + len(neg)] == neg for i in range(len(kw) - len(neg) + 1))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="mutate (default validate-only dry run)")
    args = parser.parse_args()

    r = Runner(apply=args.apply)
    print(f"Mode: {'APPLY' if args.apply else 'DRY RUN (validate_only)'} — customer {r.cid}\n")
    r.bidding()
    r.keywords()
    r.negatives()
    r.rsas()
    r.assets()
    call_rn = f"customers/{r.cid}/conversionActions/{CALL_ACTION_ID}"
    editable = r.call_conversion()
    r.call_asset(call_rn, resource_level=editable)
    r.call_goals(call_rn)
    r.pmax_and_budget()
    r.summary()
    r.verify()


if __name__ == "__main__":
    try:
        main()
    except GoogleAdsException as exc:
        print("Fatal:", Runner.err(exc), file=sys.stderr)
        sys.exit(1)
