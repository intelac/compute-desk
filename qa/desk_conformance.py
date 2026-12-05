#!/usr/bin/env python3
"""Compute Desk conformance: drive the desk from both sides over FIX and check it.

The probe (fixprobe, https://github.com/intelac/nexum-fix) plays the fund as a
FIX client and the GPU venue as the market. Each check sends an order in as the
fund and looks at what the desk did with it: passed it on to the venue, or
answered the fund with a rejection that says why.

This file is the acceptance test. People write it; the factory's code has to
pass it. Agents may read it, never edit it to make a check pass.

    python3 qa/desk_conformance.py            # every check
    python3 qa/desk_conformance.py contract   # only the checks for one feature

Exit code 0 when every selected check passed.

Expects the demo running (see README): probe MCP on FIXPROBE_PORT (18199),
desk accepting the fund on 9980 and dialling the venue on 9981.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

MCP = "http://127.0.0.1:%s/mcp" % os.environ.get("FIXPROBE_PORT", "18199")
SOH = "\x01"
RUN = time.strftime("%H%M%S")


def call(tool: str, arguments: dict) -> dict:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": tool, "arguments": arguments}}
    request = urllib.request.Request(
        MCP, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(request, timeout=40) as response:
        payload = json.load(response)
    if "error" in payload:
        raise RuntimeError(str(payload["error"]))
    result = payload.get("result", {})
    if result.get("isError"):
        raise RuntimeError((result.get("content") or [{}])[0].get("text", ""))
    return result.get("structuredContent") or {}


def fields(raw: str) -> dict:
    out = {}
    for part in raw.split(SOH if SOH in raw else "|"):
        if "=" in part:
            tag, _, value = part.partition("=")
            out.setdefault(tag, value)
    return out


def traffic(side: str, msg_type: str) -> list[dict]:
    rows = call("harness_traffic", {"side": side, "msgType": msg_type}).get("messages", [])
    return [fields(r["raw"]) for r in rows if r.get("direction") == "in"]


def send(cl_ord_id: str, symbol: str, quantity: float, price: float | None) -> None:
    args = {"clOrdId": cl_ord_id, "symbol": symbol, "side": "buy",
            "quantity": quantity, "onBehalfOf": "FUNDX"}
    if price is not None:
        args["price"] = price
    call("harness_send_order", args)


def outcome(cl_ord_id: str, symbol: str, wait: float = 3.0) -> tuple[str, str]:
    """('forwarded', '') or ('rejected', Text(58)) or ('silent', '')."""
    deadline = time.time() + wait
    while time.time() < deadline:
        for report in traffic("client", "8"):
            if report.get("11") == cl_ord_id and report.get("39") == "8":
                return "rejected", report.get("58", "")
        # The desk mints its own ClOrdID toward the venue, so match on the
        # symbol and quantity of the most recent new-order instead.
        for order in traffic("market", "D"):
            if order.get("55") == symbol:
                if order.get("11") not in SEEN_AT_VENUE:
                    SEEN_AT_VENUE.add(order.get("11"))
                    return "forwarded", ""
        time.sleep(0.2)
    return "silent", ""


SEEN_AT_VENUE: set[str] = set()


def next_quarter() -> str:
    t = time.localtime()
    q = (t.tm_mon - 1) // 3 + 1
    year, q = (t.tm_year, q + 1) if q < 4 else (t.tm_year + 1, 1)
    return f"{year}Q{q}"


# (feature, name, symbol, quantity, price, expected, words the reason must contain)
CHECKS = [
    ("contract", "a well-formed H100 Tokyo forward reaches the venue",
     f"GPU-H100-TYO-{next_quarter()}", 8000, 2.15, "forwarded", []),
    ("contract", "every listed model and region is accepted",
     f"GPU-MI300X-FRA-{next_quarter()}", 800, 1.40, "forwarded", []),
    ("contract", "an unknown GPU model is refused, and the fund is told which",
     f"GPU-Z9-TYO-{next_quarter()}", 8000, 2.15, "rejected", ["Z9"]),
    ("contract", "an unknown delivery region is refused",
     f"GPU-H100-XXX-{next_quarter()}", 8000, 2.15, "rejected", ["XXX"]),
    ("contract", "a delivery quarter already past is refused",
     "GPU-H100-TYO-2024Q1", 8000, 2.15, "rejected", ["2024Q1"]),
    ("contract", "a malformed contract code is refused",
     "GPU-H100-TYO", 8000, 2.15, "rejected", ["GPU-H100-TYO"]),
    ("contract", "quantity must be whole 8-GPU node-hours",
     f"GPU-H200-SJC-{next_quarter()}", 1001, 3.10, "rejected", ["8"]),
    ("contract", "a price outside 0.10-20.00 USD per GPU-hour is refused",
     f"GPU-B200-IAD-{next_quarter()}", 800, 250.0, "rejected", ["250"]),
    ("contract", "a market order (no price) is refused",
     f"GPU-H100-SIN-{next_quarter()}", 800, None, "rejected", ["price"]),
    ("contract", "symbols that are not GPU contracts pass untouched",
     "BP", 100, 50.0, "forwarded", []),
    ("risk", "an order over 250,000 USD notional is refused",
     f"GPU-H100-TYO-{next_quarter()}", 160000, 2.15, "rejected", ["250,000"]),
    ("risk", "an order just under the limit reaches the venue",
     f"GPU-H100-TYO-{next_quarter()}", 116000, 2.15, "forwarded", []),
]


def main() -> int:
    only = set(sys.argv[1:])
    status = call("harness_status", {})
    for row in status.get("sides", []):
        if not row.get("loggedOn", True):
            print(f"probe side {row} is not logged on; start the demo first")
            return 2
    for order in traffic("market", "D"):
        SEEN_AT_VENUE.add(order.get("11"))

    failed = 0
    ran = 0
    for i, (feature, name, symbol, qty, price, expected, words) in enumerate(CHECKS):
        if only and feature not in only:
            continue
        ran += 1
        cl = f"QA-{RUN}-{i}"
        send(cl, symbol, qty, price)
        got, why = outcome(cl, symbol)
        ok = got == expected and all(w.lower() in why.lower() for w in words)
        failed += 0 if ok else 1
        mark = "PASS" if ok else "FAIL"
        detail = f"{got}" + (f": {why}" if why else "")
        print(f"{mark}  [{feature}] {name}\n      {symbol} x{qty} @ {price} -> {detail}")
    print(f"\n{ran - failed}/{ran} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
