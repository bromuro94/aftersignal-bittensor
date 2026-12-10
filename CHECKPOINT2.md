# Bittensor Checkpoint #2 (Working Prototype) — draft, window 13–22 Dec 2026

**Project:** AfterSignal for Bittensor — Subnet Heartbeat Monitor
**Track:** 2. Developer Tools & Infrastructure
**Builder:** Ivan Ghisleni (solo)

## What exists today (prototype, 2026-12-10)
- Working heartbeat monitor (Python stdlib, zero dependencies): per-node
  ACTIVE → MISSED → ALERT state machine with configurable grace periods,
  HTTP/TCP endpoint checks, JSON state persistence, one alert per outage.
- `demo` mode simulates a validator outage end-to-end with no network.
- 6 unit tests passing; README with explicit disclosure of the pre-existing
  AfterSignal concept and what is new here.

## Why it fits Bittensor
Miners/validators lose emissions when a process dies silently. Existing
monitoring is generic uptime tooling; this is operator-native: netuid-aware
alerts that name the first three things to check (process, axon port,
registration/emission status), designed to grow into subtensor-aware checks
(last-update block, emission trend) before the final submission.

## Next before final (10–12 Jan 2027)
Subtensor live checks, Telegram/webhook alerts, HTML dashboard, demo video.

## Open item to verify on HackQuest before submitting checkpoint
Checkpoint #1 (proposal, closed 9 Dec) was missed; registration on
2026-12-10 succeeded, but confirm late entry / checkpoint optionality in
platform or with organizers before relying on Checkpoint #2.
