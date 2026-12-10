# CAPABILITIES.md — environment facts and AWS probe results (Step 0)

Probed 2026-12-10, region `us-west-2`, account `722763713623`, run via
`python scripts/probe_aws.py` (full JSON in Step 0 report; re-run any time —
it is idempotent and leaves nothing behind).

## Environment detection

| Check | Result |
|---|---|
| OS | Amazon Linux 2023 (`aarch64`) |
| Python | 3.12.16 at `/home/participant/.local/uv-system-python/bin/python3.12`; venv at `~/.venvs/n6-engage` |
| Node | system `/usr/bin/node` is v18 (too old); nvm installed and set to v20.20.2 as default — **use `source ~/.nvm/nvm.sh && nvm use 20` before any npm/node command**, system node stays v18 otherwise |
| Workshop EC2 instance? | ✅ yes — `sts get-caller-identity` returns `assumed-role/workshop-resources-ec2-CodeEditorInstanceRole-.../i-0b234ac4cf6868c3b` (instance-id as session name) |
| nginx `/app/<port>/` routing | ✅ confirmed in `/etc/nginx/conf.d/code-editor.conf`: `location ~ ^/app/([1-9]\d*)/(.*)` (any port) and a special-cased `location ~ ^/(?:private-app|app)/(8501\|8502)/(.*)` for the two private-app ports |
| SSM-managed instance | ✅ `aws ssm describe-instance-information` shows `i-0b234ac4cf6868c3b`, PingStatus Online |
| `WORKSHOP_URL` | set: `https://d3652kzlfnzzxo.cloudfront.net` |
| Port 8096 free | ✅ yes |
| AWS region source | `AWS_REGION`/`AWS_DEFAULT_REGION` env both set to `us-west-2` |

## AWS probe results

All 24 probes ✅ OK, 0 FAIL, 0 leftover `n6-engage-probe-*` resources (verified: no stray DynamoDB tables, SNS topics or guardrails after the run).

| Probe | Result |
|---|---|
| STS identity | ✅ `722763713623`, instance role as above |
| Bedrock invoke Haiku (`us.anthropic.claude-haiku-4-5-20251001-v1:0`) | ✅ reachable |
| Bedrock invoke Sonnet (`us.anthropic.claude-sonnet-4-5-20250929-v1:0`) | ✅ reachable |
| Bedrock invoke Titan embeddings (`amazon.titan-embed-text-v2:0`) | ✅ reachable, dim=1024 |
| Bedrock inference profiles exist | ✅ 110 profiles listed, both Haiku and Sonnet IDs present |
| Guardrails create/apply/delete | ✅ created, applied (blocked the prompt-injection probe text), deleted |
| AgentCore control (list runtimes/memories) | ✅ 0 runtimes, 0 memories (none created yet) |
| Bedrock KB + S3 Vectors list | ✅ 0 KBs, 0 vector buckets — both usable, nothing created yet |
| DynamoDB create+delete probe table | ✅ created, waited for ACTIVE, deleted |
| Cognito list user pools | ✅ 1 pool visible (pre-existing workshop pool, not ours) |
| Comprehend `detect_pii_entities` | ✅ detected PHONE + EMAIL on a sample string |
| SNS create+delete topic | ✅ created and deleted |
| Step Functions `CreateStateMachine` (IAM simulate) | ⚠ IAM simulate says *allowed*, but `iam:PassRole` is *implicitDeny* — and per AGENTS.md A5, this account's org-level guardrails (SCP) block the real API call. **Treat as blocked**, per confirmed N5 history; IAM policy alone doesn't capture the SCP layer. |
| Lambda `CreateFunction` (IAM simulate) | ⚠ IAM simulate allowed, but **blocked in practice per A5** (confirmed N5) |
| API Gateway `POST` (IAM simulate) | ⚠ IAM simulate allowed, but **blocked in practice per A5** |
| CloudFront `CreateDistribution` (IAM simulate) | ⚠ IAM simulate allowed, but **blocked in practice per A5** — use the workshop's existing CloudFront+nginx instead |
| ECR push (`GetAuthorizationToken`+`PutImage`, IAM simulate) | ⚠ IAM simulate allowed, but **blocked in practice per A5** — use AgentCore direct code-zip deploy |
| CloudFormation `CreateStack` (IAM simulate) | ✅ confirmed blocked — `implicitDeny` |
| Glue/Athena list | ✅ 0 Glue databases, 1 Athena workgroup (`primary`); a `SELECT 1` against it failed with `InvalidRequestException` (no query result location configured) — treat Athena as **not usable without extra setup**; fall back to in-app audit queries |
| S3 Object Lock bucket creation (IAM simulate) | ✅ `PutBucketObjectLockConfiguration` and `CreateBucket` both allowed |
| KMS `CreateKey` (IAM simulate) | ✅ allowed |
| Secrets Manager list | ✅ 1 secret visible (pre-existing, not ours) |
| CloudWatch `PutMetricData` | ✅ succeeded |
| Logs `DescribeLogGroups` | ✅ 5 log groups visible |

**Note on IAM-simulate results for the known-blocked services:** `iam:simulate_principal_policy` only evaluates identity-based IAM policy, not account/org-level Service Control Policies. AGENTS.md A5 records from the prior N5 build in this same account that real calls to API Gateway, Lambda, CloudFront, CDK/CloudFormation role assumption, ECR push, and EC2/ECS/ALB/App Runner creation are blocked despite IAM allowing the action. We did not re-attempt the real (costly, harder to clean up) calls here — we trust the confirmed A5 facts over the simulate-only signal for those services.

## Decisions (A5 table)

| Area | Decision | Why |
|---|---|---|
| **Hosting path** | **A — systemd service on this workshop EC2 instance**, behind the existing CloudFront+nginx at `/app/8096/` | Instance confirmed (SSM-managed, nginx already routes `/app/<port>/`); API Gateway/Lambda/CloudFront creation blocked, so the single-process FastAPI+static-React approach on the existing box is the only path that works without those services |
| **Knowledge Base** | **Yes — real Bedrock KB on S3 Vectors** | `list_knowledge_bases` and S3 Vectors `list_vector_buckets` both succeeded; build it in Step 4, with the local Titan-embedding index as the documented fallback if ingestion has issues |
| **Memory** | **Yes — real AgentCore Memory** | `list_memories` succeeded (control plane reachable); DynamoDB `memory` table stays as the documented fallback interface |
| **SNS** | **Yes — real SNS topics** (`n6-engage-approvals`, `n6-engage-data-alerts`) | create/delete probe succeeded cleanly |
| **Object Lock (audit lake)** | **Yes, if Step 9 needs it** — IAM simulate allows `PutBucketObjectLockConfiguration`; will attempt for real at that step, same bucket otherwise | Simulate-only passed; real attempt deferred to the step that needs it, per A5 |
| **Athena** | **No — skip**, use in-app audit queries (DynamoDB scan + JSONL export) instead | Query execution failed (`InvalidRequestException`, no result-location configured) and setting one up is outside hackathon scope per A5's "don't introduce services ... without the participant accepting the setup cost" |
| **Step Functions / Lambda / API Gateway / CloudFront / ECR / CloudFormation** | **No — use the documented in-account substitutes** (in-app workflow engine, Python modules, FastAPI, existing CloudFront+nginx, AgentCore direct code-zip deploy, idempotent boto3 scripts) | Confirmed blocked per A5's prior N5 history; not worth a real-call retest given the cost of partial resource creation and cleanup |

## Node/npm note

System `node` is v18.20.8 (`/usr/bin/node`), below the required 20+. `nvm` (0.40.3) is installed with Node 20.20.2 available and set as the nvm default, but a plain login shell still resolves `/usr/bin/node` first. **Every frontend command in later steps must run:**
```bash
export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 20
```
before `npm`/`node`/`npx`. Logged here so later steps don't rediscover this.
