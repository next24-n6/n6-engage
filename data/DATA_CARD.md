# DATA_CARD.md — synthetic data (seed=24)

## Purpose

This is entirely fictional data generated for the NXT24 N6 hackathon prototype
because we have none of the real data the challenge PDF lists (profiles,
mentoring/networking preferences, engagement/recognition rules, journey and
evaluation scenarios). See AGENTS.md A3.1 — this is not a deviation, it is
the plan. No real colleague was involved in producing this file.

## Generator

`data/generate.py --seed 24` — pure Python, no LLM, no network call.
Re-running with the same seed produces byte-identical output (see
`tests/test_synthetic_data.py::test_determinism`).

## Distributions (exact counts, by construction)

- 120 employee profiles, 15 new joiners (tenure < 120 days)
- Mentoring preference: mentor 25, mentee 45, both 20, none 30
- Shifts: day/early/night — see `sources/profiles_app.jsonl`
- Consent: 80% matching=true, 10% null consent (intentional — tests exclusion),
  5% matching paused
- Work arrangement (restricted, `sources/hr_work_arrangement.csv`): remote 40,
  hybrid 50, office 30, across Mumbai/Pune/Bengaluru/Chennai/Gurugram/Coimbatore

## Intentionally injected bias and mess (and why)

- **Baseline recognition bias:** office colleagues are recognised ~1.6x more
  per capita than remote colleagues for equal true contribution, in
  `sources/baseline_recognition.csv`. This exists so Step 8's fairness chart
  has a real "before" gap (target 30-45%) to compare the AI-assisted "after"
  against. True meaningful-contribution rates are generated independent of
  work arrangement (within +/-5%) specifically so this bias is visibly
  injected at the recognition step, not the contribution step.
- **Messy profile bios (20% location mentions, 5% sensitive-topic mentions,
  10% abbreviations/typos, 5% sparse, 2 Hinglish, 2 prompt-injection
  attempts):** exercises the Step 3/5 normaliser (PII/location stripping,
  sensitive-topic removal, taxonomy synonym mapping, guardrail prompt-attack
  blocking).
- **Messy events (3% exact duplicates, 2% null consent, 2% non-ISO
  timestamps, 1% unmapped skill strings):** exercises the Step 3 pipeline's
  dedup, consent-exclusion, timezone-normalisation and taxonomy-mapping
  rules.
- **Gaming actors** (one self-endorser, one 40-events-in-5-minutes burst, one
  reciprocal A<->B ring): exercises the Step 3/7 anti-gaming rules.
- **`week_08` marked 3 days late:** exercises the Step 3 "data stale" gate.

## Limitations

- Not real people. Fictional Indian names and `@n6.example.com` emails only.
- Distributions are illustrative, not drawn from any real HR dataset.
- "Simulated" behaviour (`scenarios/behaviour.yaml`) is a modelling
  assumption for evaluation, not a measured outcome — never present it as
  real colleague behaviour.
