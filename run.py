"""CLI entry point.

Examples:
    python run.py init                 # create the DB schema
    python run.py scan                 # Level 1: scrape + score (daily)
    python run.py scan --no-reviews    # Level 1 without pulling reviews (fast)
    python run.py deep-dive            # Level 2: LLM insights for top-K niches
    python run.py deep-dive --genre 6013
    python run.py all                  # scan + deep-dive (full daily job)
    python run.py wtp                  # who already pays and is unhappy (report)
    python run.py term-trends          # Apple search popularity history (backfill)
    python run.py shortlist            # weekly niche shortlist (Apple + finder + Play)
    python run.py country-gaps         # popular terms abroad, weak / untranslated apps
"""
from __future__ import annotations

import argparse
import os
import sys

from src.db.session import init_db
from src.logging_config import get_logger

logger = get_logger("cli")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Market Research Intelligence Platform")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Create database schema")

    p_scan = sub.add_parser("scan", help="Level 1: scrape + Opportunity Score")
    p_scan.add_argument("--no-reviews", action="store_true", help="Skip review fetch")
    p_scan.add_argument(
        "--country",
        type=str,
        default=None,
        help="Storefront code (e.g. us, pl). Defaults to STORE_COUNTRY.",
    )

    p_deep = sub.add_parser("deep-dive", help="Level 2: LLM synthesis")
    p_deep.add_argument("--top-k", type=int, default=None)
    p_deep.add_argument("--genre", type=int, action="append", help="Specific genre id(s)")

    p_all = sub.add_parser("all", help="Full daily job: scan + deep-dive + discover")
    p_all.add_argument("--no-reviews", action="store_true")

    p_disc = sub.add_parser("discover", help="Auto-drill top categories into micro-niches (LLM)")
    p_disc.add_argument("--top-k", type=int, default=None)
    p_disc.add_argument("--per-category", type=int, default=None)

    p_ret = sub.add_parser("retention", help="Downsample old snapshots (DISABLED by default)")
    p_ret.add_argument("--daily-days", type=int, default=None)
    p_ret.add_argument("--force", action="store_true",
                       help="Run even if RETENTION_ENABLED is false")

    sub.add_parser("webhook-server", help="Lemon Squeezy billing webhook (FastAPI)")

    p_bill = sub.add_parser("billing-check", help="Validate monetization config")
    p_bill.add_argument(
        "--strict",
        action="store_true",
        help="Fail on missing vars even if MONETIZATION_ENABLED=false",
    )
    p_bill.add_argument(
        "--simulate-webhook",
        action="store_true",
        help="Grant test credits via a fake order_created webhook payload",
    )
    p_bill.add_argument(
        "--user-id",
        type=str,
        default="test-billing-user",
        help="Supabase user UUID for --simulate-webhook",
    )
    p_bill.add_argument(
        "--variant",
        choices=["1", "5", "pro"],
        default="1",
        help="Which product variant to simulate (payment events)",
    )
    p_bill.add_argument(
        "--event",
        choices=[
            "order_created",
            "subscription_payment_success",
            "subscription_created",
            "subscription_cancelled",
            "subscription_expired",
        ],
        default="order_created",
        help="Webhook event to simulate",
    )

    p_funnel = sub.add_parser("funnel", help="Signup → paywall → purchase conversion")
    p_funnel.add_argument("--days", type=int, default=30)

    p_grant = sub.add_parser("grant-credits", help="Admin: grant credits by user email")
    p_grant.add_argument("--email", type=str, required=True)
    p_grant.add_argument("--amount", type=int, required=True)
    p_grant.add_argument("--reason", type=str, default="admin_grant")
    p_grant.add_argument(
        "--secret",
        type=str,
        default=None,
        help="BILLING_ADMIN_SECRET (or set env BILLING_ADMIN_SECRET)",
    )

    p_dig = sub.add_parser("digest", help="Build the weekly 'what changed' brief")
    p_dig.add_argument("--weeks", type=int, default=4)
    p_dig.add_argument("--send", action="store_true",
                       help="Deliver to Slack/e-mail (whatever is configured)")

    p_kw = sub.add_parser("keywords", help="Micro-niche discovery below the top charts")
    p_kw.add_argument("--terms", type=str, default=None,
                      help="Comma-separated search terms to validate")
    p_kw.add_argument("--generate", action="store_true",
                      help="Let the LLM propose candidate niche keywords")
    p_kw.add_argument("--theme", type=str, default=None,
                      help="Theme/context for --generate (e.g. 'habit tracking')")
    p_kw.add_argument("--genre", type=int, default=None, help="Category genre id")
    p_kw.add_argument("--n", type=int, default=15, help="How many keywords to generate")

    p_price = sub.add_parser("pricing", help="Competitor price lists from App Store pages")
    p_price.add_argument("--country", type=str, default="us")
    p_price.add_argument("--max-age-days", type=int, default=7,
                         help="Refresh apps whose pricing is older than this (0 = all)")
    p_price.add_argument("--limit", type=int, default=None, help="Max pages to fetch")

    p_wtp = sub.add_parser("wtp", help="Willingness-to-pay report (who pays and is unhappy)")
    p_wtp.add_argument("--genre", type=int, default=None, help="Category genre id")
    p_wtp.add_argument("--top", type=int, default=20, help="How many target apps to list")
    p_wtp.add_argument("--out", type=str, default=None, help="Output .md path")
    p_wtp.add_argument("--country", type=str, default="us")

    p_tt = sub.add_parser("term-trends", help="Store Apple's weekly search popularity")
    p_tt.add_argument("--countries", type=str, default=None,
                      help='"cc:weeks,..." (default TREND_COUNTRIES, e.g. us:53,gb:13)')
    p_tt.add_argument("--budget-min", type=float, default=20)

    p_sl = sub.add_parser("shortlist", help="Weekly niche shortlist from Apple's top terms")
    p_sl.add_argument("--country", type=str, default="us")
    p_sl.add_argument("--heads", type=int, default=None, help="Head terms per run")
    p_sl.add_argument("--budget-min", type=float, default=25)
    p_sl.add_argument("--force", action="store_true", help="Rebuild this week's list")
    p_sl.add_argument("--no-play", action="store_true", help="Skip Google Play")

    p_cg = sub.add_parser("country-gaps", help="Popular terms abroad with weak competition")
    p_cg.add_argument("--countries", type=str, default=None, help="Default GAP_COUNTRIES")
    p_cg.add_argument("--per-country", type=int, default=15)
    p_cg.add_argument("--budget-min", type=float, default=15)

    args = parser.parse_args(argv)

    if args.command == "term-trends":
        from src.pipeline.term_trends import collect

        from src.pipeline.term_trends import check_rising_brands

        print(collect(args.countries, budget_s=args.budget_min * 60))
        print("brand-checked rising terms:", check_rising_brands("us"))
        return 0

    if args.command == "shortlist":
        from src.pipeline.niche_shortlist import build_shortlist

        n = build_shortlist(args.country, max_heads=args.heads, budget_s=args.budget_min * 60,
                            force=args.force, use_play=not args.no_play)
        print(f"{n} new candidates")
        return 0

    if args.command == "country-gaps":
        from src.pipeline.country_gaps import build_country_gaps

        print(build_country_gaps(args.countries, per_country=args.per_country,
                                 budget_s=args.budget_min * 60))
        return 0

    if args.command == "init":
        init_db()
        return 0

    if args.command == "scan":
        from src.pipeline.daily_scan import run_daily_scan

        run_daily_scan(fetch_reviews=not args.no_reviews, country=args.country)
        return 0

    if args.command == "deep-dive":
        from src.pipeline.deep_dive import run_deep_dive

        run_deep_dive(top_k=args.top_k, genre_ids=args.genre)
        return 0

    if args.command == "all":
        from src.pipeline.daily_scan import run_daily_scan
        from src.pipeline.deep_dive import run_deep_dive
        from src.pipeline.discover import run_discovery
        from src.pipeline.retention import run_retention

        run_daily_scan(fetch_reviews=not args.no_reviews)
        run_deep_dive()
        run_discovery()
        run_retention()
        return 0

    if args.command == "discover":
        from src.pipeline.discover import run_discovery

        run_discovery(top_k=args.top_k, per_category=args.per_category)
        return 0

    if args.command == "retention":
        from src.pipeline.retention import run_retention

        run_retention(daily_days=args.daily_days, force=args.force)
        return 0

    if args.command == "webhook-server":
        import uvicorn

        uvicorn.run(
            "billing.webhook_server:app",
            host="0.0.0.0",
            port=int(os.environ.get("PORT", "8080")),
            reload=False,
        )
        return 0

    if args.command == "billing-check":
        from src.billing.check_config import format_check_report, run_billing_check

        if args.simulate_webhook:
            import time

            from src.billing.lemon_squeezy import handle_webhook
            from src.config import settings

            credits_map = {"1": 1, "5": 5, "pro": settings.pro_monthly_credits}
            variant_map = {
                "1": settings.lemonsqueezy_variant_1_credit or "999001",
                "5": settings.lemonsqueezy_variant_5_credits or "999005",
                "pro": settings.lemonsqueezy_variant_pro or "999039",
            }
            custom: dict = {"user_id": args.user_id}
            if args.variant == "pro":
                custom["plan"] = "pro"
            if args.event in ("order_created", "subscription_payment_success"):
                custom["credits"] = credits_map[args.variant]
            sim_id = f"sim-{int(time.time())}"
            payload = {
                "meta": {
                    "event_name": args.event,
                    "custom_data": custom,
                },
                "data": {
                    "id": sim_id,
                    "attributes": {
                        "user_email": f"{args.user_id}@test.local",
                        "variant_id": int(variant_map[args.variant]),
                    },
                },
            }
            result = handle_webhook(payload)
            print("Simulated webhook:", result)
            return 0 if result.get("ok") else 1

        res = run_billing_check(strict=args.strict)
        print(format_check_report(res))
        return 0 if res.ok else 1

    if args.command == "funnel":
        from src.billing.analytics import format_funnel_report, paying_users

        init_db()
        print(format_funnel_report(days=args.days))
        print(f"\nUżytkownicy z dodatnim saldem kredytów: {paying_users()}")
        return 0

    if args.command == "grant-credits":
        from src.billing.admin import grant_credits_admin

        secret = args.secret or os.environ.get("BILLING_ADMIN_SECRET", "")
        try:
            balance = grant_credits_admin(
                email=args.email,
                amount=args.amount,
                reason=args.reason,
                admin_secret=secret,
            )
        except ValueError as exc:
            print(f"Error: {exc}")
            return 1
        print(f"Granted {args.amount} credits to {args.email}. New balance: {balance}")
        return 0

    if args.command == "digest":
        from src.pipeline.digest import run_digest

        run_digest(weeks=args.weeks, send=args.send)
        return 0

    if args.command == "keywords":
        from src.pipeline.keyword_scan import run_keyword_scan

        terms = [t for t in (args.terms.split(",") if args.terms else []) if t.strip()]
        results = run_keyword_scan(
            terms=terms,
            theme=args.theme,
            genre_id=args.genre,
            generate=args.generate,
            n=args.n,
        )
        for r in results:
            logger.info(
                "%-32s opp=%5.1f contest=%.2f giants=%d fortresses=%d gap=%.2f",
                r.term, r.opportunity_score, r.contestability,
                r.num_mega_incumbents, r.num_strong_incumbents, r.quality_gap_score,
            )
        return 0

    if args.command == "pricing":
        from src.pipeline.pricing_scan import run_pricing_scan

        print(run_pricing_scan(country=args.country, max_age_days=args.max_age_days,
                               limit=args.limit))
        return 0

    if args.command == "wtp":
        from src.pipeline.wtp_report import run_wtp_report

        path = run_wtp_report(genre_id=args.genre, top=args.top, out=args.out,
                              country=args.country)
        print(path.read_text(encoding="utf-8"))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
