"""Smoke test for n6/config.py (Step 0)."""
from __future__ import annotations

import json

from n6 import config


def test_region_resolves_without_error() -> None:
    assert config.REGION == "us-west-2"


def test_names_use_project_prefix() -> None:
    assert config.table_name("profiles") == "n6-engage-profiles"
    assert config.PROJECT_PREFIX == "n6-engage"
    assert config.TENANT_ID == "dgs"


def test_demo_users_and_groups_match_a7() -> None:
    assert set(config.COGNITO_GROUPS) == {
        "employee", "people_lead", "hr_admin", "data_owner", "system",
    }
    assert "meera" in config.DEMO_USERS  # people_lead + employee
    assert config.DEMO_USER_DOMAIN == "n6.example.com"


def test_price_table_is_labelled_estimate() -> None:
    assert config.PRICE_TABLE_USD_PER_1M["estimate"] is True
    assert config.MODEL_HAIKU in config.PRICE_TABLE_USD_PER_1M
    assert config.MODEL_SONNET in config.PRICE_TABLE_USD_PER_1M


def test_save_outputs_merges_not_overwrites(tmp_path, monkeypatch) -> None:
    outputs_path = tmp_path / "outputs.json"
    monkeypatch.setattr(config, "OUTPUTS_PATH", outputs_path)

    config.save_outputs({"a": 1})
    config.save_outputs({"b": 2})

    data = json.loads(outputs_path.read_text())
    assert data == {"a": 1, "b": 2}


def test_load_outputs_returns_empty_dict_when_missing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "OUTPUTS_PATH", tmp_path / "does-not-exist.json")
    assert config.load_outputs() == {}
