# Zero-cost cloud deployment plan

Status: architecture plan only. No cloud account has been connected and no production deployment has been performed.

## Non-negotiable constraints
- Monthly infrastructure budget: INR 0.
- Do not enter a payment card or enable paid billing.
- Do not silently upgrade a service or assume free GPU access.
- Keep You-AI-Studio's existing local Windows installation working while cloud support is developed.
- Do not publish to YouTube until the owner completes OAuth setup and explicitly enables publishing.

## Selected architecture

### 1. Control plane: Cloudflare Workers Free + D1
Use a Cloudflare Worker for short API requests, dashboard data, project settings, job status, and scheduler decisions. Use D1 for small structured records: projects, schedules, jobs, run history, source references, and publishing state.

The Worker must not render video, run FFmpeg, download large media files, or hold long-running jobs. The current Workers Free limits include 100,000 requests/day and 10 ms CPU per invocation. D1 Free currently includes 5 million rows read/day, 100,000 rows written/day, and 5 GB total storage; requests stop when free limits are reached.

### 2. Dashboard: Cloudflare Pages / Workers Static Assets
Create a lightweight responsive web dashboard that works on mobile and desktop. It will call the Worker API. Keep the existing Streamlit app as the local desktop interface until the cloud dashboard reaches feature parity.

### 3. AI text: Cloudflare Workers AI Free allocation
Use an eligible small open model for topic classification, outline drafting, and short script tasks. The currently published free allocation is 10,000 Neurons/day. It is a limited allowance, not unlimited inference. The application must track quota failures and pause/retry on the next UTC day rather than request a paid upgrade.

### 4. Scheduled production worker: GitHub Actions
The repository is private and GitHub Free currently includes 2,000 Actions minutes/month for private repositories. Use a daily scheduled workflow as an ephemeral CPU worker for lightweight tasks and FFmpeg assembly. It must:
- process one queued job at a time;
- enforce a per-run time budget;
- checkpoint stage results;
- stop cleanly when the monthly budget is near exhaustion;
- never assume a GPU is available;
- never store OAuth tokens or secrets in the repository;
- avoid committing generated video files to Git.

A private-repository workflow is not an unlimited always-on server. At 2,000 minutes/month, the theoretical average is about 66 minutes/day before tests and other workflows. Actual video duration and complexity must be benchmarked.

### 5. Media and output
For the first zero-cost version, use source-linked, properly licensed still images and simple motion/graphics, then render with FFmpeg on the Actions runner. Do not promise generated AI motion video, unlimited length, or guaranteed daily output. Keep render quality and duration configurable to fit the free compute budget.

Do not depend on free Hugging Face Spaces as an always-on worker: current documentation says free static Spaces are available, while compute Spaces have plan requirements and free hardware sleeps. Do not depend on free Colab as a permanent server.

### 6. YouTube
Keep YouTube OAuth optional and disabled by default. After the owner configures Google OAuth credentials as repository secrets, the worker may upload only when an explicit publishing setting is enabled. Use YouTube's own scheduling options where supported. Never put client secrets or refresh tokens in source control or D1 plaintext.

## Cloud data model (initial)
- projects: id, title, format, language, target_duration, schedule_enabled, publish_enabled, created_at
- jobs: id, project_id, status, stage, attempts, scheduled_at, started_at, finished_at, error_summary
- sources: id, job_id, title, url, publisher, published_at, rights_note
- assets: id, job_id, kind, path_or_url, license_note, checksum
- runs: id, job_id, stage, status, started_at, finished_at, log_excerpt
- settings: key, value_json, updated_at

Never store large video binaries in D1.

## Deployment sequence
1. Add and test the Cloudflare Worker API and D1 schema.
2. Build the responsive dashboard and authentication/owner access controls.
3. Add a dry-run daily scheduler and queue; no rendering or publishing yet.
4. Add Workers AI for small text tasks with quota accounting.
5. Add a GitHub Actions CPU worker with strict runtime limits and checkpoints.
6. Add source licensing checks, narration, subtitles, and FFmpeg assembly.
7. Add secure YouTube OAuth and explicit publishing controls.
8. Benchmark multiple sample videos before enabling daily production.

## Manual steps the owner must complete
- Create a free Cloudflare account without adding a payment method.
- Create a Worker and D1 database on the Free plan.
- Authorize GitHub Actions through the existing GitHub account.
- Complete Google OAuth only if YouTube publishing is wanted.

No deployment can be activated until the owner authorizes the Cloudflare account connection and the required account resources exist.

## Known limitations
This plan can automate scheduling, job tracking, small text generation, and CPU-based video assembly within free quotas. It cannot provide an always-on GPU, unlimited video length, guaranteed daily AI-generated motion video, unlimited storage, or uninterrupted production. If free quotas are exhausted, jobs must pause rather than incur charges.
