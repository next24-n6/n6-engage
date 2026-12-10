# step1-true-contribution-parity-exceeds-tolerance

**Type:** bug
**Step:** 1
**Date:** 2026-12-10

## Problem

The spec requires true meaningful-contribution rates to be equal across
work arrangements within ±5% "by construction" (A2/Step 1). The initial
generator assigned each employee an independent random base rate
(`rng.uniform(0.6, 1.4)`) with no correlation to work arrangement, on the
assumption that independent randomness would average out close enough.
Measured gap (remote vs office) was 16%, over 3x the allowed tolerance —
made worse by [[step1-gaming-actors-hit-demo-cast]] landing a 40-event burst
on the small (30-person) office group.

## Root cause

With group sizes of only 30-50 people, independent per-employee random
rates have enough sampling variance that a ≤5% gap is not reliable by
chance — the spec's "within ±5%" is a hard construction requirement, not a
statistical property to hope for.

## Resolution

After fixing the gaming-actor placement, added
`balance_true_contribution_parity()`: it computes each arrangement group's
average true-contribution count, and for any group more than 5% below the
overall mean, deterministically promotes a sorted, non-protected selection
of that group's existing zero-point event rows (type `join`/`leave`/`post`/
`thread_reply`) to a meaningful type (`answer_accepted`) until the group is
within tolerance. Demo-cast rows and `E-GAME-*`/`E-DEMO-*` fixture rows are
explicitly skipped so the hand-authored narrative and gaming test cases are
never touched. Verified: regenerated data has a remote-vs-office gap of
3.2% (within ±5%), and the resulting baseline-recognition bias (which is
derived from these same counts × an arrangement bias factor) lands at
39.6% — inside the required 30-45% band.

## Files changed

- `data/generate.py` — added `_meaningful_counts()` and
  `balance_true_contribution_parity()`, called from `generate()` right
  after `build_events()`
- `tests/test_synthetic_data.py::test_true_contribution_parity_within_5_percent`
- `tests/test_synthetic_data.py::test_baseline_recognition_gap_in_30_to_45_percent`
