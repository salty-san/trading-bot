#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet (USDT-M)

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --qty 0.01
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --qty 0.01 --price 80000
  python cli.py --symbol ETHUSDT --side SELL --type STOP_MARKET --qty 0.1 --price 2000
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError, validate_all

load_dotenv()
logger = setup_logger("trading_bot.cli")

# ── ANSI colour helpers (degrade gracefully on Windows) ────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def _c(text: str, colour: str) -> str:
    return f"{colour}{text}{RESET}" if sys.stdout.isatty() else text


# ── Argument parser ─────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--symbol", required=True,
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type: MARKET, LIMIT, or STOP_MARKET",
    )
    parser.add_argument(
        "--qty", required=True,
        help="Order quantity (e.g. 0.01)",
    )
    parser.add_argument(
        "--price", default=None,
        help="Price — required for LIMIT; used as stopPrice for STOP_MARKET",
    )
    return parser


# ── Pretty printers ──────────────────────────────────────────────────────────

def print_summary(params: dict) -> None:
    print()
    print(_c("─── Order Request Summary ───────────────────────", CYAN))
    print(f"  Symbol    : {_c(params['symbol'],     BOLD)}")
    print(f"  Side      : {_c(params['side'],       BOLD)}")
    print(f"  Type      : {_c(params['order_type'], BOLD)}")
    print(f"  Quantity  : {_c(str(params['quantity']), BOLD)}")
    if params["price"]:
        print(f"  Price     : {_c(str(params['price']), BOLD)}")
    print(_c("─────────────────────────────────────────────────", CYAN))
    print()


def print_response(resp: dict) -> None:
    print(_c("─── Order Response ───────────────────────────────", CYAN))
    print(f"  Order ID     : {resp.get('orderId',      'N/A')}")
    print(f"  Status       : {_c(resp.get('status', 'N/A'), GREEN)}")
    print(f"  Executed Qty : {resp.get('executedQty',  'N/A')}")
    avg = resp.get("avgPrice") or resp.get("price", "N/A")
    print(f"  Avg Price    : {avg}")
    print(f"  Client Order : {resp.get('clientOrderId', 'N/A')}")
    print(_c("─────────────────────────────────────────────────", CYAN))
    print()


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # 1. Load API credentials from environment
    api_key    = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(_c(
            "\n[ERROR] BINANCE_API_KEY and BINANCE_API_SECRET must be set in your .env file.\n"
            "        Copy .env.example to .env and fill in your testnet credentials.\n",
            RED
        ))
        logger.error("Missing API credentials — set BINANCE_API_KEY and BINANCE_API_SECRET in .env")
        sys.exit(1)

    # 2. Validate inputs
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.qty,
            price=args.price,
        )
    except ValidationError as exc:
        print(_c(f"\n[INVALID INPUT] {exc}\n", RED))
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    # 3. Print what we're about to do
    print_summary(params)

    # 4. Build client and place order
    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    try:
        resp = place_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
        )
    except BinanceClientError as exc:
        print(_c(f"\n[FAILED] {exc}\n", RED))
        logger.error("Order placement failed: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print(_c(f"\n[UNEXPECTED ERROR] {exc}\n", RED))
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    # 5. Print response
    print_response(resp)
    print(_c("✓ Order placed successfully!", GREEN))
    print()


if __name__ == "__main__":
    main()
