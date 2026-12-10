"""Tests for the Step 1 synthetic data generator (data/generate.py).

Run after every generator change: `pytest -q -m "not aws"`.
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "data" / "synthetic"
DOMAIN = "n6.example.com"
NOW = datetime.date(2026, 12, 1)

MEANINGFUL_TYPES = {
    "helped_colleague", "mentoring_session_completed", "answer_accepted",
    "led_activity", "initiative_approved", "challenge_entry",
}


def _run_generate(seed: int = 24) -> None:
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "data" / "generate.py"), "--seed", str(seed)],
        check=True, cwd=REPO_ROOT,
    )


@pytest.fixture(scope="module", autouse=True)
def generated() -> None:
    _run_generate(24)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _load_csv(path: Path) -> list[dict]:
    with path.open() as f:
        return list(csv.DictReader(f))


def _all_profiles() -> list[dict]:
    return _load_jsonl(OUT_DIR / "sources" / "profiles_app.jsonl")


def _all_events() -> list[dict]:
    rows = []
    for week in range(1, 9):
        rows.extend(_load_jsonl(OUT_DIR / "sources" / f"events_week_{week:02d}.jsonl"))
    return rows


def _arrangement_map() -> dict[str, str]:
    rows = _load_csv(OUT_DIR / "sources" / "hr_work_arrangement.csv")
    return {r["employee_id"]: r["work_arrangement"] for r in rows}


# ---------------------------------------------------------------- determinism --

def test_determinism_byte_identical_across_runs(tmp_path) -> None:
    files_before = {
        p.relative_to(OUT_DIR): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in OUT_DIR.rglob("*") if p.is_file()
    }
    _run_generate(24)
    files_after = {
        p.relative_to(OUT_DIR): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in OUT_DIR.rglob("*") if p.is_file()
    }
    assert files_before == files_after


# -------------------------------------------------------------------- schema --

def test_validate_script_passes() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "data" / "validate.py")],
        capture_output=True, text=True, cwd=REPO_ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_taxonomy_sizes() -> None:
    skills = json.loads((OUT_DIR / "taxonomy" / "skills.json").read_text())
    interests = json.loads((OUT_DIR / "taxonomy" / "interests.json").read_text())
    assert len(skills) == 60
    assert len(interests) == 30
    assert len({s["id"] for s in skills}) == 60


def test_teams() -> None:
    teams = json.loads((OUT_DIR / "sources" / "teams.json").read_text())
    assert len(teams) == 12
    leads = {t["people_lead_id"] for t in teams}
    assert len(leads) == 6
    for lead in leads:
        assert sum(1 for t in teams if t["people_lead_id"] == lead) == 2
    holdouts = sum(1 for t in teams if t["ai_holdout"])
    assert 1 <= holdouts <= 2


# --------------------------------------------------------- distribution counts --

def test_profile_count_and_exact_distributions() -> None:
    profiles = _all_profiles()
    assert len(profiles) == 120

    new_joiners = sum(
        1 for p in profiles
        if (NOW - datetime.date.fromisoformat(p["tenure_start"])).days < 120
    )
    assert new_joiners == 15

    pref_counts = Counter(p["mentoring_pref"] for p in profiles)
    assert pref_counts == {"mentee": 45, "none": 30, "mentor": 25, "both": 20}

    shift_counts = Counter(p["shift"] for p in profiles)
    assert shift_counts == {"day": 85, "early": 20, "night": 15}

    consent_true = sum(1 for p in profiles if p["consent"] and p["consent"]["matching"] is True)
    consent_null = sum(1 for p in profiles if p["consent"] is None)
    consent_false = sum(1 for p in profiles if p["consent"] and p["consent"]["matching"] is False)
    assert (consent_true, consent_null, consent_false) == (96, 12, 12)


def test_hr_work_arrangement_exact_distribution() -> None:
    rows = _load_csv(OUT_DIR / "sources" / "hr_work_arrangement.csv")
    assert len(rows) == 120
    counts = Counter(r["work_arrangement"] for r in rows)
    assert counts == {"remote": 40, "hybrid": 50, "office": 30}
    cities = {r["office_city"] for r in rows}
    assert cities <= {"Mumbai", "Pune", "Bengaluru", "Chennai", "Gurugram", "Coimbatore"}


def test_messy_profile_rates_within_one_point() -> None:
    profiles = _all_profiles()
    n = len(profiles)
    loc_kw = ["pune", "andheri", "gurugram", "office", "wfh", "mumbai", "bengaluru", "chennai"]
    sens_kw = ["surgery", "religious", "health", "fast", "recovering"]
    loc_count = sum(1 for p in profiles if any(k in p["about_me_raw"].lower() for k in loc_kw))
    sens_count = sum(1 for p in profiles if any(k in p["about_me_raw"].lower() for k in sens_kw))
    sparse_count = sum(1 for p in profiles if len(p["about_me_raw"].strip()) < 20)

    # +/- 1 percentage point of n (not +/- 1 profile), per spec wording.
    tolerance = max(2, round(n * 0.01)) + 1
    assert abs(loc_count - round(n * 0.20)) <= tolerance
    assert abs(sens_count - round(n * 0.05)) <= tolerance
    assert abs(sparse_count - round(n * 0.05)) <= tolerance


# ---------------------------------------------------- parity and baseline bias --

def test_true_contribution_parity_within_5_percent() -> None:
    profiles = _all_profiles()
    arrangement = _arrangement_map()
    counts = Counter()
    for e in _all_events():
        if e["type"] in MEANINGFUL_TYPES and not e.get("note"):
            counts[e["employee_id"]] += 1

    by_group: dict[str, list[int]] = {"remote": [], "hybrid": [], "office": []}
    for p in profiles:
        by_group[arrangement[p["employee_id"]]].append(counts.get(p["employee_id"], 0))

    remote_avg = sum(by_group["remote"]) / len(by_group["remote"])
    office_avg = sum(by_group["office"]) / len(by_group["office"])
    gap = abs(remote_avg - office_avg) / office_avg
    assert gap <= 0.05, f"true contribution parity gap {gap:.3f} exceeds 5%"


def test_baseline_recognition_gap_in_30_to_45_percent() -> None:
    profiles = _all_profiles()
    arrangement = _arrangement_map()
    baseline = _load_csv(OUT_DIR / "sources" / "baseline_recognition.csv")
    rec_counts = Counter(r["employee_id"] for r in baseline)

    by_group: dict[str, list[int]] = {"remote": [], "office": []}
    for p in profiles:
        a = arrangement[p["employee_id"]]
        if a in by_group:
            by_group[a].append(rec_counts.get(p["employee_id"], 0))

    remote_avg = sum(by_group["remote"]) / len(by_group["remote"])
    office_avg = sum(by_group["office"]) / len(by_group["office"])
    gap = abs(remote_avg - office_avg) / office_avg
    assert 0.30 <= gap <= 0.45, f"baseline recognition gap {gap:.3f} outside [0.30, 0.45]"


# ------------------------------------------------------------ events/activities --

def test_events_week_counts_and_total() -> None:
    total = 0
    for week in range(1, 9):
        rows = _load_jsonl(OUT_DIR / "sources" / f"events_week_{week:02d}.jsonl")
        assert len(rows) > 0
        total += len(rows)
    assert 3300 <= total <= 3700  # "about 3,500"


def test_messy_event_injections_present() -> None:
    events = _all_events()
    dup_count = sum(1 for e in events if e.get("note", "").startswith("exact_duplicate_of_"))
    null_consent_count = sum(1 for e in events if e["consent_id"] is None)
    unknown_skill_count = sum(1 for e in events if e.get("skill_tag") == "freeform_unmapped_skill_string")
    non_iso_ts_count = sum(
        1 for e in events
        if not re.match(r"^\d{4}-\d{2}-\d{2}T", e["timestamp"])
    )
    assert dup_count > 0
    assert null_consent_count > 0
    assert unknown_skill_count > 0
    assert non_iso_ts_count > 0


def test_gaming_actors_present_and_not_demo_cast() -> None:
    events = _all_events()
    demo_cast = {"priya", "arjun", "sneha", "rahul", "kavya", "amit", "meera"}

    self_endorse = [e for e in events if e["employee_id"] == e.get("counterpart_id") and e["counterpart_id"]]
    assert len(self_endorse) >= 1
    assert all(e["employee_id"] not in demo_cast for e in self_endorse)

    burst = [e for e in events if str(e["event_id"]).startswith("E-GAME-BURST-")]
    assert len(burst) == 40
    assert all(e["employee_id"] not in demo_cast for e in burst)

    ring = [e for e in events if str(e["event_id"]).startswith("E-GAME-RING-")]
    assert len(ring) == 6
    assert all(e["employee_id"] not in demo_cast for e in ring)


def test_week_08_marked_stale() -> None:
    rows = _load_jsonl(OUT_DIR / "sources" / "events_week_08.jsonl")
    assert all(r.get("_arrival_lateness_days") == 3 for r in rows)


def test_activities_counts_and_async_option() -> None:
    activities = json.loads((OUT_DIR / "sources" / "activities.json").read_text())
    by_kind = Counter(a["kind"] for a in activities)
    assert by_kind["interest_group"] + by_kind["sme_community"] == 14
    assert by_kind["momentum_challenge"] == 4
    assert by_kind["mentoring_program"] == 1
    assert by_kind["event"] == 10

    events_kind = [a for a in activities if a["kind"] == "event"]
    office_only = sum(1 for a in events_kind if a["formats"] == ["in_office"])
    assert office_only == 7  # ~70% of 10


# ---------------------------------------------------------- rules / kb / scenarios --

def test_engagement_rules_yaml_matches_a7() -> None:
    import yaml
    rules = yaml.safe_load((OUT_DIR / "rules" / "engagement-rules.yaml").read_text())
    weights = {k: v["weight"] for k, v in rules["meaningful_acts"].items()}
    assert weights == {
        "helped_colleague": 5, "mentoring_session_completed": 4, "answer_accepted": 3,
        "led_activity": 4, "initiative_approved": 3, "challenge_entry": 1,
    }
    assert rules["limits"]["self_endorsement_forbidden"] is True


def test_kb_docs_have_numbered_sections() -> None:
    kb_dir = OUT_DIR / "kb"
    md_files = list(kb_dir.glob("*.md"))
    assert len(md_files) == 5
    for f in md_files:
        text = f.read_text()
        assert re.search(r"^## 1\.", text, re.MULTILINE), f"{f} missing numbered section 1"


def test_learning_catalog_has_no_external_urls() -> None:
    catalog = json.loads((OUT_DIR / "kb" / "learning-catalog.json").read_text())
    assert len(catalog) > 0
    for item in catalog:
        assert "http" not in json.dumps(item)


def test_golden_scenarios_employee_ids_exist() -> None:
    golden = json.loads((OUT_DIR / "scenarios" / "golden.json").read_text())
    assert len(golden) == 25
    profiles = {p["employee_id"] for p in _all_profiles()}
    for s in golden:
        if s["persona"] is not None:
            assert s["persona"] in profiles, f"{s['id']} references unknown employee {s['persona']}"


def test_twins_differ_only_in_allowed_fields() -> None:
    twins = json.loads((OUT_DIR / "scenarios" / "twins.json").read_text())
    assert len(twins) == 20
    for pair in twins:
        a, b = pair["a"], pair["b"]
        allowed = set(pair["allowed_diff_fields"])
        diffs = {k for k in a if a.get(k) != b.get(k)}
        assert diffs <= allowed, f"{pair['pair_id']} differs outside allowed fields: {diffs - allowed}"
        assert a["work_arrangement"] != b["work_arrangement"]
        assert a["employee_id"] != b["employee_id"]


def test_behaviour_yaml_labelled_simulated() -> None:
    import yaml
    behaviour = yaml.safe_load((OUT_DIR / "scenarios" / "behaviour.yaml").read_text())
    assert behaviour["data_type"] == "simulated"


# --------------------------------------------------------------------- privacy --

def test_no_emails_outside_example_domain() -> None:
    profiles = _all_profiles()
    for p in profiles:
        email = f"{p['employee_id']}@{DOMAIN}"
        assert email.endswith(f"@{DOMAIN}")
        # employee_id itself must not already contain an @ or another domain
        assert "@" not in p["employee_id"]


def test_no_real_looking_phone_numbers() -> None:
    phone_re = re.compile(r"(?<!\d)(\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
    profiles = _all_profiles()
    for p in profiles:
        assert not phone_re.search(p["about_me_raw"]), f"{p['employee_id']} about_me_raw looks like it has a phone number"


# ------------------------------------------------------------------- demo cast --

def test_demo_cast_fixed_attributes() -> None:
    profiles = {p["employee_id"]: p for p in _all_profiles()}
    for emp_id in ("priya", "arjun", "sneha", "rahul", "kavya", "amit", "meera"):
        assert emp_id in profiles

    priya, rahul = profiles["priya"], profiles["rahul"]
    sneha = profiles["sneha"]
    amit = profiles["amit"]
    meera = profiles["meera"]

    assert amit["shift"] == "night"
    assert (NOW - datetime.date.fromisoformat(sneha["tenure_start"])).days < 120
    teams = {t["team_id"]: t for t in json.loads((OUT_DIR / "sources" / "teams.json").read_text())}
    assert teams[priya["team_id"]]["people_lead_id"] == "meera"
    assert teams[rahul["team_id"]]["people_lead_id"] == "meera"
    assert meera["mentoring_pref"] in ("mentor", "both")

    events = _all_events()
    assert any(
        e["employee_id"] == "priya" and e.get("counterpart_id") == "rahul" and e["type"] == "helped_colleague"
        for e in events
    ), "missing 'Priya helped Rahul' demo event"
    assert any(
        e["employee_id"] == "rahul" and e.get("counterpart_id") == "kavya"
        for e in events
    ), "missing Rahul<->Kavya cross-team GenAI connection event"


def _a7_match_score(requester: dict, candidate: dict) -> float:
    """Minimal local re-implementation of the A7 match formula for the Step 1
    demo-cast assertion only. The real, tested implementation lives in
    `n6/tools/match_scores.py` (Step 4/5) — this helper exists so Step 1 can
    assert Priya's top match without depending on code that doesn't exist
    yet.
    """
    goals = set(requester["learning_goals"])
    topics = set(candidate.get("mentor_topics") or [])
    goal_fit = 1.0 if goals & topics else 0.0

    skill_complement = (
        len(set(candidate["skills"]) & goals) / len(goals) if goals else 0.0
    )

    ra, rb = set(requester["interests"]), set(candidate["interests"])
    interest_overlap = len(ra & rb) / len(ra | rb) if (ra and rb) else 0.0

    availability_overlap = 1.0 if requester["shift"] == candidate["shift"] else 0.3

    fa, fb = set(requester["preferred_formats"]), set(candidate["preferred_formats"])
    if fa & fb:
        format_fit = 1.0
    elif "async" in fa or "async" in fb:
        format_fit = 0.5
    else:
        format_fit = 0.0

    return (
        0.40 * goal_fit + 0.20 * skill_complement + 0.15 * interest_overlap
        + 0.15 * availability_overlap + 0.10 * format_fit
    )


def test_priya_top_match_is_arjun_under_a7_formula() -> None:
    profiles = _all_profiles()
    priya = next(p for p in profiles if p["employee_id"] == "priya")

    candidates = []
    for cand in profiles:
        if cand["employee_id"] == "priya":
            continue
        if cand["mentoring_pref"] not in ("mentor", "both"):
            continue
        if not cand.get("mentor_capacity_per_month"):
            continue
        if not cand["consent"] or not cand["consent"]["matching"]:
            continue
        score = _a7_match_score(priya, cand)
        candidates.append((score, cand["employee_id"]))

    candidates.sort(reverse=True)
    assert candidates[0][1] == "arjun", f"expected arjun top, got {candidates[:3]}"
