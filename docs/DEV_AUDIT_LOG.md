# DEV_AUDIT_LOG.md

One line per meaningful build action by the assistant. Human-readable build
history — not the app's own `audit` DynamoDB table (A7), which records
runtime agent/approval events. Append-only.

Format: `YYYY-MM-DD HH:MM step-N: description`

2026-12-10 06:50 step-0: detected environment (Amazon Linux 2023, workshop EC2 instance, nginx /app/ routing, port 8096 free, region us-west-2)
2026-12-10 06:50 step-0: removed stale non-git nicegui/app/ scaffold after human confirmation; rebuilt per A6 layout
2026-12-10 06:52 step-0: scaffolded frontend/ with Vite+React+TS, installed Tailwind v4 + shadcn/ui, fixed stray "@/" dir from a components.json alias-resolution quirk
2026-12-10 06:58 step-0: wrote scripts/probe_aws.py (24 probes); ran it, 24/24 OK, verified no n6-engage-probe-* leftovers
2026-12-10 07:00 step-0: wrote CAPABILITIES.md, CLAUDE.md, BUILD_LOG.md, ARCHITECTURE_AS_BUILT.md, tests/test_config.py
2026-12-10 07:03 step-0: git init + first commit (41 files)
2026-12-10 07:05 step-0: installed gh CLI to ~/.local/bin (no package available via dnf); device-code login as next24-n6
2026-12-10 07:07 step-0: pushed main to https://github.com/next24-n6/n6-engage
2026-12-10 07:12 process: added push-gate / dev-audit-log / issue-file / tracker conventions to CLAUDE.md per human request; confirmed region is already Oregon (us-west-2), no change needed
2026-12-10 07:20 step-1: wrote data/generate.py (deterministic, seed=24) — taxonomy, teams, 120 profiles, HRIS sources, activities, 8 weeks of events, baseline recognition, rules/kb, golden/twins/behaviour scenarios, demo cast
2026-12-10 07:28 step-1: found + fixed bug — demo-cast overrides (mentoring_pref/shift/consent) were drifting the exact-count distributions off-target; rebuilt pool assignment to exclude cast positions and backfill with their fixed values exactly
2026-12-10 07:30 step-1: found + fixed bug — recognition_public pool overlapped the null-consent group and got silently discarded; redrew it only from people who have a consent record
2026-12-10 07:33 step-1: found + fixed bug — gaming-actor injection (40-event burst, self-endorse, A<->B ring) landed on demo-cast members (Arjun/Sneha/Rahul), skewing the office-group parity average; moved to non-cast employee indices
2026-12-10 07:35 step-1: added balance_true_contribution_parity() to deterministically bring remote/hybrid/office true-contribution rates within +/-5% by promoting zero-point events to meaningful ones (skipping protected/cast/gaming rows)
2026-12-10 07:36 step-1: wrote data/validate.py (pydantic models per source) and tests/test_synthetic_data.py (24 tests); all pass, full suite 30/30
2026-12-10 07:37 step-1: wrote DATA_CARD.md documenting purpose, generator, distributions, and every intentionally injected bias/mess and why
