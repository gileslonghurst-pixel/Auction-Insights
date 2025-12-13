"""Google Ads Auction Insights agent.

This package provides a thin wrapper around the official Google Ads API client
and exposes convenience methods for Auction Insights reports via GAQL.
"""

from .agent import GoogleAdsAuctionInsightsAgent

__all__ = ["GoogleAdsAuctionInsightsAgent"]
