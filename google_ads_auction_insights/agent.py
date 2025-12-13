from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

from google.ads.googleads.client import GoogleAdsClient

from .config import GoogleAdsEnvConfig, normalize_customer_id


@dataclass(frozen=True)
class AuctionInsightsRow:
    data: Dict[str, Any]


class GoogleAdsAuctionInsightsAgent:
    """Agent for fetching Auction Insights via the Google Ads API.

    This agent uses GAQL to query one of:
      - campaign_auction_insight
      - ad_group_auction_insight
      - keyword_auction_insight

    Auth is provided via environment variables (see GoogleAdsEnvConfig).
    """

    def __init__(self, config: Optional[GoogleAdsEnvConfig] = None):
        self._env_cfg = config or GoogleAdsEnvConfig.from_env()
        self._client = GoogleAdsClient.load_from_dict(self._env_cfg.to_google_ads_client_dict())

    @property
    def api_version(self) -> Optional[str]:
        return self._env_cfg.api_version

    def _google_ads_service(self):
        if self._env_cfg.api_version:
            return self._client.get_service("GoogleAdsService", version=self._env_cfg.api_version)
        return self._client.get_service("GoogleAdsService")

    def search_stream(self, customer_id: str, query: str) -> Iterable[Any]:
        cid = normalize_customer_id(customer_id)
        svc = self._google_ads_service()
        stream = svc.search_stream(customer_id=cid, query=query)
        for batch in stream:
            for row in batch.results:
                yield row

    @staticmethod
    def _build_where(date_range: Optional[str], extra_filters: Sequence[str]) -> str:
        filters: List[str] = []
        if date_range:
            # Examples: "LAST_30_DAYS", "THIS_MONTH", "2025-01-01,2025-01-31"
            if "," in date_range:
                start, end = [p.strip() for p in date_range.split(",", 1)]
                filters.append(f"segments.date BETWEEN '{start}' AND '{end}'")
            else:
                filters.append(f"segments.date DURING {date_range}")
        filters.extend([f for f in extra_filters if f])
        return (" WHERE " + " AND ".join(filters)) if filters else ""

    @staticmethod
    def _campaign_query(date_range: Optional[str], campaign_id: Optional[int] = None) -> str:
        filters: List[str] = []
        if campaign_id is not None:
            filters.append(f"campaign.id = {int(campaign_id)}")

        where = GoogleAdsAuctionInsightsAgent._build_where(date_range, filters)
        return (
            "SELECT "
            "segments.date, "
            "campaign.id, "
            "campaign.name, "
            "campaign_auction_insight.domain, "
            "campaign_auction_insight.impression_share, "
            "campaign_auction_insight.overlap_rate, "
            "campaign_auction_insight.position_above_rate, "
            "campaign_auction_insight.top_of_page_rate, "
            "campaign_auction_insight.absolute_top_of_page_rate, "
            "campaign_auction_insight.outranking_share "
            "FROM campaign_auction_insight"
            + where
            + " ORDER BY segments.date DESC"
        )

    @staticmethod
    def _ad_group_query(date_range: Optional[str], ad_group_id: Optional[int] = None) -> str:
        filters: List[str] = []
        if ad_group_id is not None:
            filters.append(f"ad_group.id = {int(ad_group_id)}")

        where = GoogleAdsAuctionInsightsAgent._build_where(date_range, filters)
        return (
            "SELECT "
            "segments.date, "
            "campaign.id, "
            "campaign.name, "
            "ad_group.id, "
            "ad_group.name, "
            "ad_group_auction_insight.domain, "
            "ad_group_auction_insight.impression_share, "
            "ad_group_auction_insight.overlap_rate, "
            "ad_group_auction_insight.position_above_rate, "
            "ad_group_auction_insight.top_of_page_rate, "
            "ad_group_auction_insight.absolute_top_of_page_rate, "
            "ad_group_auction_insight.outranking_share "
            "FROM ad_group_auction_insight"
            + where
            + " ORDER BY segments.date DESC"
        )

    @staticmethod
    def _keyword_query(date_range: Optional[str], criterion_id: Optional[int] = None) -> str:
        filters: List[str] = []
        if criterion_id is not None:
            filters.append(f"ad_group_criterion.criterion_id = {int(criterion_id)}")

        where = GoogleAdsAuctionInsightsAgent._build_where(date_range, filters)
        return (
            "SELECT "
            "segments.date, "
            "campaign.id, "
            "campaign.name, "
            "ad_group.id, "
            "ad_group.name, "
            "ad_group_criterion.criterion_id, "
            "ad_group_criterion.keyword.text, "
            "keyword_auction_insight.domain, "
            "keyword_auction_insight.impression_share, "
            "keyword_auction_insight.overlap_rate, "
            "keyword_auction_insight.position_above_rate, "
            "keyword_auction_insight.top_of_page_rate, "
            "keyword_auction_insight.absolute_top_of_page_rate, "
            "keyword_auction_insight.outranking_share "
            "FROM keyword_auction_insight"
            + where
            + " ORDER BY segments.date DESC"
        )

    @staticmethod
    def _row_to_dict(row: Any) -> Dict[str, Any]:
        # Convert the proto-plus row into a plain dict with stable keys.
        # We avoid depending on internal proto structure by reading fields directly.
        out: Dict[str, Any] = {}

        # segments
        if hasattr(row, "segments") and hasattr(row.segments, "date"):
            out["date"] = str(row.segments.date)

        # campaign / ad_group / criterion
        if hasattr(row, "campaign"):
            if hasattr(row.campaign, "id"):
                out["campaign_id"] = int(row.campaign.id)
            if hasattr(row.campaign, "name"):
                out["campaign_name"] = str(row.campaign.name)

        if hasattr(row, "ad_group"):
            if hasattr(row.ad_group, "id"):
                out["ad_group_id"] = int(row.ad_group.id)
            if hasattr(row.ad_group, "name"):
                out["ad_group_name"] = str(row.ad_group.name)

        if hasattr(row, "ad_group_criterion"):
            if hasattr(row.ad_group_criterion, "criterion_id"):
                out["criterion_id"] = int(row.ad_group_criterion.criterion_id)
            if hasattr(row.ad_group_criterion, "keyword") and hasattr(row.ad_group_criterion.keyword, "text"):
                out["keyword_text"] = str(row.ad_group_criterion.keyword.text)

        # auction insight view fields (one of these will exist)
        for view_name in (
            "campaign_auction_insight",
            "ad_group_auction_insight",
            "keyword_auction_insight",
        ):
            if hasattr(row, view_name):
                view = getattr(row, view_name)
                if hasattr(view, "domain"):
                    out["domain"] = str(view.domain)
                for f in (
                    "impression_share",
                    "overlap_rate",
                    "position_above_rate",
                    "top_of_page_rate",
                    "absolute_top_of_page_rate",
                    "outranking_share",
                ):
                    if hasattr(view, f):
                        val = getattr(view, f)
                        # proto-plus numeric values come through as Python primitives
                        out[f] = float(val) if val is not None else None
                break

        return out

    def fetch_campaign_auction_insights(
        self,
        customer_id: str,
        *,
        date_range: Optional[str] = "LAST_30_DAYS",
        campaign_id: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[AuctionInsightsRow]:
        query = self._campaign_query(date_range, campaign_id=campaign_id)
        rows: List[AuctionInsightsRow] = []
        for r in self.search_stream(customer_id, query):
            rows.append(AuctionInsightsRow(self._row_to_dict(r)))
            if limit is not None and len(rows) >= limit:
                break
        return rows

    def fetch_ad_group_auction_insights(
        self,
        customer_id: str,
        *,
        date_range: Optional[str] = "LAST_30_DAYS",
        ad_group_id: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[AuctionInsightsRow]:
        query = self._ad_group_query(date_range, ad_group_id=ad_group_id)
        rows: List[AuctionInsightsRow] = []
        for r in self.search_stream(customer_id, query):
            rows.append(AuctionInsightsRow(self._row_to_dict(r)))
            if limit is not None and len(rows) >= limit:
                break
        return rows

    def fetch_keyword_auction_insights(
        self,
        customer_id: str,
        *,
        date_range: Optional[str] = "LAST_30_DAYS",
        criterion_id: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[AuctionInsightsRow]:
        query = self._keyword_query(date_range, criterion_id=criterion_id)
        rows: List[AuctionInsightsRow] = []
        for r in self.search_stream(customer_id, query):
            rows.append(AuctionInsightsRow(self._row_to_dict(r)))
            if limit is not None and len(rows) >= limit:
                break
        return rows
