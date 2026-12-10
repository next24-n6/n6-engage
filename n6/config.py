"""Shared names, ids and config for n6-engage. See docs/N6_CLAUDE_CODE_BUILD_PROMPT.md A6/A7."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

PROJECT_PREFIX = "n6-engage"
TENANT_ID = "dgs"

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUTS_PATH = REPO_ROOT / "infra" / "outputs.json"


def get_region() -> str:
    """Resolve region from AWS_REGION, AWS_DEFAULT_REGION, then `aws configure get region`.
    Never hardcode a region or ask the participant to pick one."""
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if region:
        return region
    try:
        result = subprocess.run(
            ["aws", "configure", "get", "region"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        region = result.stdout.strip()
        if region:
            return region
    except (subprocess.SubprocessError, OSError):
        pass
    raise RuntimeError(
        "Could not resolve AWS region from AWS_REGION, AWS_DEFAULT_REGION or "
        "`aws configure get region`. Set one of these before continuing."
    )


REGION = get_region()

# Bedrock model ids (confirmed against the Step 0 probe; see CAPABILITIES.md).
MODEL_HAIKU = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
MODEL_SONNET = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
MODEL_TITAN_EMBED = "amazon.titan-embed-text-v2:0"

# Estimated price table, $ per 1M tokens. Labelled an estimate — verify on the
# Bedrock pricing page before quoting real numbers in RESULTS.md.
PRICE_TABLE_USD_PER_1M = {
    "estimate": True,
    MODEL_HAIKU: {"input": 1.0, "output": 5.0},
    MODEL_SONNET: {"input": 3.0, "output": 15.0},
    MODEL_TITAN_EMBED: {"input": 0.02, "output": 0.0},
}

APP_PORT = 8096
APP_ROOT_PATH_ENV = "N6_ROOT_PATH"

RUNTIME_NAME = "n6_engage_agent"
MEMORY_NAME = "n6_engage_memory"
GUARDRAIL_NAME = f"{PROJECT_PREFIX}-guardrail"
BUCKET_NAME_TEMPLATE = f"{PROJECT_PREFIX}-{{account_id}}-{{region}}"


def table_name(name: str) -> str:
    return f"{PROJECT_PREFIX}-{name}"


COGNITO_GROUPS = ["employee", "people_lead", "hr_admin", "data_owner", "system"]
DEMO_USERS = [
    "priya", "arjun", "sneha", "rahul", "kavya", "amit",  # employee
    "meera",  # people_lead + employee
    "nisha",  # hr_admin
    "dev",    # data_owner
    "scheduler",  # system
]
DEMO_USER_DOMAIN = "n6.example.com"


def load_outputs() -> dict[str, Any]:
    if not OUTPUTS_PATH.exists():
        return {}
    return json.loads(OUTPUTS_PATH.read_text())


def save_outputs(updates: dict[str, Any]) -> dict[str, Any]:
    """Merge `updates` into infra/outputs.json. Never overwrites the whole file."""
    current = load_outputs()
    current.update(updates)
    OUTPUTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUTS_PATH.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    return current
