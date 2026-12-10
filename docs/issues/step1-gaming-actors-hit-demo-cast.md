# step1-gaming-actors-hit-demo-cast

**Type:** bug
**Step:** 1
**Date:** 2026-12-10

## Problem

`_inject_gaming_actors` picked its self-endorser, burst actor and A<->B ring
actors from `employee_ids[0..3]`. Since `employee_ids` is built as
`DEMO_CAST_IDS + <generated>`, those first four positions are Arjun, Sneha
and Rahul (demo-cast members), not anonymous test fixtures. In particular
the 40-event-in-5-minutes burst landed entirely on Arjun, who is `office`
arrangement — this alone pushed the office group's true-contribution
average up by 40/30 ≈ 1.33 events per person, blowing the required ±5%
remote-vs-office parity bound (measured gap was 16%, see
[[step1-true-contribution-parity-exceeds-tolerance]]).

## Root cause

The gaming-actor picks were written against raw list indices without
accounting for `DEMO_CAST_IDS` occupying the first 7 positions of
`employee_ids`.

## Resolution

Changed `_inject_gaming_actors` to select all four gaming-actor roles from
`employee_ids[len(DEMO_CAST_IDS):]` (i.e. strictly non-cast, generated
employees). Verified: none of the self-endorser/burst/ring event rows now
have an `employee_id` in the demo-cast set (asserted in
`test_gaming_actors_present_and_not_demo_cast`).

## Files changed

- `data/generate.py` (`_inject_gaming_actors`) — actor selection moved to
  `employee_ids[len(DEMO_CAST_IDS):]`
- `tests/test_synthetic_data.py::test_gaming_actors_present_and_not_demo_cast`
