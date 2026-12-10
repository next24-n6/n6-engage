# step1-cast-override-distribution-drift

**Type:** bug
**Step:** 1
**Date:** 2026-12-10

## Problem

`data/generate.py` assigns exact-count distributions (mentoring preference,
shift, new-joiner tenure, consent) by randomly splitting all 120 profile
indices into pools of the exact target sizes (e.g. mentor=25, mentee=45,
both=20, none=30). The 7 demo-cast members (Priya, Arjun, Sneha, Rahul,
Kavya, Amit, Meera) then get their `mentoring_pref`/`shift`/`tenure_start`/
`consent` fields overwritten with fixed values required by the demo story
(A9). Those fixed values didn't match whatever pool each cast member had
randomly landed in, so the final aggregate counts drifted off the spec's
exact targets — e.g. measured `mentoring_pref` came out `mentee=47, none=31,
mentor=22, both=20` instead of the required `25/45/20/30`.

## Root cause

Pool assignment and demo-cast override were two independent steps applied
in sequence without reconciling them — the override silently changed group
membership after the exact split had already been computed.

## Resolution

Reworked `build_profiles` to split each exact-count pool only over the
**non-cast** indices, with each category's target reduced by however many
of the 7 cast members are fixed into that category (e.g. mentor target
25 - 2 = 23 for the non-cast pool, since Arjun and Meera are both fixed as
`mentor`). The cast's fixed indices are then unioned back in. Verified by
regenerating and checking every target count lands exactly: mentoring_pref
`{mentee: 45, none: 30, mentor: 25, both: 20}`, shift `{day: 85, early: 20,
night: 15}`, new joiners `15`, consent `(96, 12, 12)`.

## Files changed

- `data/generate.py` (`build_profiles`) — `cast_idx`/`non_cast_idx` split,
  per-category cast-count subtraction before `_pick_exact`
- `tests/test_synthetic_data.py::test_profile_count_and_exact_distributions` —
  asserts the exact counts
