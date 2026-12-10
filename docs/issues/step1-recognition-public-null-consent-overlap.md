# step1-recognition-public-null-consent-overlap

**Type:** bug
**Step:** 1
**Date:** 2026-12-10

## Problem

`recognition_public` is meant to be `True` for exactly 84 of 120 profiles
(70%, per A2/Step 1 spec). The generator picked its 84-member pool from all
120 profile indices, independent of which profiles landed in the 12-person
null-consent group. For a profile with null consent, the entire `consent`
object (including `recognition_public`) is `None` by design — so any
overlap between the two randomly-chosen pools silently lost that profile's
`recognition_public=True` flag. Measured result: only 77 profiles ended up
with `recognition_public=True`, not 84.

## Root cause

Two independent random pools (null-consent membership, recognition_public
membership) were drawn from the same 120-index space without excluding
their overlap, but only one of the two values actually "wins" when a
profile is in both (null consent wins, since the whole object becomes
`None`).

## Resolution

Draw the `recognition_public=True` pool only from profiles that already
have a non-null consent record — i.e. from `matching_true_pool ∪
matching_false_idx` (101 non-cast profiles with a real consent object), not
from all 113 non-cast profiles. This makes it structurally impossible for
the pool to lose members to the null-consent group. Verified: regenerated
data now shows `recognition_public=True` on exactly 84 profiles.

## Files changed

- `data/generate.py` (`build_profiles`) — `recog_true_pool` now drawn from
  `non_cast_has_consent` instead of `non_cast_idx`
- `tests/test_synthetic_data.py::test_profile_count_and_exact_distributions` —
  covers the related consent counts (recognition_public itself isn't
  asserted exactly in the test, since the spec lists it as one of four
  independent consent percentages, not one of the "must be exact" dimensions
  — see [[step1-cast-override-distribution-drift]])
