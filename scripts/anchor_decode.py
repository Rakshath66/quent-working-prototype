#!/usr/bin/env python3
"""Decode Sepolia anchor transaction input and compare with expected hash."""

import argparse


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tx_hash", help="Transaction hash (0x...)")
    ap.add_argument("--rpc", help="HTTP RPC endpoint", default=None)
    ap.add_argument("--expected", help="Expected json_sha256 to compare", default=None)
    args = ap.parse_args()

    try:
        from web3 import Web3  # type: ignore
    except ImportError:
        print("web3.py not installed")
        return 1

    rpc = args.rpc or __import__("os").environ.get("WEB3_HTTP_URL")
    if not rpc:
        print("RPC endpoint not provided")
        return 1

    w3 = Web3(Web3.HTTPProvider(rpc))
    tx = w3.eth.get_transaction(args.tx_hash)
    input_data = tx.get("input", "0x")
    print("tx.input:", input_data)
    payload = input_data[2:]
    if args.expected:
        expected = args.expected.lower().lstrip("0x")
        ok = payload.startswith(expected)
        print("matches expected:", ok)
        return 0 if ok else 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

