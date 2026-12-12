#!/usr/bin/env python3
"""Create a local S1 operator observation from the scoped smoke receipts."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import time
import uuid

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pending", "staged", "seed", "bridge"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pending = read(args.pending)["pending"]
    candidate = read(args.staged)
    seed = read(args.seed)
    slot = candidate["slot"]
    fixture, = (item for item in seed["fixtures"] if item["slot"] == slot)

    if candidate["id"] not in (pending["to"], pending["from"]):
        raise SystemExit("candidate is outside the pending operation")
    operation = pending["id"]
    if slot not in ("a", "b") or not re.fullmatch(r"[0-9a-f]{64}", operation):
        raise SystemExit("invalid fixture operation or slot")
    org = str(uuid.UUID(fixture["org"]))
    readback = [str(HERE / "runtime-readback.py"), str(args.bridge), operation, slot]
    before = json.loads(subprocess.check_output(readback, text=True, timeout=45))
    started = time.time_ns()
    browser = subprocess.check_output(
        [str(HERE / "verify-slot.sh"), str(args.bridge), str(args.seed), slot, operation],
        text=True, timeout=120,
    )
    browser_api, browser_ws = map(json.loads, browser.splitlines())
    callback = json.loads(subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "nikolas@protopi",
         "docker", "exec", "-i", f"item136-s1-gateway-{slot}", "node", "--input-type=module",
         "-", slot, org, operation],
        input=(HERE / "callback-smoke.mjs").read_text(), text=True, timeout=30,
    ))
    finished = time.time_ns()
    after = json.loads(subprocess.check_output(readback, text=True, timeout=45))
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
    if (before.get("operation") != operation or before.get("slot") != slot
            or {k: v for k, v in before.items() if k != "observed_at_ns"} !=
            {k: v for k, v in after.items() if k != "observed_at_ns"}):
        raise SystemExit("fixture launch or data changed during smoke")

    print(json.dumps({
        "operation": pending["id"], "candidate": candidate["id"], "slot": slot,
        "scope": "synthetic-loopback",
        "runtime": {"before": before, "after": after,
                    "smoke_started_ns": started, "smoke_finished_ns": finished},
        "checks": dict.fromkeys(("browser_rpc", "callback_allow", "callback_deny"), True),
    }, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(f"fixture smoke refused: {error}") from None
