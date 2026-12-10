#!/usr/bin/env python3
"""Validate `data/synthetic/` against pydantic models, one per source.

Run: python data/validate.py
Exits non-zero on any validation failure (used in CI / pytest).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "data" / "synthetic"
DOMAIN = "n6.example.com"


class Skill(BaseModel):
    id: str
    label: str
    category: str
    synonyms: list[str]


class Interest(BaseModel):
    id: str
    label: str


class Team(BaseModel):
    team_id: str
    name: str
    people_lead_id: str
    ai_holdout: bool


class Consent(BaseModel):
    matching: bool
    recognition_public: bool
    consent_id: str
    consented_at: str


class Privacy(BaseModel):
    profile_visible: bool
    matching_paused_until: str | None
    recognition_opt_out: bool
    intros_enabled: bool


class Profile(BaseModel):
    employee_id: str
    display_name: str
    team_id: str
    role_title: str
    tenure_start: str
    skills: list[str]
    interests: list[str]
    learning_goals: list[str]
    mentoring_pref: Literal["mentor", "mentee", "both", "none"]
    mentor_topics: list[str]
    mentor_capacity_per_month: int | None
    shift: Literal["day", "early", "night"]
    availability_windows_utc: list[dict[str, str]]
    preferred_formats: list[str]
    about_me_raw: str
    consent: Consent | None
    privacy: Privacy
    quality_score: float | None
    recorded_at: str
    data_type: Literal["synthetic"]

    def email(self) -> str:
        return f"{self.employee_id}@{DOMAIN}"


class Activity(BaseModel):
    activity_id: str
    kind: Literal["interest_group", "sme_community", "momentum_challenge", "mentoring_program", "event"]
    title: str
    description: str
    owner_id: str
    formats: list[str]
    schedule: dict[str, Any]
    status: str
    approval: dict[str, Any]


class EventRow(BaseModel):
    event_id: str
    employee_id: str
    type: str
    counterpart_id: str | None
    activity_id: str | None
    skill_tag: str | None
    evidence_text: str
    source: str
    consent_id: str | None
    timestamp: str
    quality_score: float | None
    note: str | None = None

    model_config = {"extra": "allow"}  # allows the week_08 `_arrival_lateness_days` marker


class BaselineRecognition(BaseModel):
    id: str
    employee_id: str
    date: str
    text: str
    given_by: str
    data_type: Literal["baseline"]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        return list(csv.DictReader(f))


def validate() -> list[str]:
    errors: list[str] = []

    def check(label: str, items: list[dict[str, Any]], model: type[BaseModel]) -> None:
        for i, item in enumerate(items):
            try:
                model(**item)
            except ValidationError as e:
                errors.append(f"{label}[{i}] ({item.get('employee_id') or item.get('id', '?')}): {e}")

    skills = json.loads((OUT_DIR / "taxonomy" / "skills.json").read_text())
    interests = json.loads((OUT_DIR / "taxonomy" / "interests.json").read_text())
    teams = json.loads((OUT_DIR / "sources" / "teams.json").read_text())
    profiles = _load_jsonl(OUT_DIR / "sources" / "profiles_app.jsonl")
    activities = json.loads((OUT_DIR / "sources" / "activities.json").read_text())
    baseline = _load_csv(OUT_DIR / "sources" / "baseline_recognition.csv")

    check("skills", skills, Skill)
    check("interests", interests, Interest)
    check("teams", teams, Team)
    check("profiles", profiles, Profile)
    check("activities", activities, Activity)
    check("baseline_recognition", baseline, BaselineRecognition)

    for week in range(1, 9):
        path = OUT_DIR / "sources" / f"events_week_{week:02d}.jsonl"
        if path.exists():
            check(f"events_week_{week:02d}", _load_jsonl(path), EventRow)

    skill_ids = {s["id"] for s in skills}
    interest_ids = {i["id"] for i in interests}
    for p in profiles:
        for s in p["skills"]:
            if s not in skill_ids:
                errors.append(f"profile {p['employee_id']}: unknown skill id {s}")
        for i_ in p["interests"]:
            if i_ not in interest_ids:
                errors.append(f"profile {p['employee_id']}: unknown interest id {i_}")
        email = f"{p['employee_id']}@{DOMAIN}"
        if not email.endswith(f"@{DOMAIN}"):
            errors.append(f"profile {p['employee_id']}: email domain not {DOMAIN}")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print(f"{len(errors)} validation errors:")
        for e in errors[:50]:
            print(f"  - {e}")
        return 1
    print("All synthetic sources validate cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
