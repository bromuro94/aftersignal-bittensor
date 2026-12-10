# AfterSignal for Bittensor — Subnet Heartbeat Monitor

A dead-man's switch for Bittensor subnet operators: it watches miner/validator
endpoints, gives each a grace period, and escalates with a concrete alert the
moment a node has been silent too long — before missed emissions become the
notification system.

## Disclosure (pre-existing project)

This is **new code written during the 2026 Bittensor Global Hackathon**
(started 2026-12-10). It reuses the *concept* of the author's earlier
AfterSignal Protocol (heartbeat → grace → automatic action, built for
Reactive Network hackathons), but shares no code with it and targets a
different problem: operator liveness on Bittensor subnets (Track 2 —
Developer Tools & Infrastructure).

## How it works

State machine per node: `ACTIVE → MISSED` (failing, inside grace) `→ ALERT`
(grace expired). Recovery resets instantly. Alerts fire once per outage and
say what to check first: process, axon port, registration/emission status.

- Zero dependencies: Python 3.10+ standard library only.
- Endpoints: `http(s)://host:port/health` or `tcp://host:port` (axon port).
- State persists to JSON, so a cron/systemd timer every minute is enough.

## Run it

```bash
python3 subnet_heartbeat.py demo            # simulated outage, no network needed
cp config.example.json config.json          # edit with your nodes
python3 subnet_heartbeat.py check --config config.json --state state.json
python3 -m unittest discover -s tests -v    # 6 tests
```

## Roadmap to final submission (12 Jan 2027)

- [ ] Live subtensor check (registration / emission / last-update block) alongside endpoint checks
- [ ] Alert channels: Telegram + webhook
- [ ] Static HTML health dashboard generated from state.json
- [ ] Demo video (screen recording, synthetic voiceover)
