import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

logger = setup_logger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised on Binance API errors or network failures."""
    pass


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })

    # ------------------------------------------------------------------
    # Signing helper
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add timestamp + HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ------------------------------------------------------------------
    # Core request method
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug("REQUEST  %s %s | params: %s", method.upper(), url, params)

        try:
            resp = self.session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=10,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise BinanceClientError(f"Network error — could not reach {url}. Check your internet connection.") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise BinanceClientError("Request timed out. Binance testnet may be slow — try again.") from None

        logger.debug("RESPONSE %s | body: %s", resp.status_code, resp.text[:500])

        data = {}
        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text[:200])
            raise BinanceClientError(f"Unexpected non-JSON response from Binance (HTTP {resp.status_code}).") from None

        if not resp.ok:
            code = data.get("code", resp.status_code)
            msg = data.get("msg", resp.text)
            logger.error("Binance API error %s: %s", code, msg)
            raise BinanceClientError(f"Binance API error {code}: {msg}")

        return data

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def place_order(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """POST /fapi/v1/order"""
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_account(self) -> Dict[str, Any]:
        """GET /fapi/v2/account — useful for quick connectivity check."""
        return self._request("GET", "/fapi/v2/account", signed=True)
