#!/usr/bin/env python3
"""Create a local S1 operator observation from the scoped smoke receipts."""

import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pending", "staged", "seed", "browser", "callback", "runtime"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pending = read(args.pending)["pending"]
    candidate = read(args.staged)
    seed = read(args.seed)
    browser_api, browser_ws = map(json.loads, args.browser.read_text().splitlines())
    callback = read(args.callback)
    runtime = read(args.runtime)
    slot = candidate["slot"]
    fixture, = (item for item in seed["fixtures"] if item["slot"] == slot)

    if candidate["id"] not in (pending["to"], pending["from"]):
        raise SystemExit("candidate is outside the pending operation")
    if browser_api != {"operation": pending["id"], "slot": slot, "signin": 200, "ownOrg": 200,
                       "otherOrg": 403, "otherGatewayToken": 404}:
        raise SystemExit("fixture user and tenant checks did not pass")
    trace = browser_ws["trace"]
    if (browser_ws["gatewayPort"] != fixture["port"]
            or not browser_ws["route"].endswith("/home")
            or not any(row["method"] == "challenge" for row in trace)
            or not any(row["method"] == "connect" and row.get("ok") is True and row.get("protocol") == 3
                       for row in trace)
            or not any(row["method"] in {"health", "status", "agents.list", "sessions.list"}
                       and row.get("ok") is True for row in trace)):
        raise SystemExit("browser did not verify the requested slot and RPC")
    if callback != {
        "operation": pending["id"], "slot": slot, "path": "/api/internal/channels/resolved",
        "authorized": 200, "anonymous": 401, "mismatchedIdentity": 401,
        "projections": [{"accountId": fixture["account"], "orgId": fixture["org"], "type": "telegram"}],
    }:
        raise SystemExit("callback did not verify the expected isolated projection")
    if runtime.get("operation") != pending["id"] or runtime.get("slot") != slot:
        raise SystemExit("runtime readback did not verify the expected operation and slot")

    print(json.dumps({
        "operation": pending["id"], "candidate": candidate["id"], "slot": slot,
        "scope": "synthetic-loopback",
        "runtime": runtime,
        "checks": dict.fromkeys(("browser_rpc", "callback_allow", "callback_deny"), True),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
