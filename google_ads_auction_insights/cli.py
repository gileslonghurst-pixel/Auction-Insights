from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import Any, Dict, Iterable, List, Optional

from .agent import GoogleAdsAuctionInsightsAgent
from .config import GoogleAdsEnvConfig


def _write_jsonl(rows: Iterable[Dict[str, Any]], out_path: Optional[str]) -> None:
    fh = open(out_path, "w", encoding="utf-8") if out_path else sys.stdout
    try:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    finally:
        if out_path:
            fh.close()


def _write_csv(rows: List[Dict[str, Any]], out_path: Optional[str]) -> None:
    if not rows:
        # still create a file if requested
        if out_path:
            open(out_path, "w", encoding="utf-8").close()
        return

    # stable header: union of keys in insertion order
    fieldnames: List[str] = []
    seen = set()
    for r in rows:
        for k in r.keys():
            if k not in seen:
                seen.add(k)
                fieldnames.append(k)

    fh = open(out_path, "w", newline="", encoding="utf-8") if out_path else sys.stdout
    try:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    finally:
        if out_path:
            fh.close()


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description=(
            "Fetch Google Ads Auction Insights (campaign/ad group/keyword) via GAQL.\n\n"
            "Auth environment variables:\n"
            "  GOOGLE_ADS_DEVELOPER_TOKEN\n"
            "  GOOGLE_ADS_CLIENT_ID\n"
            "  GOOGLE_ADS_CLIENT_SECRET\n"
            "  GOOGLE_ADS_REFRESH_TOKEN\n"
            "Optional:\n"
            "  GOOGLE_ADS_LOGIN_CUSTOMER_ID (manager account ID)\n"
            "  GOOGLE_ADS_LINKED_CUSTOMER_ID (default customer ID, if you don't pass --customer-id)\n"
            "  GOOGLE_ADS_API_VERSION (e.g. v19)\n"
        )
    )
    p.add_argument(
        "--customer-id",
        required=False,
        default=None,
        help="Customer ID (with or without hyphens). If omitted, uses GOOGLE_ADS_LINKED_CUSTOMER_ID.",
    )
    p.add_argument(
        "--level",
        choices=["campaign", "ad_group", "keyword"],
        default="campaign",
        help="Auction insights level to query",
    )
    p.add_argument(
        "--date-range",
        default="LAST_30_DAYS",
        help=(
            "Date range: a GAQL DURING literal (e.g. LAST_30_DAYS, THIS_MONTH) "
            "or an explicit 'YYYY-MM-DD,YYYY-MM-DD' range"
        ),
    )
    p.add_argument("--campaign-id", type=int, default=None, help="Filter by campaign.id (campaign level)")
    p.add_argument("--ad-group-id", type=int, default=None, help="Filter by ad_group.id (ad group level)")
    p.add_argument(
        "--criterion-id",
        type=int,
        default=None,
        help="Filter by ad_group_criterion.criterion_id (keyword level)",
    )
    p.add_argument("--limit", type=int, default=None, help="Stop after N rows")
    p.add_argument("--format", choices=["jsonl", "csv"], default="jsonl")
    p.add_argument("--out", default=None, help="Output path. If omitted, writes to stdout")

    args = p.parse_args(argv)

    env_cfg = GoogleAdsEnvConfig.from_env()
    agent = GoogleAdsAuctionInsightsAgent(config=env_cfg)

    customer_id = args.customer_id or env_cfg.linked_customer_id
    if not customer_id:
        raise SystemExit(
            "Missing customer id. Pass --customer-id or set GOOGLE_ADS_LINKED_CUSTOMER_ID in your environment."
        )

    if args.level == "campaign":
        rows = agent.fetch_campaign_auction_insights(
            customer_id, date_range=args.date_range, campaign_id=args.campaign_id, limit=args.limit
        )
    elif args.level == "ad_group":
        rows = agent.fetch_ad_group_auction_insights(
            customer_id, date_range=args.date_range, ad_group_id=args.ad_group_id, limit=args.limit
        )
    else:
        rows = agent.fetch_keyword_auction_insights(
            customer_id, date_range=args.date_range, criterion_id=args.criterion_id, limit=args.limit
        )

    payload = [r.data for r in rows]

    if args.format == "jsonl":
        _write_jsonl(payload, args.out)
    else:
        _write_csv(payload, args.out)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
