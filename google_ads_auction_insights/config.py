from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Optional


def _strip_id(value: str) -> str:
    """Remove hyphens/spaces from customer IDs."""
    return "".join(ch for ch in value if ch.isdigit())


@dataclass(frozen=True)
class GoogleAdsEnvConfig:
    """Configuration loaded from environment variables.

    Required:
      - GOOGLE_ADS_DEVELOPER_TOKEN
      - GOOGLE_ADS_CLIENT_ID
      - GOOGLE_ADS_CLIENT_SECRET
      - GOOGLE_ADS_REFRESH_TOKEN

    Optional:
      - GOOGLE_ADS_LOGIN_CUSTOMER_ID (manager account ID)
      - GOOGLE_ADS_LINKED_CUSTOMER_ID (if you prefer a default customer id)
      - GOOGLE_ADS_API_VERSION (defaults to the library default)
    """

    developer_token: str
    client_id: str
    client_secret: str
    refresh_token: str
    login_customer_id: Optional[str] = None
    linked_customer_id: Optional[str] = None
    api_version: Optional[str] = None

    @staticmethod
    def from_env(environ: Optional[dict[str, str]] = None) -> "GoogleAdsEnvConfig":
        env = os.environ if environ is None else environ

        def req(name: str) -> str:
            value = (env.get(name) or "").strip()
            if not value:
                raise RuntimeError(
                    f"Missing required environment variable: {name}. "
                    "See google_ads_auction_insights/cli.py for expected variables."
                )
            return value

        login_customer_id = (env.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID") or "").strip() or None
        if login_customer_id:
            login_customer_id = _strip_id(login_customer_id)

        linked_customer_id = (env.get("GOOGLE_ADS_LINKED_CUSTOMER_ID") or "").strip() or None
        if linked_customer_id:
            linked_customer_id = _strip_id(linked_customer_id)

        api_version = (env.get("GOOGLE_ADS_API_VERSION") or "").strip() or None

        return GoogleAdsEnvConfig(
            developer_token=req("GOOGLE_ADS_DEVELOPER_TOKEN"),
            client_id=req("GOOGLE_ADS_CLIENT_ID"),
            client_secret=req("GOOGLE_ADS_CLIENT_SECRET"),
            refresh_token=req("GOOGLE_ADS_REFRESH_TOKEN"),
            login_customer_id=login_customer_id,
            linked_customer_id=linked_customer_id,
            api_version=api_version,
        )

    def to_google_ads_client_dict(self) -> Dict[str, Any]:
        cfg: Dict[str, Any] = {
            "developer_token": self.developer_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": self.refresh_token,
            "use_proto_plus": True,
        }
        if self.login_customer_id:
            cfg["login_customer_id"] = self.login_customer_id
        # api_version is handled when constructing services; keep it available in agent.
        return cfg


def normalize_customer_id(customer_id: str) -> str:
    customer_id = (customer_id or "").strip()
    if not customer_id:
        raise ValueError("customer_id is required")
    return _strip_id(customer_id)
