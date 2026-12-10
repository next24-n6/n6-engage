# CLAUDE.md — condensed rules for n6-engage (NXT24 N6)

Full spec: `docs/N6_CLAUDE_CODE_BUILD_PROMPT.md`. Read it fully (Part A) plus
only the current step before each step. This file is the quick-reference;
the full prompt wins on any conflict.

## Protocol (every step)

1. Re-read this file, `BUILD_LOG.md`, and only the current step.
2. Write a 5-line-or-fewer plan: goal, files, tests.
3. Build only what the step asks. Log good-but-out-of-scope ideas under
   "Later" in `BUILD_LOG.md` — don't build them.
4. Test: run the step's tests, fix failures.
5. Update `BUILD_LOG.md` and `ARCHITECTURE_AS_BUILT.md`, then
   `git add -A && git commit -m "step N: <summary>"` (push if a remote exists).
6. Reply with the end-of-step report (template below), end with
   `✅ STEP N COMPLETE — waiting for your instruction.` and **STOP**. Never
   auto-start the next step.

**Stuck:** try ≤3 distinct fixes or 20 minutes, then STOP with the blocker and
2-3 options. Ask the human only for a missing credential, a permission denied
with no A5 substitute, or a choice that changes the demo story — otherwise use
the A5 default and log the decision.

## Process conventions (human-requested, added 2026-12-10)

- **Push-gate:** commit locally at the end of every step, but do **not**
  `git push` yet. Report (A11 template below) + one-line next-step preview,
  then STOP. Push only after the human explicitly approves (e.g. "pushed" /
  "go ahead and push" / approving the next step).
- **Dev audit log:** `docs/DEV_AUDIT_LOG.md` gets one line per meaningful
  action (not per keystroke) — file created/changed, command run, decision
  made. Format: `YYYY-MM-DD HH:MM step-N: one-line description`. This is a
  human-readable build log of *what the assistant did*, separate from the
  app's own `audit` DynamoDB table (A7), which logs runtime agent/approval
  events. Append, never rewrite history.
- **Issue files:** when a bug, CR or feature deviation comes up mid-build,
  create `docs/issues/<step>-<short-slug>.md` with: Problem, Root cause,
  Resolution, Files changed. One file per issue, never batched. Index them in
  `docs/issues/README.md` (one line each).
- **Tracker:** `BUILD_LOG.md`'s Status table carries a "What it delivers"
  note per step, filled in *before* starting that step (from the spec) and
  checked off against what was actually built in the report.

## Golden rules (never break)

1. **No real data.** Only Step 1 synthetic data. Fictional names, `@n6.example.com`.
   Label UI "Synthetic demo data"; KPIs "measured on synthetic data"; simulated
   outcomes labelled "simulated".
2. **Opt-in/privacy first.** No consent on record → stop before any AI runs.
   Pause matching, hide profile, opt out of public recognition, delete data —
   always available.
3. **Location-blind.** Location/office/city/work-arrangement are never inputs
   to matching, recognition or ranking. `fairness_attributes` table is
   restricted to deterministic fairness code only, aggregate k≥5, agents never see it.
4. **No surveillance metrics.** Never ingest login hours, time online, message
   counts, screen time, badge swipes, check-ins. Posting volume earns nothing.
5. **Human approval.** Nothing publishes without two approval records (helped
   colleague, then their people lead). No self-approval. AI never approves.
6. **Deterministic first.** Scores/maths/rules/consent/caps/parity are plain
   Python. The LLM explains; it never computes.
7. **Evidence or nothing.** Every claim cites a real source (evidence contract,
   A7). No evidence → `⚠ No evidence found`.
8. **Data labels.** `observed` (pipeline-only writes), `predicted` (tagged
   model/version/run_id), `simulated` (eval behaviour), `synthetic` (generated).
   Never mix or overwrite one with another.
9. **Never cache approvals/decisions.** Only cache explanations.
10. **Audit everything, append-only.**
11. **Fail safe.** "Delayed, we're on it" or "needs human", never a
    half-finished answer. "Data stale" when the quality gate failed.
12. **Secrets.** Never commit `.env`/passwords/tokens/keys. Never print them.
13. **Cost.** Haiku by default, Sonnet only for recognition drafts. Small
    `maxTokens`. No LLM loops over all employees unless the step says so.
14. **Hackathon rules.** Fresh code only. Team's GitHub account. No shared creds.

## Environment facts (see CAPABILITIES.md for full probe results)

- Region **us-west-2**, account `722763713623`. Workshop EC2 instance (SSM-managed),
  confirmed via `sts get-caller-identity` (instance-role session).
- nginx routes `/app/<port>/` (any port) and `/private-app/{8501,8502}/`.
  `WORKSHOP_URL=https://d3652kzlfnzzxo.cloudfront.net`. Port 8096 is ours.
- **Node 18 is the system default; use Node 20 via nvm for every npm/node
  command:** `export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 20`.
- **Blocked in this account** (confirmed, A5/N5 history — IAM-simulate alone
  shows allowed but SCPs block the real call): API Gateway, Lambda, CloudFront,
  CDK/CloudFormation role assumption, ECR push, EC2/ECS/ALB/App Runner
  creation, WAF, SES, ElastiCache, Glue DataBrew, Firehose, Verified
  Permissions, Budgets actions, CodePipeline. Athena query execution needs
  setup we're skipping (no result location) — use in-app audit queries instead.
- **Decided to use for real:** Bedrock (Haiku/Sonnet/Titan), AgentCore Runtime
  (direct code-zip deploy, PYTHON_3_12, arm64) + AgentCore Memory, Bedrock
  Guardrails, Bedrock KB on S3 Vectors, DynamoDB, S3, Cognito, IAM, SNS,
  Comprehend, CloudWatch/Logs/ADOT, SSM.
- **Hosting:** systemd service on this instance, served at `/app/8096/` behind
  the existing CloudFront+nginx. One FastAPI process serves `/api/*` and the
  built `frontend/dist/`.

## Tech stack and names

- Python 3.12, venv `~/.venvs/n6-engage`. Agents: Strands on AgentCore Runtime
  (`bedrock-agentcore` SDK), arm64 code-zip deploy; fallback = Bedrock Converse
  + hand-written tool loop if Strands bundling fails in 30 min.
- Models: Sonnet `us.anthropic.claude-sonnet-4-5-20250929-v1:0`, Haiku
  `us.anthropic.claude-haiku-4-5-20251001-v1:0`, embeddings
  `amazon.titan-embed-text-v2:0`. Price table in `n6/config.py`, labelled estimate.
- Frontend: React 18+Vite+TS, Tailwind v4 + shadcn/ui, react-router,
  `@tanstack/react-query`, `recharts`. Built to `frontend/dist/`.
- Backend: FastAPI/uvicorn, single process, serves `/api/*` + static frontend.
  Cognito ID-token verification as a FastAPI dependency; `n6/policy.py` for
  role checks.
- Names: prefix `n6-engage` (tables `n6-engage-<name>`, bucket
  `n6-engage-<account>-<region>`, runtime `n6_engage_agent`), tenant `dgs`,
  tag every resource `project=n6-engage`.
- Repo layout: see A6 in the full spec. Key dirs: `n6/` (shared package),
  `agents/engage/` (AgentCore entrypoint), `skills/<name>/`, `prompts/`,
  `pipeline/`, `data/`, `backend/`, `frontend/`, `infra/`, `scripts/`, `tests/`.

## Key contracts (A7 in full spec — don't drift)

- DynamoDB tables, keys and restrictions: see A7 table. `fairness_attributes`
  is agent-inaccessible; `audit` is agent PutItem-only; `feed` is written only
  by `n6/feed_service.py`; `events_observed` is written only by the pipeline.
- Evidence contract: `{claim, source_type, source_ref, value, data_type, badge}`.
- Agent output envelope: `{status, result, evidence[], removed[], versions{},
  run_id, cost{}}`.
- Match score formula, recognition rules, approval state machine: see A7 —
  implement exactly, tests enforce it (twin test, no-location test).

## Test commands

- `source ~/.venvs/n6-engage/bin/activate`
- `pytest -q -m "not aws"` — fast, mocked, run after every change.
- `pytest -q -m aws` — real AWS integration tests.
- Frontend: `cd frontend && npm run build` (Node 20 via nvm, see above).

## Decisions log (append here as steps make A5-default calls)

- Step 0: hosting = A (systemd on this instance); KB, Memory, SNS, Object
  Lock(deferred) = yes; Athena = no. See CAPABILITIES.md for full reasoning.
- Step 0: existing partial scaffold used `nicegui`/`app/` — replaced with the
  spec's React+FastAPI stack per explicit human confirmation (nothing of
  value was in the old scaffold: no git history, no generated data).
