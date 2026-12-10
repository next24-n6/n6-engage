# BUILD_LOG.md

## Status and tracker (what each step delivers)

| Step | Title | Status | What it delivers |
|---|---|---|---|
| 0 | Workspace, rules file, AWS probe | ✅ done | Repo scaffold (A6), CLAUDE.md/BUILD_LOG.md/CAPABILITIES.md/ARCHITECTURE_AS_BUILT.md, `scripts/probe_aws.py` (24/24 OK), `n6/config.py`, venv, frontend builds. Pushed to `next24-n6/n6-engage` main. |
| 1 | Synthetic data | 🔄 in progress | `data/generate.py --seed 24` → `data/synthetic/`: 60-skill/30-interest taxonomy, 12 teams/6 leads, 120 fictional profiles (messy bios, consent mix, mentoring prefs, shifts), HRIS skills + restricted work-arrangement sources, 14+ activities, ~3500 participation events over 8 weeks (gaming actors, messy rows, stale week_08), baseline recognition with injected office bias, `engagement-rules.yaml`, 5 KB markdown docs + learning catalog, `golden.json`/`twins.json`/`behaviour.yaml` eval assets, hard-coded demo cast (Priya/Arjun/Rahul/Kavya/Amit/Sneha/Meera), `data/validate.py`, `DATA_CARD.md`. Tests: determinism, distribution counts, parity/bias bounds, demo-cast assertions. |
| 2 | AWS foundation + app shell + sign-in | ⬜ not started | `infra/setup_infra.py` (S3, all A7 DynamoDB tables, Cognito pool+groups+demo users, IAM agent role, SNS topics), `infra/teardown.py`, `n6/auth.py` + `n6/policy.py`, FastAPI `backend/main.py` + `routers/auth.py` serving the React shell with role-based nav and placeholder pages per persona. |
| 3 | Lane A: source data pipeline + quality gate | ⬜ not started | `pipeline/` (ingest → standardise → clean+mask → quality gate → curate), writes the only `observed` data, live-event ingestion path, data-owner pipeline page. |
| 4 | Agent platform (AgentCore+Strands+guardrails+tools+memory) | ⬜ not started | Guardrail, KB (or fallback index), Memory, skills, deterministic+data/knowledge/web tools behind an authorization wrapper, `agents/engage/main.py` (ping action), `infra/deploy_agent.py`, `n6/agent_client.py`. |
| 5 | Profile + matching slice, end to end | ⬜ not started | Normaliser, AI cache, `understand_profile`/`match`/`ask` actions, verify layer, Profile & Connections pages — Priya→Arjun demo beat working end to end against the deployed agent. |
| 6 | Participation slice + workflow engine | ⬜ not started | Activities, join/answer/session/challenge/propose-initiative actions, "For you this week", weekly digest, First-90-days quest, `n6/workflow.py` (Step Functions substitute) + asyncio scheduler. |
| 7 | Recognition + two-step approval | ⬜ not started | `recognition_cycle` workflow, Recognition Agent drafts, Pending-approvals UI, `n6/feed_service.py` (only writer of `feed`), full approval state machine tests. |
| 8 | Engagement view, fairness, side-by-side, replay | ⬜ not started | My-engagement page, `n6/fairness.py`, HR fairness view, side-by-side (Priya vs Arjun etc.), decision replay from `audit`. |
| 9 | Audit lake, reconciliation, AI value, learning loop | ⬜ not started | Audit export job, reconciliation job, AI-value/holdout comparison, cost ledger, ROI budget cap enforcement, weight-proposal learning loop with sign-off gate. |
| 10 | Observability, evaluation, failure drills | ⬜ not started | CloudWatch namespace/alarms/dashboard, ADOT spans, `scripts/evaluate.py` release gate, fault-injection drills, hardening (rate limits, escaping, secret scan). |
| 11 | Deploy, demo reset, deliverable docs | ⬜ not started | systemd deploy, `scripts/reset_demo.py`, `DEMO.md`/`RECOMMENDATION.md`/`RESULTS.md`/`ARCHITECTURE_AS_BUILT.md` final/`SCALABILITY.md`/`PITCH_OUTLINE.md`/`README.md`. |
| 12 | Stretch: agent-to-agent intros | ⬜ not started (only on explicit "do Step 12") | Personal agent template, A2A negotiation protocol, intro accept/decline flow. |

## Decisions

- **Hosting (A5):** Option A — systemd service on this workshop EC2 instance,
  served at `/app/8096/` behind the existing CloudFront+nginx. Confirmed this
  is the workshop instance (SSM-managed, instance-role STS identity, nginx
  already routes `/app/<port>/`).
- **KB:** real Bedrock KB on S3 Vectors (probe succeeded, nothing pre-existing
  to conflict with).
- **Memory:** real AgentCore Memory (control-plane list succeeded).
- **SNS:** real SNS topics for approvals/data-alerts (create/delete probe
  succeeded cleanly).
- **Object Lock:** deferred — IAM-simulate allows it; attempt for real only
  when Step 9 (audit lake) needs it.
- **Athena:** skip — query execution failed, no result-location configured,
  and setting one up isn't worth it for a DynamoDB-audit-source query layer.
  Use in-app audit queries / JSONL export instead.
- **Step Functions / Lambda / API Gateway / CloudFront / ECR / CloudFormation:**
  all confirmed blocked in this account per AGENTS.md A5 (prior N5 build
  history). IAM-simulate shows "allowed" for these (SCPs aren't visible to
  `simulate_principal_policy`) but we trust the confirmed history and did not
  re-attempt the real (harder-to-clean-up) calls.
- **Pre-existing scaffold:** found a partial `n6-engage/` directory using
  `nicegui` + `app/` instead of the spec's React+FastAPI. It was empty of real
  work (no git, no generated data, no CLAUDE.md/BUILD_LOG.md). Confirmed with
  the human: removed `app/`, rebuilt per A6 (React+Vite+TS+Tailwind+shadcn
  `frontend/`, FastAPI `backend/`). Kept the existing `n6/config.py` as-is —
  it already matched the A6/A7 contract (region resolution, price table,
  `load_outputs`/`save_outputs`).
- **Node version:** system node is v18; installed Node 20 via nvm and set as
  nvm default, but every frontend command in future steps must explicitly
  `source ~/.nvm/nvm.sh && nvm use 20` first since login shells still resolve
  `/usr/bin/node` (v18) ahead of it.

## Later (ideas seen but out of scope for their step — don't build yet)

- (none yet)

## Known issues

- Athena workgroup `primary` has no query result location configured; if a
  future step wants real Athena, that needs fixing first (or just skip, per
  the Athena decision above).
- `node` on PATH in a fresh shell is v18, not v20 — must `nvm use 20`
  explicitly in every shell that runs npm/vite/shadcn, or frontend installs
  /builds will silently fail peer-dependency or engine checks.
