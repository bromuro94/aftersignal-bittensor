#!/usr/bin/env python3
"""AfterSignal for Bittensor — dead-man's-switch heartbeat monitor for subnet operators.

New code written 2026-12-10 for the 2026 Bittensor Global Hackathon (Track 2:
Developer Tools & Infrastructure). It reuses the *idea* behind AfterSignal
(heartbeat -> grace period -> automatic action) but is an independent tool:
it watches miner/validator endpoints and escalates when one goes silent,
instead of releasing vault assets.

Zero dependencies (Python 3.10+ stdlib only), zero cost to run.
"""
from __future__ import annotations

import argparse
import json
import socket
import time
import urllib.request
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path


class Status(str, Enum):
    ACTIVE = "ACTIVE"      # last check OK
    MISSED = "MISSED"      # failing, still inside grace period
    ALERT = "ALERT"        # grace expired: operator must act


@dataclass
class Node:
    name: str
    kind: str              # "miner" | "validator"
    netuid: int
    endpoint: str          # http(s)://host:port/health  or  tcp://host:port
    grace_seconds: int = 900


@dataclass
class NodeState:
    name: str
    status: Status = Status.ACTIVE
    last_ok_at: float | None = None
    consecutive_failures: int = 0
    alerted_at: float | None = None
    history: list[dict] = field(default_factory=list)


def check_endpoint(endpoint: str, timeout: float = 5.0) -> bool:
    """Return True if the endpoint answers. Supports http(s):// and tcp://."""
    try:
        if endpoint.startswith(("http://", "https://")):
            req = urllib.request.Request(endpoint, method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return 200 <= resp.status < 400
        if endpoint.startswith("tcp://"):
            host, _, port = endpoint[6:].rpartition(":")
            with socket.create_connection((host, int(port)), timeout=timeout):
                return True
    except Exception:
        return False
    raise ValueError(f"Unsupported endpoint scheme: {endpoint}")


def evaluate(node: Node, state: NodeState, ok: bool, now: float) -> NodeState:
    """Advance the dead-man's-switch state machine for one check result."""
    if ok:
        state.status = Status.ACTIVE
        state.last_ok_at = now
        state.consecutive_failures = 0
        state.alerted_at = None
    else:
        state.consecutive_failures += 1
        if state.last_ok_at is None:
            state.last_ok_at = now  # grace runs from first sighting
        if now - state.last_ok_at >= node.grace_seconds:
            if state.status is not Status.ALERT:
                state.alerted_at = now
            state.status = Status.ALERT
        else:
            state.status = Status.MISSED
    state.history.append(
        {"at": now, "ok": ok, "status": state.status.value,
         "failures": state.consecutive_failures}
    )
    state.history = state.history[-100:]
    return state


def run_checks(nodes: list[Node], states: dict[str, NodeState],
               now: float | None = None, checker=check_endpoint) -> list[dict]:
    """Check every node once; return alert dicts for nodes newly in ALERT."""
    now = time.time() if now is None else now
    alerts = []
    for node in nodes:
        state = states.setdefault(node.name, NodeState(name=node.name))
        was = state.status
        evaluate(node, state, checker(node.endpoint), now)
        if state.status is Status.ALERT and was is not Status.ALERT:
            alerts.append({
                "node": node.name, "kind": node.kind, "netuid": node.netuid,
                "endpoint": node.endpoint, "silent_for_seconds": now - (state.last_ok_at or now),
                "message": (f"{node.kind} '{node.name}' (netuid {node.netuid}) silent "
                            f"past its {node.grace_seconds}s grace period — check the process, "
                            f"then the axon port, then registration/emission status."),
            })
    return alerts


def save_state(states: dict[str, NodeState], path: Path) -> None:
    path.write_text(json.dumps({k: asdict(v) for k, v in states.items()}, indent=2))


def load_state(path: Path) -> dict[str, NodeState]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text())
    out = {}
    for name, data in raw.items():
        data["status"] = Status(data["status"])
        out[name] = NodeState(**data)
    return out


def demo() -> None:
    """Simulated outage: validator answers, then goes silent past grace."""
    node = Node("validator-1", "validator", netuid=1,
                endpoint="tcp://127.0.0.1:8091", grace_seconds=600)
    states: dict[str, NodeState] = {}
    t0 = 1_700_000_000.0
    script = [(t0, True), (t0 + 300, False), (t0 + 599, False),
              (t0 + 600, False), (t0 + 900, True)]
    for now, ok in script:
        alerts = run_checks([node], states, now=now, checker=lambda ep, ok=ok: ok)
        print(f"t+{int(now - t0):>4}s  endpoint={'up  ' if ok else 'DOWN'}  "
              f"-> {states[node.name].status.value}")
        for a in alerts:
            print(f"        ALERT: {a['message']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run the simulated outage")
    chk = sub.add_parser("check", help="check nodes from a JSON config once")
    chk.add_argument("--config", required=True, help='JSON list of node objects')
    chk.add_argument("--state", default="state.json")
    args = ap.parse_args()

    if args.cmd == "demo":
        demo()
        return
    nodes = [Node(**n) for n in json.loads(Path(args.config).read_text())]
    states = load_state(Path(args.state))
    alerts = run_checks(nodes, states)
    save_state(states, Path(args.state))
    for name, s in states.items():
        print(f"{name}: {s.status.value} (failures={s.consecutive_failures})")
    for a in alerts:
        print(f"ALERT: {a['message']}")


if __name__ == "__main__":
    main()
