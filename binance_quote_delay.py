#!/usr/bin/env python3
"""Fetch Binance quote and compute local time minus Binance quote timestamp."""

import argparse
import json
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request

QUOTE_URL = "https://api.binance.com/api/v3/ticker/24hr"
TIME_URL = "https://api.binance.com/api/v3/time"


def fetch_quote(symbol: str, timeout: float) -> dict:
    params = urllib.parse.urlencode({"symbol": symbol.upper()})
    url = f"{QUOTE_URL}?{params}"

    with urllib.request.urlopen(url, timeout=timeout) as response:
        body = response.read().decode("utf-8")
        payload = json.loads(body)

    if "closeTime" not in payload:
        raise ValueError(f"Response missing closeTime: {payload}")

    return payload


def fetch_server_time(timeout: float) -> int:
    with urllib.request.urlopen(TIME_URL, timeout=timeout) as response:
        body = response.read().decode("utf-8")
        payload = json.loads(body)

    if "serverTime" not in payload:
        raise ValueError(f"Response missing serverTime: {payload}")

    return int(payload["serverTime"])


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Get Binance quote and show local time minus Binance closeTime/serverTime "
            "for one or multiple iterations"
        )
    )
    parser.add_argument("-s", "--symbol", default="BTCUSDT", help="Trading pair, e.g. BTCUSDT")
    parser.add_argument(
        "-t", "--timeout", type=float, default=10.0, help="HTTP timeout in seconds"
    )
    parser.add_argument(
        "-n",
        "--iterations",
        type=int,
        default=1,
        help="Number of iterations to sample time difference",
    )
    parser.add_argument(
        "-i",
        "--interval-ms",
        type=int,
        default=500,
        help="Sleep interval between iterations in milliseconds",
    )
    args = parser.parse_args()

    if args.iterations <= 0:
        print("Argument error: --iterations must be > 0")
        return 1
    if args.interval_ms < 0:
        print("Argument error: --interval-ms must be >= 0")
        return 1

    close_diffs = []
    server_diffs = []

    for idx in range(args.iterations):
        try:
            quote = fetch_quote(args.symbol, args.timeout)
            server_ts_ms = fetch_server_time(args.timeout)
        except urllib.error.HTTPError as exc:
            print(f"HTTP error: {exc.code} {exc.reason}")
            return 1
        except urllib.error.URLError as exc:
            print(f"Network error: {exc.reason}")
            return 1
        except (ValueError, json.JSONDecodeError) as exc:
            print(f"Parse error: {exc}")
            return 1

        close_ts_ms = int(quote["closeTime"])
        local_ts_ms = int(time.time() * 1000)
        diff_close_ms = local_ts_ms - close_ts_ms
        diff_server_ms = local_ts_ms - server_ts_ms

        close_diffs.append(diff_close_ms)
        server_diffs.append(diff_server_ms)

        print(
            f"[{idx + 1}/{args.iterations}] symbol={quote.get('symbol', args.symbol.upper())} "
            f"lastPrice={quote.get('lastPrice')} bidPrice={quote.get('bidPrice')} "
            f"askPrice={quote.get('askPrice')}"
        )
        print(f"  binance_quote_ts_ms(closeTime): {close_ts_ms}")
        print(f"  binance_server_ts_ms(serverTime): {server_ts_ms}")
        print(f"  local_ts_ms: {local_ts_ms}")
        print(f"  local_minus_closeTime_ms: {diff_close_ms}")
        print(f"  local_minus_serverTime_ms: {diff_server_ms}")

        if idx < args.iterations - 1 and args.interval_ms > 0:
            time.sleep(args.interval_ms / 1000.0)

    print("summary:")
    print(
        "  closeTime diff(ms): "
        f"min={min(close_diffs)} max={max(close_diffs)} "
        f"avg={statistics.mean(close_diffs):.2f} "
        f"median={statistics.median(close_diffs):.2f}"
    )
    print(
        "  serverTime diff(ms): "
        f"min={min(server_diffs)} max={max(server_diffs)} "
        f"avg={statistics.mean(server_diffs):.2f} "
        f"median={statistics.median(server_diffs):.2f}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
