<!--
Build (from the repository root, Windows, Git Bash or PowerShell):
  python docs/build_report.py
It turns this file into docs/report-assignment-2-print.html (the figures in
docs/diagrams/ are inlined), prints it to docs/report-assignment-2.pdf with
headless Chrome, and refuses while any TODO-EVIDENCE marker is left.
-->

# Al-Rahmeh Association for Animals: Assignment 2 Report

**Split, ship and operate: three services, containers, CI/CD and Azure.**
Repository `github.com/salmansour17/alrahmeh-animals`, graded commit tagged `submission`.
**Live:** https://snsourieu2024ui.z1.web.core.windows.net

## 1. The problem, and what changed

Al-Rahmeh (جمعية الرحمة للرفق بالحيوان) is a small animal rescue founded in Madaba,
Jordan, in January 2018. Its old website had hard-coded impact numbers, a buried
donation flow, and "Adopt Now" buttons that led to Google Forms. Assignment 1
fixed all three in one Flask process with one SQLite file. Assignment 2 keeps
the use case and the features and changes how the system is built and run: one
service per feature domain, each with its own SQL Server database, built into
containers, tested and deployed by GitHub Actions, and run on Azure so that
nothing costs money while it is idle.

The work was planned as daily increments, one or two branches a day, each
merged by pull request (`CLAUDE.md`, schedule). The plan changed when the
evidence did: the third service (ADR-6), Alpine images (Section 4), and a fix
to the scanner found on Azure (Section 5).

![The Assignment 1 monolith next to the deployed three-service system, with the seam and the two calls across it](diagrams/architecture.svg)

*Figure 1. Before and after. The seam is where Assignment 1 put it (ADR-2): the
three domain packages never imported each other, so each became a service.*

## 2. Three services and the seam

The brief asks for two services. This project has three feature domains, so it
has three services, one per domain (ADR-6): **animals** (animals, adoption and
foster requests, photos, offline adoptions), **donations** (the ledger, Stripe,
impact figures) and **enquiries** (contact, volunteer and shop-order messages).
Each runs in its own container from its own `Dockerfile`, on Azure Container
Apps with 0 to 1 replica, as one gunicorn worker with four threads, so its
in-memory rate limits and cache are shared by every request
(`services/*/entrypoint.sh`).

The website is static files in the storage account's `$web` container. It
calls each service from the browser over HTTPS, and each service accepts
cross-origin requests from the website's origin only (`services/*/cors.py`).
The services' addresses are configuration: CD writes `config.js` from
Terraform's outputs, and the build's Content-Security-Policy is completed from
that file (`ui/scripts/finalize-csp.mjs`).

**What crosses the seam, server side.** Only donations calls another service,
and only animals (ADR-6), located by `ANIMALS_URL` with a 2-second deadline for
the whole call (`ANIMALS_TIMEOUT_S`, `system.yaml`):

- **The earmark check**, `GET /api/animals/{id}`: before a gift is tied to an
  animal. It is always asked fresh, because the answer is written into an
  append-only ledger. If animals cannot answer, a donor's checkout still goes
  ahead with the earmark marked unverified and re-checked when the payment
  arrives; a staff member recording a gift gets a clear 503 and tries again.
- **The batched names**, `GET /api/animals/names?ids=...`: one call per page of
  the staff ledger, never one per row, kept for 5 minutes
  (`donations/name_cache.py`). It is a label only and never used by the
  earmark check. If animals is down, the list still loads with
  "#12 (name unavailable)".

The homepage counters stay in the browser, which asks each service for its own
figure, so one service down blanks only its own counter.

**Partial failure.** With animals stopped, the homepage kept the donation
figures and showed a dash for the adoption counter, and the animal pages showed
"Could not reach the server" (`docs/evidence/partial-failure-*.jpg`, local
compose, 2026-11-18). On Azure, a staff gift earmarked for an animal whose
service was still scaled to zero was refused with the designed "try again"
message and no ledger row (`docs/evidence/2026-11-25-first-deploy/earmark-check-timeout-during-cold-start.png`).
Every service answers `GET /health` with 200 only when it can read and write
its own database, and logs one line per request.

![The homepage with the animals service stopped: the adoption counter shows a dash, the donation figures still load](evidence/partial-failure-animals-stopped-homepage-counters.jpg)

*Figure 3. Partial failure, local compose with animals stopped (2026-11-18): only
the animals counter is blank. The donation figures are test data.*

## 3. Data and migrations

Each service owns one Azure SQL serverless database and one login that reaches
nothing else (Figure 2). A reference across the seam is a plain id with no
foreign key: `donations.earmarked_animal_id` is checked over HTTP at write
time, and the animals service is the source of truth (ADR-7).

![Tables of the three databases, with the plain id across the seam](diagrams/databases.svg)

*Figure 2. One database per service, as the migrations define it.*

The schema is numbered SQL files in `services/<name>/migrations/`, applied on
start-up, before gunicorn, by a small runner (`migrate.py`): each file runs
once, in one transaction with its row in `schema_migrations`, under an
`sp_getapplock` lock, split into batches on `GO` lines, and a changed checksum
on an applied file stops the start. With at most one replica, two starts never
migrate at once.

**Migration 003 changed a table that held data, on Azure.** On 2026-11-26 the
donations database already held three gifts (345.000 JOD,
`docs/evidence/2026-11-26-before-migration-003/`). `003_ledger_reversals.sql`
added `kind` as `NOT NULL DEFAULT N'gift'`, so the existing rows became gifts
with no `UPDATE`, which the append-only trigger from `001` would have refused.
It also added `reverses_donation_id` and `reversal_reason`, a composite foreign
key from a reversal to `(id, kind)` of a gift, and a filtered unique index so a
gift is reversed at most once. The deploy of PR #56 logged it
([CD run 45900780857](https://github.com/salmansour17/alrahmeh-animals/actions/runs/45900780857)):

`Applied migration 003_ledger_reversals.sql to snsour-ieu2024-donations-db`

| On Azure | Before (2026-11-26) | After (2026-11-28) |
|---|---|---|
| Migrations on the donations database | 2 | 3 |
| Rows in `donations` | 3 gifts | the same 3, now `kind = gift`, plus 1 reversal |
| Total raised | 345.000 JOD | 90.000 JOD |

The reversal is how a mistake is corrected in an append-only ledger: a
compensating row that points at the gift and copies its amount, never an edit
(the saga idea, one service at a time). The 255.000 JOD gift recorded twice by
mistake was reversed from the live staff portal with a reason; both rows stay
visible (`docs/evidence/2026-11-27-migration-003/`). A bad migration is
recovered forward, with a new file, or by Azure SQL's point-in-time restore
(ADR-7).

## 4. Pipeline and deployment

![GitHub, Actions, GHCR and the Azure resources, with their names](diagrams/deployment.svg)

*Figure 4. Deployment. After a one-time bootstrap (`infra/bootstrap/`, README),
only the pipeline changes Azure.*

Every push and pull request runs five workflows (Figure 5). `main` is protected
by the ruleset `protect-main`: changes only through a pull request, and 17
required checks. On `main`, `cd.yml` calls the same five and deploys only if all
pass on that commit (`needs: [ci, contracts, terraform-check, security,
scanners]`). It pushes the images to GHCR tagged with the commit SHA, signs in
to Azure as the managed identity through OIDC (no password anywhere), applies
Terraform, creates any missing database, uploads the website, and fails unless
every `/health` answers 200 within five minutes. Secrets are GitHub secrets,
passed to the apps as Container Apps secrets. ADR-9 lists what each gate
checks and what is deliberately not tested.

![The five check workflows, the protected merge and the CD steps](diagrams/pipeline.svg)

*Figure 5. CI/CD and the security pipeline. Actions are pinned to commit SHAs,
every job asks for least privilege, and Dependabot proposes updates weekly.*

**Tests**, on 2026-11-29 at commit `5c235bb` (README, Tests): animals 339, donations 413 and enquiries 157
tests passed, each covering 100% of its domain package against the 70% gate; the scanners' own 312
(99%); the website's 42, after the staff portal changes (`abd9aa4`). A fresh clone of `main` (`5e99647`) started with one `docker compose up --build`
and gave the same numbers.
The cross-seam test runs the real donations app against a stand-in animals
service over real HTTP, including down, slow and nonsense answers (ADR-9).

**Pipeline evidence: one failed run and its fix.** A successful deploy:
[CD run 46180109289](https://github.com/salmansour17/alrahmeh-animals/actions/runs/46180109289)
(2026-11-28, 19:14 UTC). The failed one before it:
[CD run 46170175232](https://github.com/salmansour17/alrahmeh-animals/actions/runs/46170175232)
(2026-11-28, 17:22 UTC, the merge of PR #62). Its Trivy image scan found
`Total: 5 (HIGH: 5, CRITICAL: 0)` in every image: `libpam` (CVE-2025-6020) and
`libzstd1` (CVE-2026-124851), Debian packages of the pinned
`python:3.13.18-slim-bookworm` base. No Dockerfile had changed. Debian had
published fixes, so Trivy's database now counted them as fixable, and the gate
fails on fixable HIGH and CRITICAL. That tag had no newer build. The fix (commit
`cd87ba9`, PR #63) moved the three images to `python:3.13.18-alpine`, pinned by
digest, after checking that every requirement has a ready-built Alpine wheel:
0 HIGH or CRITICAL, fixable or not, and images of 157 to 190 MB instead of 307
to 341 MB (`docs/security/scan-results.md`). Lesson: a pinned image still ages,
and the scan that failed was doing its job.

One deliberate difference from the brief: the databases are serverless but not
on the free offer, which Azure refused this subscription in every allowed
region; they pause after 15 idle minutes (ADR-8, `cd.yml`).

## 5. Operating it

**Cold starts.** An idle app scales to zero and its database pauses, so the
first request can take close to a minute: one measured 51.6 s
(`docs/evidence/2026-11-28-dast-manual/retest-after-run2.txt`). The website
handles it in one place (`ui/src/net/`). A failure is classed as "waking" (no
answer, a 15-second attempt timeout, or a 502, 503 or 504 that is not our own
JSON error) or not; 401, 429 and 500 are never retried. Reads retry with
backoff (0.5 to 5 s, with jitter) for up to 90 seconds, through one wake loop
per service, while a banner says the site is waking up. A write is never
retried blindly: a timeout does not prove it failed, so the service is woken
through `/health` first and the write is sent once; an unknown outcome says
"We could not confirm that went through". The earmark 503 is tried up to 3
times in all, waiting what `Retry-After` says (at most 20 s). Nunito is now self-hosted, because the old path to it never resolved.
33 Vitest tests drive this code with a scripted network and a fake clock, so none waits in real time.

**Dynamic testing (DAST).** `security/dast.py` sends real requests: headers,
CORS, staff routes, rate limits, error pages, methods and odd input
(`docs/security/dast.md`). Locally it found one real bug: a null character in a
public form gave a 500, because the database driver cut the SQL text at it;
the services now refuse it with a 400. Against Azure it ran three times
(`docs/evidence/2026-11-28-dast-manual/`): run 1 found that a service had
scaled to zero mid-scan, a gap in the scanner, fixed to wake each service just
before its checks (PR #69); run 2 had three findings that did not reproduce when
re-tested by hand and are recorded as transient; run 3 was clean.

**Stripe, test mode on the deployed site.** Donations starts a Stripe Checkout
page and writes nothing; the ledger row is written only by the webhook, after
its `Stripe-Signature` is verified over the raw body, and a unique session id
makes a replayed webhook harmless. The keys are GitHub secrets, passed to the
app only when both are set. A test payment through the live site raised the
total from 90.000 to 99.997 JOD (`docs/evidence/2026-11-29-stripe-test-mode/`).
Stripe's own log shows a later test payment's webhook delivered to the
service on Azure and answered **200 OK** (`stripe-webhook-delivery-200.png`).
A reversal is a ledger entry and refunds nothing at Stripe.

## 6. Backend components, as built

| Component (backend slides) | In this system | Where |
|---|---|---|
| Gateway, reverse proxy, load balancer | Container Apps ingress: HTTPS, routing, health probes. Auth and rate limits in each service. A gateway container is out of scope (§1c). | `infra/container_apps.tf`, `security.py`, `hardening.py` |
| Firewall | SQL firewall: Azure services only; HTTPS-only ingress; CORS. No WAF (ADR-10). | `infra/database.tf` |
| Security headers | nosniff, a strict API CSP, Referrer-Policy, HSTS; `no-store` on staff answers | `hardening.py` |
| Compute | Containers, serverless, scale 0 to 1 | `services/*/Dockerfile` |
| Database | Relational, one per service, ACID | `migrations/` |
| Storage | Blob static website; Terraform state | storage account |
| Messaging | No broker (§1c). Stripe's webhook retries act as the queue; a compensating row, not a distributed transaction | ADR-6 |
| Caching | Cache-aside for animal names (TTL 5 min); HTTP caching of hashed assets; no Redis or CDN (ADR-10) | `name_cache.py`, `cd.yml` |
| Jobs | Migrations once at start; retry with backoff; weekly Trivy and Dependabot | `migrate.py`, `db.py`, `security.yml` |
| Health | `/health` reads and writes the database | `app.py` |

## 7. Known follow-ups, not fixed

- **Node 20 in Actions.** GitHub warns that nine pinned actions target Node 20
  and are forced onto Node 24 (checkout, setup-python, setup-node, azure/login,
  the three docker actions, upload-sarif, setup-terraform). The fix is to
  update the pins; Dependabot proposed most of them and its pull requests were
  closed until after submission.
- **A database error after connecting is a 500, not a 503.** The services
  retry while connecting, not a query that fails on an open connection, and the
  website treats a 500 as a plain failure, never "waking" (`ui/src/net/classify.js`).
- **Individual staff accounts** were deliberately not built (ADR-10).

## 8. AI disclosure

I acknowledge the use of **Claude Code (Anthropic's Claude Opus models)** to
plan the schedule and branches, propose and draft code, tests, infrastructure
files and documentation under a written brief (`CLAUDE.md`), review my
decisions against the assignment, and run and verify the system. The prompts
used include requests to build each branch against stated constraints, to list
conflicts with the brief before coding, to check my explanations against the
code, and to draft this report; each prompt is recorded in `AI_USAGE.md`. The
output was used as a draft that I reviewed, questioned and often changed: every
decision in `ADR.md` was mine, several AI recommendations were rejected or
reversed (logged in `AI_USAGE.md`), and the "in my own words" column of
`AI_USAGE.md` was written by me.
