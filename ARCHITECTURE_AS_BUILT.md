# ARCHITECTURE_AS_BUILT.md

Status of every diagram component (`docs/new_architecture_v4.png`) and every
A5 substitution-table row. Every component ends in exactly one state: **Built**,
**Built with substitute** (name + reason), or **Production-only** (documented,
not built). Updated at the end of every step — never dropped silently.

## A5 substitution table — current state

| Diagram component | Default build | Status |
|---|---|---|
| React app on CloudFront+S3, Amplify | React SPA served by FastAPI on the workshop instance behind existing CloudFront | **Built with substitute** — scaffolded (Step 0): Vite+React+TS+Tailwind v4+shadcn/ui in `frontend/`, builds to `frontend/dist/`. Served by FastAPI, not yet wired (Step 2). |
| API Gateway + Lambda authorizer | FastAPI REST/JSON under `/api/*` + Cognito ID-token FastAPI dependency + AgentCore JWT authorizer | Not yet — `backend/` directory scaffolded (Step 0), no code yet (Step 2) |
| AWS WAF | Per-user rate limit + payload cap + normaliser input checks | Not yet (Step 5) |
| Lambda functions | Python modules in app/jobs/agent | Not yet |
| Step Functions | In-app workflow engine (`n6/workflow.py`) + DynamoDB `workflows`/`dlq` | Not yet (Step 6) |
| EventBridge Scheduler | In-process asyncio scheduler + "Run now" buttons | Not yet (Step 6) |
| SQS DLQ | `dlq` DynamoDB table + "Delayed, we're on it" | Not yet (Step 6) |
| AppSync live updates | React Query polling (5s) | Not yet (Step 2/7) |
| SES / Slack/Teams via Q | SNS email subscription + optional webhook | Not yet (Step 2 infra, Step 7 usage) |
| ElastiCache semantic cache | DynamoDB exact-match cache with TTL | Not yet (Step 5) |
| Glue DataBrew + Data Quality | Python pipeline + YAML quality rules | Not yet (Step 3) |
| Firehose → S3 Object Lock lake | Export job: audit → S3 JSONL | Not yet (Step 9) |
| Verified Permissions | `n6/policy.py` rules in code | Not yet (Step 2) |
| AgentCore Gateway (MCP tools) | In-process Strands tools + authorization wrapper | Not yet (Step 4) |
| Bedrock Knowledge Bases | KB on S3 Vectors | Not yet — **decided real** (Step 0 probe: `list_knowledge_bases` and S3 Vectors both reachable); built in Step 4 |
| AgentCore Memory | AgentCore Memory, one namespace/employee | Not yet — **decided real** (Step 0 probe: control plane `list_memories` reachable); built in Step 4 |
| Web search | Off unless API key set | Not yet (Step 4) |
| QuickSight AI Value dashboard | In-app dashboard page | Not yet (Step 9) |
| SageMaker training | Offline weight-proposal script + eval gate | Not yet (Step 9) |
| Bedrock Evaluations | Golden scenario harness (`scripts/evaluate.py`) | Not yet (Step 10) |
| CDK / CodePipeline | Idempotent boto3 scripts in `infra/` + git | **Built with substitute** — `scripts/probe_aws.py` is idempotent (Step 0); `infra/setup_infra.py` etc. not yet (Step 2) |
| ECR containers | AgentCore direct code-zip deploy | Not yet (Step 4) — confirmed ECR push blocked in this account, zip deploy is the only path |
| Entra ID SSO + MFA | Cognito user/password (MFA optional) | Not yet (Step 2) — confirmed Cognito reachable (1 pre-existing pool, not ours) |
| GuardDuty, Macie, Security Hub, Config, per-tenant KMS | Production-only | **Production-only** (documented) — confirmed these services are not available/not signed up in this account |

## Step 0 specifics

| Item | Status |
|---|---|
| Repo scaffold (A6 layout) | **Built** — all A6 directories created; `frontend/` is a working Vite+React+TS+Tailwind+shadcn build (`npm run build` passes); `backend/`, `n6/`, `agents/engage/`, `skills/*/`, `pipeline/`, `data/`, `infra/`, `scripts/`, `tests/`, `reports/` exist as directories, mostly empty pending their steps |
| `n6/config.py` | **Built** — region resolution, names/prefixes, model IDs, price table (labelled estimate), port 8096, `load_outputs()`/`save_outputs()` (merge-only) |
| `scripts/probe_aws.py` | **Built** — 24 probes, all idempotent (create+delete or list-only or IAM-simulate), 20s timeouts, prints ✅/❌/⚠ with reason; verified no leftover `n6-engage-probe-*` resources |
| `CAPABILITIES.md` | **Built** — environment detection + full probe results + A5 decisions |
| `CLAUDE.md`, `BUILD_LOG.md`, `ARCHITECTURE_AS_BUILT.md` | **Built** |
| `pytest.ini` (aws marker deselected by default) | **Built** (carried over from the pre-existing scaffold, verified correct) |
| `.gitignore` | **Built** — secrets, venv, caches, `frontend/node_modules`+`dist` |
| `tests/test_config.py` | **Built** — smoke test for `n6/config.py` |
| git init + first commit | **Built** (this step) |

## Step 1 specifics

| Item | Status |
|---|---|
| `data/generate.py --seed 24` (deterministic, no LLM) | **Built** — taxonomy (60 skills/30 interests), 12 teams/6 leads, 120 profiles, HRIS sources, 29 activities, 8 weeks of events (3473 rows), baseline recognition, rules/KB/learning-catalog, golden/twins/behaviour eval assets, hard-coded demo cast |
| True-contribution parity (±5% across arrangements, "by construction") | **Built** — `balance_true_contribution_parity()`; measured gap 3.2% |
| Baseline recognition bias (30-45% office-favouring gap) | **Built** — arrangement bias factor in `build_baseline_recognition`; measured gap 39.6% |
| `data/validate.py` (pydantic per source) | **Built** |
| `data/DATA_CARD.md` | **Built** |
| `tests/test_synthetic_data.py` | **Built** — 24/24 passing |

No AWS components in this step (pure local data generation).

## AWS resources actually created (persistent, not probe-cleaned)

- None yet. All Step 0 AWS calls were either read-only (list/describe/simulate)
  or create-then-delete probes, verified clean. Step 2 creates the first
  persistent resources (DynamoDB tables, S3 bucket, Cognito pool, IAM role).
