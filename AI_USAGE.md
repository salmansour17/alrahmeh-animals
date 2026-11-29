# AI Usage Log

One row per meaningful interaction. Routine mechanics so shell syntax errors,
"what's next", and reformatting a command are not logged; only interactions that
changed a decision or produced code.

Standing architectural constraints referenced below live in `CLAUDE.md` in this
repository and predate the code they govern: Flask with the standard library's
`sqlite3` and no ORM, a repository layer as the only code permitted to touch
SQL, dependency injection at the composition root, no domain logic inside route
handlers, and design patterns applied only where they genuinely fit.

The final column of each row is written by me. Where an explanation runs longer
than a table cell holds legibly, it is kept in full in the numbered section of
the same number below the table.

| Date/commit | Tool | Prompt | Disposition | What changed & why (if modified) | In my own words, how this works |
|---|---|---|---|---|---|
| 2026-09-25 (planning, no commit) | Claude Code (Opus 5) | Asked for a commit and branching plan against the assignment's cadence requirements: 12+ commits over 6+ calendar days with no day exceeding 40%, every feature on its own branch merged by pull request. | Accepted | No code. Produced the 10-day schedule, the branch-per-feature layout, and the decision to keep each domain branch open across two days so nothing reaches `main` untested. | [Explanation 1](#explanation-1-why-domain-branches-stay-open-across-two-days) |
| 2026-09-25 (asked) / `3abfcc2` (committed 2026-09-28) | Claude Code (Opus 5) | Asked which frontend approach to take given that section 1a permits only one dependency manifest at the repo root, and React requires `package.json` alongside `requirements.txt`. | **Rejected** | The recommendation was Jinja2 templates with vanilla JavaScript, to stay inside the one-manifest rule. I rejected it and secured written approval for React instead. The mitigation I required: `package.json` at the repo root rather than in a subfolder, and the compiled bundle committed to `static/dist`, so Node is build-time only and a clone plus `pip install` plus `python app.py` still serves the whole app. | [Explanation 2](#explanation-2-why-committing-the-built-bundle-is-what-makes-react-work-here) |
| 2026-09-25 (asked) / `3abfcc2` (committed 2026-09-28) | Claude Code (Opus 5) | Asked for the project scaffold under the standing constraints in my brief: environment-driven configuration with no `.env` requirement, dependency injection at the composition root, and the domain packages laid out so neither imports the other. | Accepted | Produced `config.py`, `app.py`, `requirements.txt`, `pytest.ini`, `.coveragerc`, `.gitignore`, `README.md`. Verified before accepting: the server logs `Running on all addresses (0.0.0.0)`, honours `PORT` and `DATA_DIR`, and falls back to port 8000 on a malformed value rather than refusing to boot. | [Explanation 3](#explanation-3-how-the-configuration-layer-works) |
| 2026-09-25 (asked) / `3abfcc2` (committed 2026-09-28) | Claude Code (Opus 5) | Asked for ADR-1 recording the backend framework choice, with the alternatives I had actually weighed. | Accepted | Drafted the Flask-over-Django/FastAPI entry. I accepted the reasoning as written and did not rewrite it. | [Explanation 4](#explanation-4-what-flask-gives-me-over-a-bare-wsgi-application) |
| 2026-09-29 / `feat/admin-auth` (step 0 of 3) | Claude Code (Opus 5.5) | "STEP 0: land the uncommitted admin-auth work first (branch: feat/admin-auth) … Check require_admin: it reads ADMIN_PASSWORD at request time (not import time), fails closed with 503 when unset, returns 401 on a wrong or missing password, compares with hmac.compare_digest (constant time, not ==), never logs or echoes the password, and has no default value anywhere." Full prompt: [the prompt for 2026-09-29](#prompt-for-2026-09-29-verbatim). | Accepted (merged as PR #4) | No code changed: `security.py`, the `Config.admin_password` field, the `/api/meta/schema` wiring and `tests/test_security.py` were reviewed against my checklist and passed it (8/8 tests). Split into three commits on `feat/admin-auth`: guard, wiring and tests, docs. | [Explanation 5](#explanation-5-the-shared-admin-password) |
| 2026-09-29 / `chore/stripe-scope` (step 1 of 3) | Claude Code (Opus 5.5) | "My professor has now asked me to integrate Stripe as well, so I can show more SOLID and design-pattern work. This reverses a decision in CLAUDE.md. Before editing, tell me every place this conflicts with CLAUDE.md or assignment_1.md. … Then edit CLAUDE.md only (no Stripe code today)." Full prompt: [the prompt for 2026-09-29](#prompt-for-2026-09-29-verbatim). | Modified | Found conflicts I had not listed: the public checkout endpoint is a second `@require_admin` exception, not just the webhook; a new `donations` column would not reach an existing database because `CREATE TABLE IF NOT EXISTS` never alters a table; and Stripe may not onboard businesses based in Jordan. I accepted per-staff accounts as ADR-5 and "refuse to charge" instead of "refuse to start" on an `sk_live_` key. I rejected the proposed AI_USAGE rule and set my own: one separate `AI_USAGE.md` commit at the end of each session, after I write my column. No code; CLAUDE.md only. | [Explanation 6](#explanation-6-bringing-stripe-into-scope) |
| 2026-09-29 / `feat/animal-intake-adoption` (step 2 of 3) | Claude Code (Opus 5.5) | "STEP 2: feat/animal-intake-adoption … Before coding, show me this proposed transition table and let me confirm it … parametrize over ALL 16 (from, to) pairs, so every allowed transition succeeds and every rejected one raises … ADR-2 in ADR.md: how the domains stay independently modularizable." Full prompt: [the prompt for 2026-09-29](#prompt-for-2026-09-29-verbatim). | Modified | I confirmed the transition table as proposed. I chose to add a `status_changes` table (history written in the same transaction as the race-safe UPDATE), public GETs showing vaccinations only, and placement requests deferred to the frontend days. I rejected two of its first drafts on review against my own rules: f-strings building SELECT column lists in `repository.py` (constants, but my rule is no f-strings in SQL at all), and an `import sqlite3` in the repository that broke `db/connection.py`'s claim to be the only importer. Result: 76 tests, 100% coverage on `domains/animals`; boundary test shown failing on a planted import. | [Explanation 7](#explanation-7-the-animal-intake-and-adoption-domain) |
| 2026-09-30 / `feat/donation-impact-ledger` | Claude Code (Opus 5.5) | "This is the second feature domain and the data behind the homepage counters (audit fix #1: numbers computed from real data at request time, never hardcoded). … BEFORE WRITING ANY CODE: confirm these decisions with me … Checking earmarked animals: donations declares a one-method AnimalDirectory Protocol (exists(animal_id) -> bool). create_app adapts AnimalService to it with a small adapter at the composition root, inside neither domain package." Full prompt: [the prompt for 2026-09-30](#prompt-for-2026-09-30-verbatim). | Modified | Before coding it found that my amount regex `^\d{1,5}(\.\d{1,3})?$` accepts Arabic-Indic digits (`٢٥` parses as 25) and a trailing newline; I accepted the fix (`[0-9]` with `fullmatch`) and it proved the test catches the `\d` version. It also found the schema already has `received_at` (no schema change needed) but no `note` column (dropped), and that `earmarked_animal_id` has no foreign key by design (ADR-3). I chose all its recommendations: append-only triggers in SQLite, `/api/animals/stats` today, and "today" meaning Amman (fixed UTC+3), now injected into both services. Result: 160 tests, 100% coverage on both domains, the boundary test green in both directions, ADR-4 written. | The donations domain declares a one-method Protocol, `AnimalDirectory.exists(animal_id) -> bool`, and depends only on that. In `create_app`, `AnimalDirectoryAdapter` wraps `AnimalService`: `exists` calls `AnimalService.get` and returns False when a "not found" error is raised. That is the Adapter pattern, and the only place that knows both domains; in tests a small fake with a fixed set of IDs replaces it. Money is stored as integer fils because floats can't represent most decimal amounts exactly (0.1 + 0.2 gives 0.30000000000000004) and the errors build up across the ledger's SUM. It arrives as the string `amount_jod` because a JSON number would already be a float before my code saw it; the text is checked against a strict pattern, converted with `Decimal` and multiplied by 1,000. Full explanation: [Explanation 8](#explanation-8-the-donation-and-impact-ledger). |
| 2026-10-01 / `feat/stripe-donations`, `feat/react-frontend` | Claude Code (Opus 5.5) | "SECRETS RULE, which overrides everything else today: never ask me to paste a key, never print, echo, log or write any value of STRIPE_SECRET_KEY or STRIPE_WEBHOOK_SECRET. … If JOD is NOT accepted, STOP. We decide together, because a second currency would break the fils-only SUM in the ledger. … PATTERN HONESTY TABLE … I must only claim what's really there." Full prompt: [the prompt for 2026-10-01](#prompt-for-2026-10-01-verbatim). | Modified | The JOD test failed: my Stripe test account cannot charge JOD at all, which overturned decisions 3 and 9 (JOD currency, 10-fils step). On its recommendation I chose to charge USD at the Central Bank of Jordan's fixed peg (709 fils per dollar), converted inside the Stripe adapter, with what Stripe actually charged kept in a new `stripe_payments` table as the audit trail; the ledger stays in fils. My own CLI test showed Stripe's real minimum is EUR 0.50 (the account settles in EUR), so `MIN_CHECKOUT_FILS` stays at 0.500 JOD as a margin. Gaps A and B as it recommended: a gift for a vanished animal is recorded as given with a warning; a charge that can't be expressed in fils is logged for staff and not recorded. It reordered my commits because the adapter imports the service's types (the consumer owns the interface), moved the fake gateway into the tests, also hid `admin_password` from `Config`'s repr, and switched off Stripe Adaptive Pricing after seeing it enabled in the live event. Live run: real test payment recorded once as 25.503 JOD for USD 35.97; a real resend of the same event answered 200 and added no row; forged signature 400; no keys and a dummy live key both 503 with no key material in the logs. 232 tests, 100% coverage. ADR-5 written; one sentence of ADR-4 corrected. Frontend (branch pushed, merges Oct 2): Vite + React at the repo root building into static/dist, Flask serving it with a fallback so React Router URLs reload while unknown /api paths stay JSON 404s. I rejected its first plain styling and asked for a warm, friendly design with animal photos; it built the restyle but flagged that no photos exist in the system, and I chose a staff photo-upload endpoint for Oct 2 (drawn species portraits until then) and a self-hosted Nunito font instead of Google Fonts (which would send visitors' IPs to Google). | `POST /api/donations/checkout` validates the request and asks `StripeGateway` for a payment page; nothing is written until Stripe sends a signed `checkout.session.completed` event to `/api/donations/stripe/webhook`. The signature is an HMAC-SHA256 of the timestamp and the exact body bytes under the shared `whsec_` secret, which is why the raw bytes are read before any JSON parsing. A replay can't count twice: `session_id` is UNIQUE, the payment insert uses `ON CONFLICT DO NOTHING`, and `_AlreadyRecorded` rolls back the donation row in the same transaction. The ledger records the verified `amount_total` because that is money that really moved; 25.500 JOD became $35.97 and came back as 25.503 JOD at the 709-fils peg. `StripeGateway` is the Adapter and the `PaymentGateway` Protocol lives in `service.py` (Dependency Inversion). Full explanation: [Explanation 9](#explanation-9-stripe-card-donations-and-the-start-of-the-react-frontend). |
| 2026-10-02 / `feat/placement-requests`, `feat/animal-photos`, `feat/react-frontend` | Claude Code (Opus 5.5) | "PART 1: feat/placement-requests (audit fix #3, a MUST) … Approving ADOPTION: available \| fostering → pending, using the existing check_transition. Never bypass it. … Gaps I want you to raise with me, not decide silently … PRIORITY if time runs short … Part 2, photo upload: CUT FIRST." Full prompt: [the prompt for 2026-10-02](#prompt-for-2026-10-02-verbatim). | Accepted | No code yet. Checked the eight decisions and gaps C–F against CLAUDE.md, the ADRs and the schema; `placement_requests` already matches, so no schema change for Part 1. | Submitting a request never changes the animal's status by itself. Only a staff decision can do that. Every change one decision causes is made in a single function, `decide()` in `domains/animals/repository.py`. Everything runs inside `unit_of_work()`. If either guarded UPDATE matches no row, a `_Conflict` error is raised and every change is rolled back. Full explanation: [Explanation 10](#explanation-10-adoption-and-foster-requests-and-photos). |
| 2026-10-03 / `feat/react-frontend` | Claude Code (Opus 5.5) | "no we need more things in the actual website. i all the information the origional website to actually be here this version of the website needs to be better not less than the origional … the staff portal needs a way to add it and also access the forms of the people that applied to volunteer and stuff." (2 October, evening; today's session continues that plan) | Accepted | Reviewed the original alrahmehforanimals.org (all pages except News) and listed what the rebuild lacked: About/story, volunteering, contact, the gift shop and where donations go. I chose a stored contact and volunteer form (a third domain), staff-entered offline adoptions instead of a typed-in historical number, and a staff portal, reversing my earlier no-staff-pages decision. | Every request from the portal carries the password in an `Authorization: Basic` header. The server's `require_admin` compares it against `ADMIN_PASSWORD` on every request, so there is no separate "logged in" state to steal or forge. Full explanation: [Explanation 11](#explanation-11-the-old-sites-content-enquiries-and-the-staff-portal). |
| 2026-11-17 (planning, no commit) | Claude Code (Opus 5.5) | "i need to continue this project according to these instructions … 1. split the application in multiple applications based on the domains 2. dockerize the separate applications 3. docker compose 4. build app ci/cd pipelines in azure 5. have a cd pipeline deployment strategy with terraform and stuff. now can u build me the general plan of how i should work these 6 days keeping in mind that i want to fix the staff portal to have separate accounts for each staff person and fix the UI and the messaging and volunteer forms" | Modified | No code. A six-day plan from Nov 17 to Nov 22, one or two branches per day. It flagged that CLAUDE.md still forbade Docker, workflows and Terraform, that photos on local disk would be lost when a Container App scales to zero, and that cache, load balancing and firewall have to be built inside the brief's resource allowance. I kept per-staff accounts and the UI work in the plan, ranked last if time runs short because the brief doesn't require them. | The brief asks for a migration that changes a table that already holds data, and that only means something if real rows are already there. If that migration went out with the first deploy, it would run against empty tables. Adding columns, NOT NULL defaults, CHECKs and keys always works on an empty table, so it would prove nothing. So the plan put it in order: the first deploy creates the schema (001, 002) and real donations get recorded; later the ledger change (planned for Nov 20, shipped as 003 on Nov 26) reaches Azure. migrate.py then applies it at start-up to a ledger that already has gifts. That shows the existing rows are upgraded in place (every old row gets kind = 'gift'), nothing is lost, and the append-only trigger still holds. That is the evidence the brief wants, and it only exists if the data came first. |
| 2026-11-17 / PR #25 `chore/a2-groundwork` | Claude Code (Opus 5.5) | "Yes, rewrite it" (CLAUDE.md for Assignment 2) | Accepted | CLAUDE.md rewritten: the Assignment 1 rules it reverses (single process, SQLite, root manifests, shared admin password, no Docker), the Azure resource list, Terraform with one visible piece per concern and no one-command deploy tools, the secrets-leak rule, and the new schedule. | The pipeline's managed identity gets Contributor on the resource group and nothing more. That causes two problems. First, a role scoped to a resource group can only act inside a group that already exists. Creating the group is a subscription-level action, so the identity can't make the group its own permission lives on (a chicken-and-egg problem). Second, Contributor explicitly excludes Microsoft.Authorization/roleAssignments/write. Only Owner or User Access Administrator can grant roles, so the identity can't give itself or anyone else more rights, which is exactly what least privilege is meant to stop. The bootstrap is a short set of scripts a person runs once with their own Owner account. 01 registers the providers and creates the resource group. 02 creates the storage account, the static website and the private tfstate container. 03 creates the managed identity, gives it Contributor on the group and adds the OIDC trust for main. 04 sets the GitHub variables and secrets. 05 gives the professors Reader. After that, Terraform only reads the group and storage account as data sources and manages everything inside them. That fits the CLAUDE.md rule of one visible piece per concern and no one-command deploy tools. |
| 2026-11-17 / PR #25 `chore/a2-groundwork` | Claude Code (Opus 5.5) | "yes start ADR-6 show me the draft before", then "its fine make it three since i have 3 feature domains" | Modified | The first draft put enquiries inside the animals service to fit the brief's two containers, and used a new server-side impact call as the flow across services. I changed it to three services, one per domain. Reading `home.jsx` showed the browser already fetches each counter, so the impact call was dropped and the existing earmark check (`AnimalDirectory`) became the server-side flow. ADR-6 written. | Both callers raise the same AnimalsUnavailable from _check_earmark, but DonationService decides what that means for each caller, because the cost of failing is different. Checkout and the Stripe webhook involve a real donor and real money. Refusing a checkout because the animals service is down would lose the donation. With the webhook, Stripe has already taken the money, so the payment is a fact that has to be recorded. So the donation is accepted with its earmark marked unverified, and staff can check it later. A staff donation is someone entering a record by hand in the portal. They can simply try again in a minute. Writing an unchecked earmark into an append-only ledger would mean a reversal row to fix it if it turned out wrong. So staff get a 503 and a clear 'try again'. The rule follows the caller: degrade gracefully for the public and the money, fail loudly for internal data entry. ADR-6 writes this down so the difference is a decision and not an accident. |
| 2026-11-17 / PR #25 `chore/a2-groundwork` | Claude Code (Opus 5.5) | "what else from these domains could communicate that we can add to demonstrate more how the code can make services share info", then "okay add #1" | Modified | It warned that the brief says many cross-service calls suggest a misplaced seam, and offered two candidates: animal names on the staff donation list, and a revoked-token list. I chose the first only. ADR-6 and CLAUDE.md now describe a batched, cached name lookup and the rule that calls only go from donations to animals. | One call per page avoids the N+1 problem. A staff donation page can hold up to 200 rows, and many are earmarked to an animal. Asking for each name separately would mean up to 200 HTTP round trips between services. Each one could hit a cold start or a new TLS connection, and the brief warns that many cross-service calls suggest a misplaced seam. So the animals service answers GET /api/animals/names?ids=1,3,5 with one query, and the donations service asks once per page. The cache only holds display labels. A name that is a few minutes old is harmless, because nothing is decided on it and the ledger stores the animal id, not the name. The earmark check is an integrity decision: may this donation be tied to this animal right now? A cached answer could accept an earmark to an animal that has since been removed, or reject a new one. That wrong fact would then sit in an append-only ledger. So the check uses its own uncached client (HttpAnimalDirectory), and the cache (CachedAnimalNames) is a separate object it can't reach. |
| 2026-11-17 (no commit) | Claude Code (Opus 5.5) | "what about the stripe?" | Accepted | No code. Stripe stays in the donations service unchanged; on Azure the webhook gets a public URL registered once in the Stripe dashboard, the keys become Container Apps secrets, and CI never talks to Stripe. It noted that Stripe retries a failed webhook for days, so a webhook that reaches a sleeping container is safe as long as a database error answers with an error rather than 200. | Stripe treats any answer other than 2xx, including a timeout, as a failed delivery, and keeps retrying with growing gaps for up to about three days in live mode. When a webhook arrives while the container is scaled to zero, the Container Apps ingress starts a replica and passes the request on. The databases are serverless and pause after 15 idle minutes (they're not on the free offer, which Azure refused for this subscription; see cd.yml and the ADR-8 amendment). If the database is still resuming and the insert fails, the handler must answer with an error (500 or 503), not 200. Stripe then retries later, when the container and database are awake, and the donation gets recorded. The only way to lose it would be to answer 200 without having saved it. That is why the rule is 'a database error answers with an error'. Nothing in CI or Azure has to queue webhooks, because Stripe's retry is the queue. Handling the event must also be idempotent (keyed on the Stripe session or event), so a retry after a slow but successful attempt doesn't record the gift twice. |
| 2026-11-17 (no commit) | Claude Code (Opus 5.5) built-in browser | "access my blackboard and look for it pls in the software developement and devops course" | Accepted | Searched the course's Assignments, Exercises, Contents and Announcements and the content search for `system.schema.json`; it is not posted. Confirmed the deadline (Nov 22, 23:59) and the comprehension check date (Nov 25). The schema will be written from the brief's sample. | system.yaml is the machine-readable description of the system: the prefix and student, a single top-level public_url (the website's address), each service with its port and the environment variables it reads, and the calls between services with timeout_s and on_failure. system.schema.json is a JSON Schema that says what a valid file looks like. It sets required fields and types, name patterns, https:// for public_url, PORT and DATABASE_URL required for each service, timeout_s at most 30, and a maximum number of services. The CI step loads the YAML and validates it with jsonschema, and any violation fails the job. It is worth a pipeline step because the file is a contract that is graded and read by tools. Mistakes in it are silent: YAML can parse a typo or an unquoted comma into something unintended. The first run of the check caught exactly that, commas YAML read as extra keys. The check costs seconds, needs no credentials, and finds drift before a deploy instead of at the comprehension check. Since the schema wasn't posted on Nov 17, it was first written from the brief's sample (later replaced with the course's file, see Q61). |
| 2026-11-17 / `feat/split-services` | Claude Code (Opus 5.5) | "done, start the split services" | Accepted | Moved each domain into `services/<name>/` with its own `app.py`, `config.py`, `db.py`, `schema.sql`, `security.py`, `requirements.txt`, tests and coverage config; deleted the root-level monolith files. Added `donations/animals_client.py` (`HttpAnimalDirectory`, urllib with a timeout) in place of the in-process `AnimalDirectoryAdapter`, and the ADR-6 failure rules in `DonationService` (`AnimalsUnavailable`: 503 for staff, unverified for checkout and webhook). Moved `frontend/` and its manifest to `ui/`; `public/config.js` holds the service addresses and `api.js` routes each path to its service. Stopped committing the build. Tests: animals 205, donations 195, enquiries 41, all passing, 100% domain coverage each. Smoke test with the animals service stopped: staff earmark 503 after 4.2 s (two address attempts on Windows `localhost`), everything else 200/201. | In Python's urllib, HTTPError is a subclass of URLError. An except clause catches its own class and every subclass, and clauses are tried from top to bottom. So except HTTPError has to come first to handle 'the server answered with an error status' separately from 'we couldn't reach the server' (URLError, timeouts, connection errors). For a missing animal, the animals service is up and answers 404. That is a real answer: the animal doesn't exist, so the earmark is invalid and the donation should be refused with a client error. If the order were swapped, except URLError would catch the 404 first and treat it as 'animals service unreachable', raising AnimalsUnavailable. A staff member would get a misleading 503 'try again later' that never goes away. Worse, a checkout or webhook would be accepted with an 'unverified' earmark pointing at an animal that doesn't exist, which is bad data in an append-only ledger. |
| 2026-11-18 (planning, no commit) | Claude Code (Opus 5.5) | "its day 2 now, just got feedback for assignment 1 lets aim for higher this time alsom give me a list of the details we need to get done today so i can give u a prompt for the ai usage log" (with the Assignment 1 feedback pasted) | Accepted | No code. Mapped each Assignment 1 deduction to an Assignment 2 change: one AI_USAGE row per interaction and the last day logged before the `submission` tag; a correction mechanism for the ledger as the data-changing migration on Nov 20; product goals instead of restated requirements in the report. Listed today's work as numbered steps for my prompt. | An append-only ledger is a record of what happened, and the donations table enforces it: 001 has an INSTEAD OF UPDATE, DELETE trigger that throws, so an UPDATE isn't even possible. That is deliberate. An UPDATE overwrites history. After it, nobody can see what was originally recorded, when it was corrected, or why. Totals already reported (for example, the impact figures on the home page) would no longer reconcile with any record. A compensating row works like accounting. The original gift stays. A new row with kind = 'reversal' points at it (reverses_donation_id), copies its amount, currency, purpose and earmark, and carries a reversal_reason and its own timestamp. The reversal counts as a minus, so the net impact is gift minus reversal, which cancels the mistaken gift and keeps the figures correct. Both the mistake and the correction stay auditable, and the trigger never has to be weakened. This became the Nov 20 data-changing migration (003_ledger_reversals.sql), which met the brief's requirement and fixed an Assignment 1 deduction. |
| 2026-11-18 (no commit) | Claude Code (Opus 5.5) | "is this good for the ai usage" (my draft prompt for the day), then "Don't commit; give me the commands per step, 2, ok add 3, ok add 4 ok add 5678 ok add" | Modified | It reviewed my draft prompt before I sent it. I added what it pointed out was missing: who runs git, the integrity-at-the-seam and recovery-plan parts of ADR-7 that the brief requires, splitting yesterday's AI_USAGE row, how compose builds the website, the setup guide's path, the README, and the test database variable. | ADR-7 is the decision to move from SQLite to SQL Server with one database per service. Besides the choice itself, section 6 requires two things the first draft of the prompt didn't ask for. The first is integrity at the seam. Once each service has its own database, there can be no foreign key or shared transaction between a donation and the animal it is earmarked for. The ADR has to say how consistency is kept anyway: the earmark is checked over HTTP at write time, it is marked unverified when the check can't run, and the animals service is the source of truth. The second is a recovery plan: what happens when data is lost or a migration goes wrong. That covers the restore and backup options for Azure SQL, re-running migrations safely, rebuilding from Terraform, and the fact that Stripe can resend webhooks. The AI's review also caught other gaps in the prompt: who runs git, splitting the AI_USAGE row, how compose builds the website, the setup guide path, the README, and the test database variable. |
| 2026-11-18 / `feat/sqlserver-migrations` | Claude Code (Opus 5.5) | The day's prompt, steps 1 to 9 (SQL Server, migration runner, `001_init.sql`, repositories, tests). Full prompt: [the prompt for 2026-11-18](#prompt-for-2026-11-18-verbatim). | Modified | It said up front that steps 2 to 5 and 7 cannot pass tests on their own, so it grouped them into one commit per service; I accepted. `db.py` connects through `DATABASE_URL` with pymssql and retries only 40613, 40501, 40197, 20002, 20003 and 20009 (waits of 1, 2, 4, 8, 15, 15, 15 s); `migrate.py` applies numbered files once each, in a transaction with a SHA-256 checksum and an `sp_getapplock` lock, with `GO` lines splitting batches. `001_init.sql` per service, with an `INSTEAD OF UPDATE, DELETE` trigger that throws. Unasked but explained: migrations and sample animals moved out of `create_app` into start-up steps so gunicorn workers cannot race; ids are BIGINT. Tests on a throwaway SQL Server database per run: animals 230, donations 221, enquiries 65, 100% each. | migrate.py applies each numbered file once. Doing that safely needs the change and the record of the change to commit together or not at all. SQL Server DDL is transactional, so the migration's batches (split on GO lines) and the INSERT INTO schema_migrations (file name plus SHA-256 checksum) run in one transaction. If the container crashes or the database drops mid-way, everything rolls back and the next start simply tries again. With two transactions, a crash between them leaves a mismatch. If the migration committed but the record didn't, the next start runs it again: it fails on 'object already exists', or applies a data change twice, and the container never starts. If the record committed but the migration didn't, the schema is permanently missing a change the database claims to have. The checksum also catches someone editing a file that was already applied. The sp_getapplock lock stops two replicas or gunicorn workers from migrating at the same time. |
| 2026-11-18 / `feat/sqlserver-migrations` | Claude Code (Opus 5.5) | "done, commits pushed, start round 2" (step 6, photos) | Accepted | Migration `002_animal_photos.sql` adds `animal_photos` (`VARBINARY(MAX)`, one row per animal, version counter in the photo URL); `SqlPhotoStore` replaces `FileSystemPhotoStore`; the animal list reads all photo versions in one query instead of one connection per animal; `DATA_DIR` is gone. It found that pymssql sends Python `bytes` as text and passes a `bytearray` instead. API contract unchanged. Animals 230 tests, 100%. | Files on disk are on the same machine. Checking a photo's version is a local file check that takes microseconds, so doing it 30 times for 30 animals costs nothing. With the database on Azure, every 'ask' is a network round trip. In this code, each one also opened its own connection, which means a TLS login from the Container App in Germany to the database in Spain. That costs hundreds of milliseconds up to seconds; Q39 measured about 3.4 s for four such units of work. A list page would pay that once per animal (the N+1 problem) and take many seconds or time out. The fix reads every animal's photo version in one query, so the whole list costs one round trip no matter how many animals there are. Photos moved into the database at all because a Container App's local disk is wiped when it scales to zero. |
| 2026-11-18 / `feat/sqlserver-migrations` | Claude Code (Opus 5.5) | "Committed, go on" (steps 8 and 9) | Accepted | `cors.py` in each service: only `CORS_ORIGINS` origins, no wildcard, preflight answered with 204 and Content-Type and Authorization allowed, other origins 403, `Vary: Origin`, no credentials. 13 CORS tests per service. ADR-7 written; ADR-1 and ADR-3 set to `Superseded by [7]`. It noted that ADR-3's decisions still hold (ADR-7 carries them over) and that ADR-4 is now out of date too. Tests: animals 243, donations 234, enquiries 78, 100% each. | In code, CORS behaves the same everywhere: in the pytest suite (13 CORS tests per service), in docker compose on a laptop, and on Azure. The allowed origins come from CORS_ORIGINS, which system.yaml lists, and the behaviour is reviewed in the repo like any other code. It is exact: no wildcard, preflight answered with 204 and Content-Type and Authorization allowed, other origins refused with 403, Vary: Origin so caches don't mix answers, no credentials. A Container Apps setting would exist only on Azure. It couldn't be tested locally or in CI, and the local and Azure behaviour could drift apart. A refused origin still gets an answer because CORS is not access control on the server. It is the browser deciding whether the page's JavaScript may read the response. The server answers (403, without an Access-Control-Allow-Origin header), and the browser blocks the script from using it. Tools like curl ignore CORS entirely, so the real protection for staff routes remains the password. Answering clearly also makes a misconfiguration fast and visible instead of a hanging request. |
| 2026-11-18 / `feat/sqlserver-migrations` | Claude Code (Opus 5.5) | "check that all went right then go on" | Modified | It checked `git log` and found my photos and CORS commits had not happened, only ADR-7 had. Because both changes touched the animals `app.py` and `config.py`, it took the CORS lines out of those two files, ran the photos-only tests (230 passed), and gave me commands that commit photos, copy the CORS versions back, then commit CORS. Verified afterwards: two separate commits, each with only its own files. | git log --oneline -1 prints the newest commit on the branch as one line: its short hash and its message. If a commit didn't happen, for example because nothing was staged, a hook refused it, an earlier command in a chain failed, or it was run in the wrong folder, the top line is still the previous commit. Here that was the ADR-7 commit, not the expected photos message. A one-second look right after each commit shows the mismatch while the working tree still holds only that change, so it is easy to fix. Here the check came late. The photos and CORS changes had piled up uncommitted, both touching the animals app.py and config.py. The AI then had to take the CORS lines out of those files, test photos alone (230 passed), commit photos, put the CORS versions back and commit CORS. Checking after every commit would have avoided all of that. |
| 2026-11-18 / `feat/containers` | Claude Code (Opus 5.5) | The day's prompt, steps 10 to 12 (Dockerfiles, compose, clean start, partial-failure screenshot). Full prompt: [the prompt for 2026-11-18](#prompt-for-2026-11-18-verbatim). | Accepted | Three Dockerfiles, an `entrypoint.sh` per service, `.dockerignore`, `.gitattributes` (LF for shell scripts), `db/init.sql`, `ui/nginx.conf` and `docker-compose.yml`; README updated. Verified from `docker compose down -v`: all services healthy, migrations 001 and 002 applied, a second start applied nothing, `animals_app` refused on the donations database, `init.sql` ran twice cleanly, the earmark check worked across containers. With animals stopped, the site showed "Could not reach the server" on the animal pages and a dash for the adoption counter while donation figures stayed live; two screenshots in `docs/evidence/`. Found, not fixed: the staff 503 took 3.9 s instead of 2 s, because the timeout does not cover the name lookup of a stopped container. | On Windows, Git often runs with core.autocrlf=true and turns LF line endings into CRLF when it checks files out. Dockerfiles COPY the working-tree file, so entrypoint.sh would land in the Linux image with a hidden \r at the end of every line. sh then reads 'set -e\r' and 'exec gunicorn ...\r', and the container stops at once. You'd see errors like "set: illegal option -", "$'\r': command not found", "gunicorn\r: not found", or with a shebang "/bin/sh^M: bad interpreter". The line *.sh text eol=lf in .gitattributes tells Git to always check shell scripts out with LF, whatever the machine's settings. The image is then the same whether it is built on Windows, macOS or the Linux CI runner. It lives in the repo, so it protects every collaborator, unlike a personal Git setting. |
| 2026-11-18 / `feat/containers` `services/animals/Dockerfile` | Claude Code (Opus 5.5) | Step 10 of the day's prompt | Accepted | The animals image: pinned `python:3.13.9-slim-bookworm`, dependencies installed in their own layer, code copied file by file (including `sample_animals.py`), user `app` (uid 10001), `ENTRYPOINT ["sh", "entrypoint.sh"]`. | Docker builds an image in layers, one per instruction, and reuses a cached layer as long as that instruction and everything before it are unchanged. requirements.txt rarely changes, and the code changes all the time. Copying only requirements.txt and running pip install first makes the dependency layer depend on that one file. After a code change, Docker reuses the installed packages from cache and only redoes the cheap COPY of the code. That saves downloading and installing Flask, gunicorn, pymssql, Pillow and the rest on every rebuild, which is minutes locally and on every CI run. If the code were copied first, any one-line edit would invalidate the install layer and reinstall everything. The same reasoning later moved ARG GIT_SHA below the install (Q28). A build argument that changes on every commit would otherwise invalidate the dependency layer each time. |
| 2026-11-18 / `feat/containers` `services/donations/Dockerfile` | Claude Code (Opus 5.5) | Step 10 of the day's prompt | Accepted | The donations image: same structure as animals, copying `donations/` and no sample data. Its `entrypoint.sh` runs `python migrate.py`, then `exec gunicorn`. | With exec, the shell replaces itself with gunicorn, so gunicorn becomes PID 1 in the container. When Docker or Container Apps stops the container, it sends SIGTERM to PID 1. Without exec, sh stays PID 1 and gunicorn is only its child. sh doesn't forward the signal to its children, and as PID 1 it doesn't even die from SIGTERM by default. gunicorn never hears the request to stop, so it can't do its graceful shutdown: finishing requests in progress, then closing workers and database connections. The platform waits out its grace period (10 s in Docker, about 30 s in Container Apps) and then sends SIGKILL. Stops become slow, and requests in progress are cut off. That matters with scale to zero, because Container Apps stops replicas often. The migrate.py line before it is fine as a normal command. It finishes first, and only the long-running server needs to be PID 1. |
| 2026-11-18 / `feat/containers` `services/enquiries/Dockerfile` | Claude Code (Opus 5.5) | Step 10 of the day's prompt | Accepted | The enquiries image: same structure, copying `enquiries/`. | Inside a container, root is uid 0, and unless user namespaces are in use, that is the same uid 0 as root on the host kernel. If a flaw in the app let an attacker run code (a command injection, an unsafe deserialiser, a path traversal that writes files), the code would run with the app's rights. As root it could overwrite the application code and libraries in the image, install tools with the package manager, read and change every file, including anything mounted in, and try a kernel or runtime exploit to escape to the host, where root makes the damage far worse. Running as an ordinary user with uid 10001 (created with useradd, or adduser on Alpine since Q71) limits the attacker to what that user may do. They can't write to system folders or replace the code, and an escape lands as an unprivileged uid. It doesn't fix the flaw, but it limits the damage, and a Conftest rule (Q34) fails the build if the last USER is root. |
| 2026-11-18 / `feat/containers` `docker-compose.yml` | Claude Code (Opus 5.5) | Step 11 of the day's prompt | Accepted | `sqlserver` with a healthcheck and a data volume; one-off `db-init` running `db/init.sql`; the three services waiting on `db-init` with `condition: service_completed_successfully`; one-off `ui-build` (stock `node:22.12.0-alpine`) writing the build and `config.js` into a volume; `web` (stock `nginx:1.27.3-alpine`) serving it with `ui/nginx.conf`. Every password is `${VAR:?message}` from the shell. | Compose substitutes $VAR and ${VAR} itself, from the shell or a .env file, when it reads docker-compose.yml, before any container exists. With a single $MSSQL_SA_PASSWORD in the healthcheck, compose would try to fill it in on the host. If the host shell doesn't have that variable (it's meant to exist inside the container), it becomes an empty string with only a warning. The healthcheck would run sqlcmd with an empty password and fail forever, so sqlserver would never be healthy and db-init and the services would never start. If the host does have it, the real password would be written literally into the container's configuration, visible in docker inspect. $$ is compose's escape for a literal $. The command keeps $MSSQL_SA_PASSWORD as text, and the shell inside the container expands it from the container's own environment when the check runs. The ${VAR:?message} form elsewhere is deliberately compose's: it stops startup with a message if a password isn't set. |
| 2026-11-19 / `feat/ci` `.github/workflows/ci.yml` | Claude Code (Opus 5.5) | Step 2 of the day's prompt ([the prompt for 2026-11-19](#prompt-for-2026-11-19-verbatim)) | Accepted | CI on every push to a branch other than main, on every pull request, and when CD calls it. One test job per service (a matrix) with a SQL Server 2022-CU28 service container that must pass its healthcheck first; each installs, runs `ruff check .`, and runs the tests with `--cov-fail-under=70`. A build job builds the three images without pushing (`provenance: false`, `GIT_SHA` build argument). `permissions: contents: read`, pip cached per service. The throwaway SQL Server's password is a CI-only value in a one-value matrix entry, because a service container cannot read workflow `env`. Checked with actionlint; the lint fixes it needs are in the same branch (ruff 0.14.5, 120 columns, first-party imports grouped). | pytest-cov measures which lines of the domain package the tests ran. With --cov-fail-under=70, if the total is below 70% at the end of the run, pytest exits non-zero even when every test passed. A failing test or a ruff check error does the same. GitHub Actions marks a step failed when its command exits non-zero, and that fails the job. That's enough to stop a deploy because of how the workflows are wired. cd.yml calls ci.yml as a reusable workflow, and the images job lists it in needs:. On Nov 19 that was needs: [ci, contracts, terraform-check]; it's now five, needs: [ci, contracts, terraform-check, security, scanners] (cd.yml line 83). A job with needs runs only if all the jobs it needs succeeded. Otherwise it is skipped, along with the deploy job that needs images. So no image is pushed, terraform apply never runs, and Azure keeps the last good version. The project is actually at 100% domain coverage, so 70 is the brief's floor, not the real level. |
| 2026-11-19 / `feat/health-and-contract` `.github/workflows/contracts.yml` | Claude Code (Opus 5.5) | Step 6 of the day's prompt ([the prompt for 2026-11-19](#prompt-for-2026-11-19-verbatim)) | Modified | My prompt asked for the contract checks as a CI job; it put them in a workflow of their own so `ci.yml`, already on the first branch, would not be edited again, and cd.yml calls both. The job installs jsonschema 4.25.1, openapi-spec-validator 0.7.2 and pyyaml 6.0.3 for itself only and runs `contracts/check_contracts.py`: `system.yaml` against `system.schema.json`, each `openapi.yaml` against the OpenAPI 3 specification, the donations-to-animals call against both sides, and the environment variables each service reads against `system.yaml`. Its first run caught unquoted commas in `system.yaml` that YAML was reading as extra keys. Checked that it fails on a renamed endpoint and on an unlisted variable. | jsonschema and openapi-spec-validator are used only by contracts/check_contracts.py in CI, so they aren't in any service's requirements.txt. requirements.txt is what goes into each service's image (plus its test tools). Adding them there would make every production image bigger, add code that could be attacked, and give Trivy, our own SCA and Dependabot more packages to flag and update, all for code the service never runs. pyyaml is the exception: pyyaml==6.0.3 is in all three requirements.txt files, marked 'Reads openapi.yaml in tests/test_openapi.py; not used by the service itself', because each service's own tests parse its OpenAPI file. The contracts job still installs all three with exact versions for itself, the same pyyaml 6.0.3, so the check doesn't depend on any one service's environment and stays reproducible. It also explains why the contracts got their own workflow (contracts.yml): ci.yml didn't need editing again, and cd.yml simply calls both. |
| 2026-11-19 / `feat/terraform-cd` `infra/main.tf` | Claude Code (Opus 5.5) | Step 7 of the day's prompt ([the prompt for 2026-11-19](#prompt-for-2026-11-19-verbatim)) | Modified | The `terraform` block (Terraform 1.13+, azurerm pinned `~> 4.50` and locked at 4.81.0 in `.terraform.lock.hcl`), the `azurerm` state backend in the website storage account's `tfstate` container, the provider block, and read-only data sources for the resource group and storage account the bootstrap creates. My prompt said "no provider blocks"; it explained the provider refuses to run without one (`features {}` is required), so the block exists only to sign in with OIDC and to register nothing. | By default the azurerm provider tries to register a list of Azure resource providers (Microsoft.App, Microsoft.Sql, Microsoft.Storage and so on) on the subscription the first time it runs, so that later creates don't fail. Registering a provider is a subscription-level action (Microsoft.<Namespace>/register/action at subscription scope). The pipeline's managed identity only has Contributor on the resource group, so Azure would refuse with a 403 AuthorizationFailed and plan or apply would stop before creating anything. resource_provider_registrations = "none" (azurerm 4.x's replacement for skip_provider_registration) tells the provider not to try. Registration then happens once in the bootstrap (01-providers-and-group.sh), run by a person with subscription rights. The prompt said 'no provider blocks', but the provider won't run without one (features {} is required). So the block exists only for this setting and for OIDC sign-in, not to configure resources. |
| 2026-11-19 / `feat/terraform-cd` `infra/variables.tf` | Claude Code (Opus 5.5) | Step 7 of the day's prompt | Accepted | Every value that differs per deployment is a variable: prefix, the two regions, registry, an image tag per service, and the secrets (SQL admin password, the three database passwords, the staff password, the optional Stripe values), each marked `sensitive`. The pipeline sets them as `TF_VAR_*` environment variables. | Marking a variable sensitive makes Terraform hide its value in plan and apply output, showing (sensitive value) instead. Anything derived from it, like the connection strings built from the passwords, is also treated as sensitive, and an output that uses it must be marked sensitive too or Terraform errors. That keeps the SQL admin password out of the GitHub Actions log, which anyone with read access to the repository can see. It does not encrypt anything. The value is stored in plain text in the state file, here in the private tfstate container, so access to that container is the real protection. It's also in the TF_VAR_sql_admin_password environment variable on the runner (GitHub masks it in logs because it comes from a secret). terraform output -json or a provider that logs requests can still show it. And it's only as safe as wherever it's passed, such as the Container Apps secrets. |
| 2026-11-19 / `feat/terraform-cd` `infra/database.tf` | Claude Code (Opus 5.5) | Step 7 of the day's prompt | Modified | The SQL server (TLS 1.2 minimum, public access with a firewall), the "allow Azure services" firewall rule, and each service's connection string built from its own user and password. The databases are not here: the provider documentation has no argument for the free offer, so, as I had decided in advance, cd.yml creates them with `az sql db create --use-free-limit true`. | For Azure SQL, a firewall rule from 0.0.0.0 to 0.0.0.0 is a special value, not an IP range. It is the switch 'Allow Azure services and resources to access this server'. It lets in connections that come from inside Azure's own network, such as the Container Apps' outbound traffic, whose addresses aren't fixed on the Consumption plan. It doesn't mean 'every IPv4 address'. A connection from an ordinary internet address still matches no rule and is refused. The honest limit is that it allows any Azure resource, including other customers' resources, not just ours. So the firewall isn't the only barrier: every connection still has to log in with SQL authentication as that service's own user with its own password, over TLS 1.2 at minimum, and each user can only reach its own database. A Conftest policy (Q34) makes sure this is the only firewall rule. |
| 2026-11-19 / `feat/terraform-cd` `infra/container_apps.tf` | Claude Code (Opus 5.5) | Step 7 of the day's prompt | Accepted | The Container Apps environment (no Log Analytics workspace; logs are streamed) and the three apps from one resource with `for_each` over what differs per service. Each: Single revision mode, HTTPS-only external ingress on 8000, `min_replicas = 0`, `max_replicas = 1`, an explicit HTTP scale rule, 0.25 vCPU and 0.5 GiB, secrets in `secret` blocks referenced by `secret_name`, a startup probe that allows 5 minutes and a readiness probe on `/health`, and deliberately no liveness probe. Donations finds animals at its predictable address, name plus the environment's domain. | A liveness probe tells the platform: if this fails, the container is broken, so restart it. /health checks the database. The databases are serverless (not on the free offer, which Azure refused for this subscription). They pause after 15 idle minutes and take a while to resume. During that time /health fails even though the container is fine. A liveness probe would restart the container. The restarted container would run migrations and cold-start again, find the database still waking, fail again and be restarted again. That is a restart loop that never settles and, if anything, delays recovery, because a restart can't fix a database that's waking up. A readiness probe on /health only takes the replica out of traffic until it passes and never restarts it, which is the right reaction to 'my dependency isn't ready'. The startup probe allows 5 minutes for the first start, including migrations. A real hang is still bounded by gunicorn's own worker timeout. |
| 2026-11-19 / `feat/terraform-cd` `infra/outputs.tf` | Claude Code (Opus 5.5) | Step 7 of the day's prompt | Accepted | Outputs the pipeline reads after `apply`: each service's HTTPS address (for `config.js` and the health check), the website's address, the storage account, the SQL server and the database names (for the step that creates them). | ingress[0].fqdn is the public host name Azure gives a Container App when it is created: the app's name plus the environment's default domain, something like name.<generated-word-and-hash>.<region>.azurecontainerapps.io. The generated part is chosen by Azure when the Container Apps environment is created. Terraform doesn't decide it, and it shows as 'known after apply' in the plan. Only after the first apply is it stored in state, and outputs.tf exposes it as service_urls. That's why the pipeline reads the outputs after apply instead of hard-coding addresses. It writes config.js with them (so the website knows where each service is) and polls each /health. The donations service finds animals the same way inside Terraform: the app's name plus the environment's domain attribute, so its address is predictable once the environment exists. |
| 2026-11-19 / `feat/terraform-cd` `.github/workflows/terraform.yml` | Claude Code (Opus 5.5) | Step 7 of the day's prompt | Accepted | `terraform fmt -check -diff`, then `terraform init -backend=false`, then `terraform validate`, with Terraform 1.13.4, on every push and pull request; cd.yml calls it too. Needs no credentials. Locally, both checks were run in the `hashicorp/terraform:1.13.4` image and passed. | A normal terraform init sets up the backend, here the azurerm backend in the storage account's tfstate container. That needs Azure credentials to reach the state and take its lock. -backend=false skips backend setup entirely, but init still downloads the providers (checked against .terraform.lock.hcl) and modules. With those, terraform validate can check syntax, types, references between resources and arguments against each provider's schema, all offline. fmt -check -diff only reads the files. So the job needs no secrets and can safely run on every push and pull request, even from a branch that may not use the Azure identity (see Q58). What it skips is everything involving the real Azure: reading or locking state, making a plan, and checking whether resources exist or whether values (names, SKUs, regions) are accepted by Azure. Those problems only show up at the real apply in cd.yml. |
| 2026-11-19 / `feat/terraform-cd` `.github/workflows/cd.yml` | Claude Code (Opus 5.5) | Step 8 of the day's prompt ([the prompt for 2026-11-19](#prompt-for-2026-11-19-verbatim)) | Accepted | Runs only on pushes to main, one deploy at a time (`concurrency`, never cancelled halfway), `permissions: {}` with each job asking for its own. CI, Contracts and Terraform run first; images are pushed to GHCR tagged with the commit SHA (`provenance: false`, `GIT_SHA` build argument); then one deploy job signs in with OIDC, runs `terraform apply`, creates any missing database on the free offer with `az`, builds the website with a `config.js` from Terraform's outputs, uploads it to `$web` (assets cached a year, `index.html` and `config.js` no-cache), and polls `/health` on every service for up to five minutes. Every secret and variable it needs is listed at the top and in `docs/deployment.md`. Not run: nothing touches Azure until the bootstrap exists. I caught one thing in review: a quoting fix had turned `'$web'` into `"$web"`, which the shell would read as an empty variable; it is now `"\$web"`. | cd.yml runs on pushes to main, but the jobs are chained. The images job declares needs:, and the deploy job in turn needs images. When the row was written (Nov 19) that was needs: [ci, contracts, terraform-check]. It's now five: needs: [ci, contracts, terraform-check, security, scanners] (cd.yml line 83). In GitHub Actions, a job with needs runs only if every job it needs succeeded, unless it uses an if: always()-style condition, which these don't. If the tests fail, the called ci workflow fails. images is then skipped, so nothing is built or pushed to GHCR with that commit's SHA. deploy is skipped too, so there is no OIDC sign-in, no terraform apply and no website upload. The run shows red, and Azure keeps running the last good images. The line that makes this true is the needs: line on the images job. Together with 'one deploy at a time, never cancelled halfway', a broken commit on main can't reach Azure, even though it is on main. |
| 2026-11-19 / `feat/ci`, `feat/health-and-contract`, `feat/terraform-cd` | Claude Code (Opus 5.5) | The day's prompt: CI, then health and contract, then Terraform and CD, nothing against Azure. Full prompt: [the prompt for 2026-11-19](#prompt-for-2026-11-19-verbatim). | Modified | Three stacked branches, eight commits, kept separate with a snapshot of the changed files at each commit point. Deviations it told me about: the contract checks became their own workflow, `terraform.yml` was added so CI checks Terraform, and the provider block exists because azurerm requires one. Found and fixed while verifying, not asked for: `/health` took 14.8 s with the database stopped (Docker's name lookup for a stopped container), now about 4.6 s with a 5-second deadline and a 3-second login timeout; and `ARG GIT_SHA` moved below the dependency install so a new commit does not reinstall every package. The animals call's deadline fix took the real Docker case from 3.9 s to 2.01 s. Tests on SQL Server: animals 255, donations 250, enquiries 90, 100% each; ruff, actionlint, `terraform fmt`/`validate` and the contract checks all pass. Not run: anything against Azure. | urlopen(timeout=2) isn't a total deadline. It's a socket timeout that applies to each blocking step (connecting, each read) on its own. It doesn't cover the host name lookup (getaddrinfo) at all. In Docker, looking up a stopped container's name took seconds before failing. On Windows, localhost resolves to two addresses (IPv6 first, then IPv4), and each attempt got its own 2 s. So the 'two-second' call took 3.9 to 4.2 s, and /health with the database stopped took 14.8 s. The fix runs the request in a worker thread from a ThreadPoolExecutor and waits with future.result(timeout=...). The caller gets control back at the deadline no matter where the request is stuck, gets a TimeoutError, and turns it into AnimalsUnavailable (2.01 s in the real Docker case). Python can't kill a thread, so the worker keeps going until urlopen gives up on its own (the socket timeout or the lookup failing), and its late result is thrown away. That's acceptable because it is bounded, but it holds a pool thread until then. |
| 2026-11-25 / `feat/devsecops-pipeline`, `feat/hand-written-scanners` | Claude Code (Opus 5.5) | The day's prompt: Part B (DevSecOps pipeline, items 5 to 8) and Part C (hand-written scanners, items 9 to 11). Full prompt: [the prompt for 2026-11-25](#prompt-for-2026-11-25-verbatim). | Modified | Nine commits on two branches, kept apart with file snapshots. Changes it made beyond the brief, each explained: the Trivy scan found fixable HIGH/CRITICAL in every image, so the base moved to `python:3.13.18-slim-bookworm`, pip is uninstalled in the final image and Pillow went to 13.0.0 (now 0 fixable); our own SCA found a HIGH in vite 8.3.2, fixed by 8.3.3 in its own commit; both Rego files got a guard rule after the first version silently passed because Conftest's input shape was not what it assumed; the two install steps became one checksum-checking script. Rule choices to double-check: SAST adds `outerHTML`, `insertAdjacentHTML`, `os.popen` and `subprocess.getoutput`, flags `usedforsecurity=False`, reports unused ignores, and CI excludes `tests/` (36 true positives, all fixtures). SCA fails on UNKNOWN severity and does not compute CVSS v4. zizmor still warns about the existing secrets in `cd.yml` not being in a GitHub Environment, which would need a new Azure federated credential, so it was left for me to decide. Verified: every rule and policy proven to fail on a broken copy of a real file, actionlint clean, every `uses:` on a 40-character SHA and every `FROM` on a digest, all tests at 100% coverage (animals 255, donations 250, enquiries 90, scanners 231). | Passing would be fail-open: 'we don't know how bad this is' would quietly count as 'safe'. A vulnerability with no rating may well be critical. Advisories are often published before anyone scores them, so passing would let exactly the newest and least-reviewed problems through without anyone looking. Failing on UNKNOWN makes a person read the advisory and decide. OSV collects several advisory databases and links entries about the same flaw as aliases. PYSEC entries (the PyPA advisory database) are often imported automatically from CVE data and may carry no severity field. The GitHub Advisory Database (GHSA) is curated and usually adds a CVSS vector and a severity. So the same vulnerability can be unrated under its PYSEC id and rated under its GHSA alias. That's why sca.py looks for severity in the advisory itself, then a CVSS v3 vector, then its aliases, before giving up with UNKNOWN. It doesn't compute CVSS v4, so an advisory with only a v4 vector also comes out UNKNOWN and fails. |
| 2026-11-25 / `feat/devsecops-pipeline` `.github/workflows/ci.yml`, `contracts.yml`, `terraform.yml`, `cd.yml` | Claude Code (Opus 5.5) | Item 5 of the day's prompt | Accepted | Every third-party action pinned to a full commit SHA with its version in a comment, `persist-credentials: false` on every checkout, a concurrency group per workflow that cancels superseded pull-request runs, the SQL Server test image pinned by digest, and `cd.yml`'s `$web` and resource names moved into `env`. | A tag like @v4 is just a pointer the action's owner can move. Whoever controls that repository can point v4 at different code tomorrow, and so can an attacker who takes it over; that is what happened in the 2025 tj-actions/changed-files compromise. Every workflow using @v4 would then run the new code with its token and secrets. A full 40-character commit SHA is an address derived from the content, so it can't be moved to other code. You run exactly what was reviewed. The trouble is a SHA tells a person nothing, so the # v4.4.0 comment records which release it is. That lets a reviewer tell what is being used and whether it's current. Dependabot also reads the comment and, when it bumps the action, updates the SHA and the comment together. zizmor and actionlint helped check that every uses: is pinned this way. |
| 2026-11-25 / `feat/devsecops-pipeline` `.github/dependabot.yml` | Claude Code (Opus 5.5) | Item 6 of the day's prompt | Accepted | Weekly update checks on Mondays for pip (one entry per service), npm (`ui`), GitHub Actions and the three Dockerfiles; minor and patch updates grouped into one pull request per ecosystem, major updates on their own. Validated against the published schema. | Dependabot opens two kinds of pull request. Version updates come on the schedule (Mondays here) and just keep things current. Security updates come whenever GitHub raises an alert for a known vulnerability in a dependency. applies-to: version-updates means the minor and patch group only bundles the routine bumps. If the group also applied to security updates, the fix for a known vulnerability would be folded into the big grouped PR with every other minor and patch bump in that ecosystem. Then one unrelated bump that breaks a test would block the security fix from merging. The diff would be harder to review, and the fix could wait while the rest gets sorted out. Kept separate, a security update is a small PR that changes only the vulnerable package, gets its own CI result and can be merged at once. |
| 2026-11-25 / `feat/devsecops-pipeline` `.pre-commit-config.yaml` | Claude Code (Opus 5.5) | Item 7 of the day's prompt | Accepted | ruff (lint with `--fix`, then format) on `services/`, `contracts/` and `security/`, and gitleaks on what is being committed, both pinned to commit SHAs. The README explains how to install the hooks. The first `ruff format` run reformatted 29 files, committed on its own so the real changes stay readable; CI now checks the format. | "frozen" is the marker pre-commit autoupdate --freeze writes. The rev is pinned to the exact commit SHA the tag v0.14.5 pointed to, and the comment keeps the human-readable tag. It's the same idea as pinning actions by SHA (Q30): a tag in the hook repository could be moved, but the SHA can't, so everyone's hook runs the same code. The same ruff version (0.14.5) is pinned in each service's requirements.txt because CI doesn't use the pre-commit hooks. It installs the service's requirements and runs ruff check . and the format check from them. If the hook and CI used different ruff versions, their rules and formatting could differ. Code that passes the hook could then fail in CI, or the two could keep reformatting each other's output. One version in both places gives the same result locally and in the pipeline. The 29-file reformat was committed on its own so it doesn't hide real changes. |
| 2026-11-25 / `feat/devsecops-pipeline` `services/*/Dockerfile`, `services/animals/requirements.txt` | Claude Code (Opus 5.5) | Item 8 of the day's prompt (found by its Trivy scan) | Accepted | Base image `python:3.13.18-slim-bookworm` by multi-platform digest; `pip install ... && pip uninstall --yes pip` in one `RUN`; Pillow 13.0.0. Rescanned: 0 fixable HIGH/CRITICAL in all three images (46 unfixed remain, no Debian fix exists), and the animals tests pass on the new Pillow. | Each RUN instruction produces its own image layer, and layers only add. A later layer can hide a file, but the earlier layer still contains it and still ships with the image. If pip uninstall --yes pip were a separate RUN, pip would stay inside the install layer. The image wouldn't get smaller, and Trivy, which scans every layer, would still find pip and its known vulnerabilities. Chaining it into the same RUN with && removes pip before that layer is saved, so it never exists in the final image. pip is only needed at build time. Taking it out of the runtime image removes its CVEs from the scan and takes an easy install tool away from anyone who got code running in the container. The animals tests confirmed nothing at runtime depended on it. |
| 2026-11-25 / `feat/devsecops-pipeline` `policy/dockerfile/*.rego`, `policy/terraform/*.rego` | Claude Code (Opus 5.5) | Item 8 of the day's prompt | Accepted | Our own Conftest rules. Dockerfiles: the last `USER` is not root, and every `FROM` has a tag that is not `latest` and an `@sha256` digest. Terraform: min 0 and max 1 replicas, insecure ingress explicitly off, startup and readiness probes on `/health`, secret-holding variables only through `secret_name`, TLS 1.2 on SQL, and no firewall rule but Azure services. 24 Rego tests; each rule shown failing on a broken copy of the real file. | The Terraform rules follow the pattern 'for each container app, deny if min_replicas isn't 0, if a probe is missing', and so on. If the rule's path into the input finds no container apps, there's nothing to loop over, no deny fires, and Conftest reports a pass. That is a check that checks nothing. It happened when the rules were first written: Conftest's parsed HCL (the 'input shape') wasn't structured the way the rule assumed, so the lookup came back empty. Every rule passed silently, even on files that broke them. The guard deny when count(container_apps) == 0 turns that silence into a failure. If the policy can't find the resources it's meant to check (because the parsing changed, the resource was renamed, or the path is wrong), the run fails loudly. The Dockerfile rules got a similar guard. Each rule was then shown failing on a deliberately broken copy of the real file, to prove it actually looks at something. |
| 2026-11-25 / `feat/devsecops-pipeline` `.github/workflows/security.yml`, `.github/scripts/install-release-binary.sh`, `.gitleaksignore` | Claude Code (Opus 5.5) | Item 8 of the day's prompt | Accepted | Four jobs on every push, pull request and Monday 03:23 UTC, and before every deploy: Trivy on each built image (fails on fixable HIGH/CRITICAL; full report to the Security tab), Trivy on the configuration, gitleaks over the whole history, and Conftest (tests the rules, then applies them). gitleaks and conftest are installed by one script that checks each archive's SHA-256 before running it. The four old gitleaks findings, checked by hand, are listed by fingerprint with reasons. | ignore-unfixed: true makes the gating Trivy scan skip vulnerabilities that have no fixed version available yet: the OS distribution (here Debian) hasn't published a patched package, or has marked it 'will not fix'. Failing on those isn't useful because nobody can act on them. No upgrade or rebuild makes them go away. The gate would be red on every push and block every deploy, and people would learn to ignore a red check, which defeats the point. Gating on fixable HIGH and CRITICAL means every failure has a concrete action, like a base-image bump or a package upgrade. The unfixed ones aren't hidden. A second Trivy step uploads the full report (SARIF) to the repository's Security tab, where the 46 unfixed findings stay listed. The weekly Monday scan picks them up as soon as a fix appears, and at that point they become fixable and fail the gate. |
| 2026-11-25 / `feat/hand-written-scanners` `security/sast.py` | Claude Code (Opus 5.5) | Item 9 of the day's prompt | Modified | Eight Python rules on a single `ast` walk with a rule registry, three JavaScript rules on code with comments and strings blanked out, import aliases resolved, `# sast: ignore[rule] reason` with a mandatory reason, parse failures reported, exit codes 0/1/2. Rules beyond the brief: listed in the session row above. | The SQL injection rule looks at what the first argument to execute is, not just at the call. During the single ast walk, it remembers names that were assigned a string built from interpolated values: an f-string (ast.JoinedStr), or string concatenation or % / .format with non-constant parts. When it then sees cursor.execute(sql) and sql is one of those names (or the f-string is written inline), it reports it. Values were pasted into the SQL text. In db.py, cursor.execute(sql, params) passes a SQL string with placeholders (%s) that isn't built from user values, and the values travel separately in the second argument for the driver to handle. The first argument isn't a tainted formatted string, so nothing is reported. It's a simple, local form of taint tracking: it follows assignments within the same scope, which covers the common 'build on one line, execute on the next' pattern without pretending to be a full data-flow analysis. |
| 2026-11-25 / `feat/hand-written-scanners` `security/sca.py`, `ui/package.json` | Claude Code (Opus 5.5) | Item 10 of the day's prompt | Accepted | Checks `==` pins and the lock file, then asks OSV's batch API about every installed Python package and every npm package in the lock file, in chunks of 1000 with pagination, retries and timeouts, and works out severity from the advisory, the CVSS v3 vector or an alias. OSV unreachable is exit 2, never a pass. Its first run found vite 8.3.2 HIGH (GHSA-587h-7wmj-h5pm), fixed by 8.3.3. | CVSS v3.1 splits the base score into how easy the attack is and how bad the impact is, and this vector has the worst value in every field. AV:N means the attack vector is the network, so anyone on the internet can try. AC:L means low complexity, with no special conditions. PR:N means no account or privileges are needed. UI:N means no user has to click anything. Those four maximise the exploitability part. C:H, I:H and A:H mean high impact on confidentiality, integrity and availability, which maximises the impact part. S:U (scope unchanged) is the only thing keeping it from 10.0. Together that gives 9.8, Critical. AV:P (physical) means the attacker must physically touch the device. The attack-vector weight drops from 0.85 to 0.2, and the score falls to about 6.8, Medium. Severity depends heavily on reach, so an AV:P flaw in a server dependency matters far less than a network one. |
| 2026-11-25 / `feat/hand-written-scanners` `.github/workflows/scanners.yml` | Claude Code (Opus 5.5) | Item 11 of the day's prompt | Accepted | Tests and lints the scanners first; then SAST on the services and the website, and SCA per service and for the website (`fail-fast: false`). Each Python SCA runs in a fresh virtual environment with no pip, holding only that service's requirements. `cd.yml` deploys only if it passes. The DAST job's place is marked for Friday. | sca.py asks OSV about every installed Python package, so whatever is installed in the environment it inspects is what gets judged. The runner's own Python comes with many preinstalled packages, and other steps may install more. Scanning there would report vulnerabilities in packages the service doesn't use (false alarms) and mix several services' dependencies, so a result couldn't be traced to one service. A fresh virtual environment in $RUNNER_TEMP for each service holds only what that service's requirements.txt installs, which matches what goes into its image. --without-pip leaves pip itself out of the environment. That matches the final image, where pip is uninstalled (Q33), so pip's own advisories don't show up as the service's. pip --python <venv>/bin/python (supported since pip 22.3) lets the runner's pip install into that environment from outside. Each job starts clean, the result is reproducible, and with fail-fast: false every service's scan finishes and reports even if one fails. |
| 2026-11-26 / `feat/one-connection-per-request` `services/*/db.py`, `services/*/app.py` | Claude Code (Opus 5.5) | "One connection per request" (my choice between two fixes it proposed, after earmarked donations kept failing on the live site with "Could not check the earmarked animal right now") | Accepted | It read both services' logs on Azure: every lookup of one animal took about 3.4 s against the earmark check's 2-second deadline, because `GET /api/animals/<id>` runs four units of work and each opened its own TLS login from Germany to the database in Spain. Now each request opens at most one connection, shared by its units of work (each still its own transaction) and closed when the request ends; the health check keeps its own, a broken connection is replaced, nested units stay independent. 14 tests per service, including a real-request login count. Measured on Azure after the deploy: 3.43 s became 1.13 s server-side (`docs/evidence/2026-11-26-one-connection-per-request/`). | With gunicorn's gthread worker (one process, four threads), one Database object is shared by every request the process serves, and up to four requests run at the same time on different threads. A plain attribute like self._conn is a single slot for all of them. Request A would store its connection, then request B would overwrite it or pick up A's. Two threads would use one pymssql connection at once, which isn't thread-safe. Their transactions would mix, so B's commit could commit A's half-finished unit of work, or a rollback could undo the other's changes. When A finished and closed 'its' connection, B would lose its connection in the middle of a query. A ContextVar holds a separate value per execution context. Each thread has its own, so each request sees only the connection it opened, shares it across its own units of work, and closes it at the end. That was the point of the change: at most one TLS login per request (3.43 s down to 1.13 s), without requests sharing connections. |
| 2026-11-26 / `feat/ledger-reversal` | Claude Code (Opus 5.5) | The day's prompt, Task 1: ledger corrections with migration 003, after I revised it with Claude's corrections (SQL Server, not Postgres; it does not commit; no in-memory repository; two gunicorn workers; CSP origins only known at deploy time). Full prompt: [the prompt for 2026-11-26](#prompt-for-2026-11-26-verbatim). | Modified | Migration 003, the staff-only `POST /api/donations/<id>/reversal`, net impact figures, the portal's Reverse step and the deploy's log step, as briefed. Things to double-check: the reason needed a third new column (`reversal_reason`) and "no reversal of a reversal" a fourth, the computed `reverses_kind`; a reversal copies amount, currency, purpose and earmark in one `INSERT ... SELECT` but not the donor's name; both conflicts answer 409 because the project has no 422. Found and fixed while running it locally: yesterday's connection helper had been placed below `app.py`'s `__main__` block, so `python app.py` crashed (gunicorn and the tests never noticed; a test now guards it), and the docs' `http://localhost:8001` example makes earmark checks fail on Windows (IPv6 first, about 2 s). Verified: every database rule refused on the real server (2601, 547, 51000, 271), the reversal done in the browser with an Arabic reason, tests at 100% (animals 270, donations 307, enquiries 105). | Adding a NOT NULL column with a DEFAULT lets SQL Server fill the existing rows as part of the ALTER TABLE itself. On Azure SQL that's even a metadata-only change. No UPDATE statement runs on donations, so every gift already in the ledger gets kind = N'gift' at once and there's never a moment where kind is NULL. Adding it nullable and filling it with UPDATE donations SET kind = 'gift' would hit the INSTEAD OF UPDATE, DELETE trigger from 001. That trigger throws on any UPDATE, so the statement would fail. Because migrate.py runs each migration in a transaction, 003 would roll back and the container would refuse to start, failing the deploy. The only way around it would be to disable the append-only trigger during the migration, which weakens the guarantee the ledger exists for. The DEFAULT approach needs no UPDATE and leaves the trigger untouched, as the next row records. |
| 2026-11-26 / `feat/ledger-reversal` `services/donations/migrations/003_ledger_reversals.sql` | Claude Code (Opus 5.5) | Task 1a of the day's prompt | Accepted | Adds `kind`, `reverses_donation_id`, `reversal_reason` and the computed `reverses_kind` to `donations`, then, in later `GO` batches, the kind and row-shape CHECKs, `UNIQUE (id, kind)`, the foreign key on `(reverses_donation_id, reverses_kind)` and the filtered unique index. No `UPDATE`, and the append-only trigger untouched. Tried against a ledger already holding gifts before any test was written. | A filtered unique index only includes rows matching its WHERE, here only reversal rows, where reverses_donation_id has a value. It enforces 'a donation can be reversed at most once': a second reversal of the same gift fails with error 2601, which the API turns into 409. A plain UNIQUE (reverses_donation_id) constraint would include every row. Unlike PostgreSQL, SQL Server treats NULL as a value for uniqueness, so a UNIQUE column allows only one NULL. Every ordinary gift has reverses_donation_id = NULL. The second gift ever recorded would be refused as a duplicate. On the real ledger, which already holds many gifts, the constraint couldn't even be created (a duplicate key error), so migration 003 would fail. The WHERE keeps unlimited ordinary gifts possible while still allowing at most one reversal per gift. |
| 2026-11-26 / `feat/ledger-reversal` `.github/workflows/cd.yml`, `.github/scripts/show-startup-logs.sh` | Claude Code (Opus 5.5) | Task 1e of the day's prompt | Accepted | A last deploy step that wakes each app, reads its console log with `az containerapp logs show --type console` (which works without Log Analytics) and prints the migration lines, so they stay in the Actions log after the apps scale to zero. It always exits 0 and warns when the line is missing. Tested with a stand-in `az` for a log with the line, without it, and `az` failing; actionlint and shellcheck clean. Not yet run on GitHub. | if: always() only decides whether the step runs, not how the job ends. Normally a step is skipped once an earlier one has failed, which here would mean no migration logs exactly when they matter most. With always(), the log step runs anyway. GitHub works out the job's result from all its steps, though. A step that failed earlier has already marked the job failed, and a later step succeeding doesn't undo that, so the deploy run stays red. On top of that, show-startup-logs.sh always exits 0 and only prints warnings (for example when the migration line is missing or az fails), so it never adds a failure of its own or hides a real one. The step is purely informational: it records the migration lines in the Actions log before the apps scale to zero and their console logs are gone. |
| 2026-11-26 / `feat/cross-seam-names` | Claude Code (Opus 5.5) | The day's prompt, Task 2: batched animal names with a cache. Full prompt: [the prompt for 2026-11-26](#prompt-for-2026-11-26-verbatim). | Modified | The animals service answers `GET /api/animals/names?ids=1,3,5` in one query (the ids travel as one JSON parameter through `OPENJSON`, never pasted into SQL; at most 200 distinct ids, the largest staff page). The donations service asks once per page through a new `HttpAnimalNames`, wrapped in `CachedAnimalNames` (a Proxy: TTL, lock, size limit, failures never cached), while the earmark check keeps its own uncached `HttpAnimalDirectory`, so the cache cannot reach it. Choices to double-check: the list says `animal_names: "unavailable"` so the portal can show `#1 (name unavailable)` and a plain `#1` for an unknown id; the two new settings fall back to their defaults with a warning, as `PORT` does, rather than stopping the start; the cross-seam test uses the existing stand-in animals service over real HTTP, because CI does not run compose; the contract check now covers both calls. Found while verifying: one of its own new tests was flaky (two timeouts racing); fixed to check the elapsed time instead. Checked in the browser with the animals service running and stopped. Tests at 100% (animals 286, donations 347). | The lock protects the cache's dictionary, and it should be held only for the microseconds it takes to read or write it. If the HTTP call to the animals service were made while holding it, every other request that needs the cache would have to wait for that call to finish, even requests whose names are already cached. With one gunicorn worker and four threads (Q46), a slow animals service (up to the call's deadline, more on a cold start) would make staff requests wait for each other one by one. Enough of them would occupy all four threads, and the whole donations service would stall, including unrelated endpoints. So the cache takes the lock to find the missing ids, releases it, fetches with fetched = self._source.names(missing), and takes the lock again to store the result. The cost is that two requests at once may fetch the same missing names twice. That's harmless and much cheaper than blocking. Failures are never cached, so a slow or failed fetch doesn't leave a lasting wrong answer. |
| 2026-11-26 / `feat/cross-seam-names` `system.yaml`, `services/donations/config.py` | Claude Code (Opus 5.5) | Task 2b of the day's prompt | Accepted | Two new settings, `ANIMAL_NAMES_TTL_S` (default 300) and `ANIMAL_NAMES_CACHE_SIZE` (default 1000), listed with their defaults; the donations call to animals now lists both endpoints, and `on_failure` says what the list does when the names cannot be fetched. The contract check reads `_read_int(...)` too, so a setting the code reads but `system.yaml` does not list still fails CI. | A name is cached when it is fetched and kept for ANIMAL_NAMES_TTL_S = 300 seconds. After a rename, the staff list can show the old name for up to 5 minutes from the moment that entry was cached, then it fetches the new one. That's acceptable because the name there is only a label on a staff screen. Nothing is decided on it, no money moves because of it, and the ledger stores the animal's id, not its name, so no wrong data is saved. Renames are rare, and the cost of being briefly stale is a confused glance at worst. The earmark check is different. It decides whether a donation may be tied to an animal right now, and the answer is written permanently into an append-only ledger. A stale answer could accept an earmark to an animal that no longer exists or can't take one, and fixing that would need a reversal. So it is always asked fresh, through its own uncached client. If it can't be asked, it fails openly (503 for staff, 'unverified' for checkout) instead of guessing. |
| 2026-11-26 / `feat/api-hardening` | Claude Code (Opus 5.5) | The day's prompt, Task 3: API hardening. Full prompt: [the prompt for 2026-11-26](#prompt-for-2026-11-26-verbatim). | Modified | Two new modules, identical in every service: `hardening.py` (a sliding-window rate limiter with an injected clock, a lock and a cap on tracked clients; the client's address taken from the right of `X-Forwarded-For`; security headers on every response; `no-store` on every staff answer, 401 and 429 included) and `security_events.py` (security events as JSON lines from a whitelist of fields, never an IP). The public forms allow 5 a minute; wrong staff passwords 5 per 15 minutes per service, checked before the password; health and the Stripe webhook are never limited. The website gets a CSP meta tag in the production build, completed from `config.js` at deploy time. Decisions to double-check: the numbers; 1 trusted proxy hop (not verifiable without the live ingress); a nonsense setting stops the start. Found while verifying: the events logger first shared the name `security` with `security.py`'s own logger, and the new modules were missing from the Dockerfiles, so the container could not start although every test passed; a test now checks every module is copied into its image. A drift test guards all 8 shared files. Also found and not fixed: the built CSS points the Nunito font at `node_modules/`, so it has never loaded in production. Tests at 100% (animals 337, donations 412, enquiries 156); image built and run. | X-Forwarded-For is a list that grows to the right. Each proxy the request passes through adds the address it received the connection from at the end. The client can send its own X-Forwarded-For header with any values it likes, and those end up on the left, so the leftmost entry is whatever the client chose. The Container Apps ingress is the one proxy we trust (1 trusted hop). It appends the real address of the TCP connection it accepted, and the client can't fake that, so the rightmost entry is the only trustworthy one. If the limiter took the leftmost value, an attacker could send a new made-up address with every request and never hit the 5-per-15-minutes limit on wrong staff passwords. They could also put someone else's address there to get that person blocked. The honest caveat recorded in the row is that the hop count of 1 couldn't be checked without the live ingress. If Azure added another proxy, the right position would change. |
| 2026-11-26 / `feat/api-hardening` `services/*/entrypoint.sh`, `services/*/Dockerfile` | Claude Code (Opus 5.5) | Task 3a of the day's prompt | Modified | gunicorn now starts one worker process with four threads (`WEB_WORKERS=1`, `WEB_THREADS=4`), so the in-memory limits and the name cache are shared by every request; the log shows `Using worker: gthread`. Each Dockerfile's `COPY` line gained `hardening.py` and `security_events.py` after the first image built from this branch failed to start without them. Base image digest, non-root `USER` and the Conftest policies unchanged and passing. | The rate limiter and the name cache live in the process's memory. Each gunicorn worker is a separate process with its own copy of the counters. With two workers, gunicorn spreads requests between them, so one client could make 5 form submissions counted by worker 1 and another 5 counted by worker 2: up to 10 a minute, and 10 password guesses per 15 minutes instead of 5. The cache would also be duplicated and miss twice as often. One worker with four threads keeps a single shared counter and cache. The cost is that one process can't use more than one CPU core for Python code (because of the GIL), and at most four requests are handled at once, so a fifth waits. If that worker crashes, the service is down until gunicorn restarts it. Here that cost is small: each app has 0.25 vCPU and the work is mostly waiting on the database and HTTP, which threads handle well. The proper way to share limits across processes or replicas would be a shared store such as Redis, which ADR-10 explains was deliberately not built. |
| 2026-11-26 / `feat/api-hardening` `ui/vite.config.js`, `ui/scripts/finalize-csp.mjs`, `.github/workflows/cd.yml`, `docker-compose.yml` | Claude Code (Opus 5.5) | Task 3d of the day's prompt | Accepted | The production build puts a `Content-Security-Policy` meta tag first in `<head>`, with a placeholder where the services' origins go. After `config.js` is written, CD (and compose) run `finalize-csp.mjs`, which fills it from `config.js` and fails if an address is not https (http only for localhost), a placeholder is left, or an address is not allowed. Checked in a browser: the site's own pages caused no violation, a contact message reached the enquiries service, and a request to another origin was blocked. | vite.config.js runs at build time, and the services' addresses aren't known then. On Azure they're the Container Apps' generated host names, which only exist after terraform apply (Q25). Locally under compose they're localhost ports. And they can change if the environment is recreated. The design builds the website once and writes the real addresses into config.js at deploy time. Hard-coding the origins into the build would tie the site to one deployment and break it silently after a redeploy, or force a separate build for each environment. So the build leaves the placeholder, and after config.js is written, finalize-csp.mjs fills it from config.js. It fails if an address isn't https (http only for localhost), isn't allowed, or if a placeholder remains. If __CSP_API_ORIGINS__ were left in, the browser would ignore it as an invalid source and connect-src would effectively be 'self' only. Every fetch to the animals, donations and enquiries services would be blocked by the CSP, and the whole site would show load errors. |
| 2026-11-27 / `docs/adr-9` `ADR.md` | Claude Code (Opus 5.5) | The day's prompt (sent 2026-11-26), Task 4: ADR-9, pipeline and testing, written from what exists. Full prompt: [the prompt for 2026-11-26](#prompt-for-2026-11-26-verbatim). | Modified | ADR-9 lists what each of the five workflows blocks on, read from the workflow files on 2026-11-27, how `cd.yml` gates the deploy on all five, how the cross-seam test works (a stand-in animals service over real HTTP, not compose) and what it cannot prove, what is deliberately not tested, and the accepted limitations. Checked against the repo instead of written from memory, which corrected two of its own first claims and surfaced three things that are not enforced: `main` has no branch protection (only the deploy is gated), the website has no tests or linter in CI, and the 70% gate does not measure the shared modules. ADR-4 is marked "Superseded by [9]", because tests no longer run against SQLite. | cd.yml calls every check workflow as a reusable job, and nothing reaches Azure until they all pass. The images job has needs: [ci, contracts, terraform-check, security, scanners] (cd.yml line 83), and the deploy job needs images. Because a job with needs is skipped when anything it needs fails, a failing commit can be on main and still never be built into an image, applied with Terraform or uploaded. That's what ADR-9 meant by 'only the deploy is gated'. Branch protection moves the check earlier, before code can land on main. Changes have to come through a pull request, the required checks have to pass before merging, and force pushes and deleting main are blocked. Without it, a broken commit can sit on main (not deployed), and every later deploy stays blocked until someone fixes it. History could also be rewritten. ADR-9 was written before protection existed. main now has the protect-main ruleset, and since last night it has 17 required checks, including dast (security/dast.py), the four sca (...) checks and the three trivy image (...) checks. So a failing commit is now stopped twice: at the merge by the ruleset, and at the deploy by needs:. |
| 2026-11-28 / `feat/cold-start-ui` | Claude Code (Opus 5.5) | The day's prompt, Task 1: a cold-start screen and the font fix. Full prompt: [the prompt for 2026-11-28](#prompt-for-2026-11-28-verbatim). | Accepted | A small network layer in `ui/src/net/` that every page now goes through. A failure is sorted into waking (no answer, an attempt timeout, or a platform 502/503/504 with no JSON error from our service), rate limited (429), the earmark check being unavailable, or a plain failure; 401, 429 and 500 are never retried. Reads are retried with exponential backoff and jitter for up to 90 seconds, one wake loop per service however many pages wait on it, and leaving the page cancels the wait. Writes are never retried blindly: the service is woken through `/health` first if it has not answered in 5 minutes, then the write is sent once, and an unknown outcome says "We could not confirm that went through" (staff money records point to the donations list). A banner (`role="status"`, `aria-live="polite"`, fixed so nothing jumps, no spinning under reduced motion) says the site is waking up and turns into a "Try again" button after 90 seconds. 33 Vitest tests drive it with a scripted fake `fetch` and a fake clock. Checked in a browser with the donations container stopped and then started: the banner showed, the animals counter loaded on its own, and the donations counter filled in without a reload. Nunito is now self-hosted from `ui/src/assets/fonts/` with its OFL licence, because the old path into `node_modules` never resolved. | Checkout asks the donations service to create a Stripe Checkout session. It writes nothing to the ledger (service.py says so); only the Stripe webhook writes a donation row, once the donor has actually paid. During a cold start, the browser can't tell 'the request never arrived' from 'it arrived and was handled, but the answer was lost or timed out'. Blindly retrying the checkout could create two Stripe sessions for one click and leave an outcome nobody can confirm. A double charge would need the donor to pay twice, on both sessions, so the realistic risk is duplicate sessions and confusion, not money taken twice by accident. /health is a read that changes nothing, so it can be retried as often as needed. client.js uses it to wake the service, unless the service answered in the last 5 minutes, and waits with backoff until it answers. Then it sends the checkout exactly once, with a longer 30 s timeout, to a service that is now awake. If that one attempt still has an unknown outcome, the page says 'We could not confirm that went through' instead of guessing (staff money records point to the donations list to check). That way one click never quietly becomes two sessions. |
| 2026-11-28 / `feat/cold-start-ui` `ui/src/net/timing.js` | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | Every timing number in one frozen object: the 90 s window, 15 s per read attempt, 30 s for a write, backoff from 0.5 s capped at 5 s, "recently awake" for 5 minutes, and the earmark retry (3 tries in total, waiting what `Retry-After` says or 5 s, never more than 20 s). Tests pass their own copy, so no test waits in real time. | Each read attempt gets at most 15 s, inside a 90 s overall window. If the service finishes waking while the first attempt is still waiting, there are two cases. If the platform was holding the request and passes it on once the replica is up, that same attempt simply succeeds. If the request got stuck (a connection the ingress never answers, or a 502/503/504 from the platform), the attempt is aborted at 15 s and counted as 'waking'. After a short backoff with jitter (0.5 s doubling, capped at 5 s), a new attempt goes to the now-awake service and returns quickly. A single 90-second request would sit the full 90 s on a dead connection even if the service woke after 20 s. It would also fall foul of browser or proxy timeouts and give the banner nothing to update. Short attempts mean the page recovers within about one attempt of the service waking. Reads are safe to repeat, so retrying them costs nothing. The numbers live in one frozen object so tests can use their own fast copy. |
| 2026-11-28 / `feat/cold-start-ui` `ui/package.json`, `ui/package-lock.json` | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | Vitest `5.1.0` as the only new devDependency, pinned exactly, with `"test": "vitest run"`. No DOM library: the tests target the plain JavaScript in `ui/src/net/`, not React components. The lock was written with npm 11 (npm 10.9.3 crashes on this install) and then proven with npm 10's `npm ci`. `@fontsource/nunito` is removed in the font commit. The website SCA scan is clean, and no test file reaches `dist`. CI has no website job yet, so `npm test` does not run there. | No. cd.yml runs npm ci, which installs devDependencies like Vitest into ui/node_modules on the runner only, and then the production build (npm run build, i.e. vite build). Vite starts from index.html and the app's entry, follows only what the app code actually imports, and writes the bundled, hashed result into ui/dist. Vitest and the test files are never imported by the app, so they never get into dist. The upload step copies only ui/dist to the $web container, so node_modules, tests and the lock file stay on the runner and are thrown away with it. The build decides what's in dist, and the upload from ui/dist decides what goes online. The row also notes it was checked that no test file reaches dist. Being a devDependency, Vitest is in the lock file, so the website SCA still scans it, and that scan is clean. |
| 2026-11-28 / `feat/cold-start-ui` `.github/workflows/cd.yml` | Claude Code (Opus 5.5) | Task 1 of the day's prompt (the font fix) | Accepted | One new loop in the website upload step: every `ui/dist/assets/*.woff2` is uploaded with `--content-type font/woff2` and the one-year immutable cache header, like the other hashed assets. Without it the fonts would go up with a guessed type. actionlint is clean. Not yet run on Azure. | Vite names the files it builds after their content. The fonts are the 700 and 800 weights (nunito-latin-700-normal-<hash>.woff2 and nunito-latin-800-normal-<hash>.woff2). If a file's content changes, its name changes, and the new CSS points at the new name. So a given URL always holds exactly the same bytes, and caching it for a year (max-age=31536000) with immutable, which tells the browser not even to re-check, can never serve a wrong version. A new deploy just uses new URLs. index.html keeps the same name forever and is the file that tells the browser which hashed JS, CSS and font files are current. If it were cached for a year, returning visitors would keep loading the old index.html, which points to the old asset names. They'd never see a new deploy, and once old assets were replaced or deleted, they'd get 404s and a broken site. That's why index.html and config.js (which holds the service addresses) are no-cache. The new loop gives the fonts the correct font/woff2 type too, instead of a guessed one. |
| 2026-11-28 / `docs/deployment-docs` `README.md`, `docs/deployment.md` | Claude Code (Opus 5.5) | The day's prompt, Task 3: deployment docs. Full prompt: [the prompt for 2026-11-28](#prompt-for-2026-11-28-verbatim). | Accepted | The README now has the live addresses and a "Deploying to Azure" section: the bootstrap in order, steps 0 to 8, each with what it does, how to verify it and how to tear it down, with the steps that need a person in the portal or GitHub marked. `docs/deployment.md` keeps the secrets and variables tables, now with the real values, and points to the README for the walkthrough so the steps live in one place. The bootstrap scripts were rebuilt from the commands actually run on 2026-11-19 to 2026-11-25, not invented. Test numbers come from a fresh run today at `b310dd5`: animals 337, donations 412, enquiries 156 passed, each 100% of its domain package, and 33 website tests. No real email address is committed in any file or in the history's file contents; the only real one is the association's public `admin@alrahmeh.org`. | Creating the databases is a management (control-plane) action. az sql db create calls Azure Resource Manager, which the pipeline identity's Contributor role on the resource group allows. Creating the database users (CREATE USER animals_app WITH PASSWORD ..., GRANT ...) is different: it's T-SQL run inside each database with admin-level SQL access. The pipeline could technically do it, since it already has SQL_ADMIN_PASSWORD as a secret (Terraform needs it to set up the server) and could install a SQL client. Leaving it out is a deliberate design choice for least privilege. Routine deploy runs stay on the control plane and never log in to the databases as admin. A broken or compromised workflow run then can't read or change every service's data, or create logins. The users only need creating once, so a person does it as a one-time step: step 7 in the README (create-db-users.ps1), the way db/init.sql does it locally. Step 6 is the first deploy. It fails its health check because the users don't exist yet, so the services can't log in. Once step 7 has created them, the next deploy goes green. |
| 2026-11-28 / `docs/deployment-docs` `system.yaml` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | The placeholders are replaced with the deployed names: prefix `snsour-ieu2024` (from the resource names in `docs/evidence/`), student `snsour.ieu2024` (the same with the dot back, which matches the IE address Git records as the commits' author), and the website address with zone `z1` (Terraform's `website_url` from the first deploy). The contracts check still passes. | Azure storage account names must be 3 to 24 characters, lowercase letters and numbers only, and unique across all of Azure, so hyphens aren't allowed. Resource groups, Container Apps and SQL servers do allow hyphens, which is why they keep the prefix snsour-ieu2024 as it is. In infra/main.tf, the storage account's name is built from the prefix with the hyphens removed (replace(var.prefix, "-", "") followed by the 'ui' suffix), which gives snsourieu2024ui. Since main.tf reads it as a data source created by the bootstrap, it has to match exactly. The bootstrap's common.sh derives it the same way (Q55), so all three places (system.yaml, Terraform and the bootstrap) agree. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/common.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | The one place the bootstrap's names live, each overridable from the environment, derived the same way as in Terraform, plus the list of providers to register and the OIDC issuer and audience. One documented suppression: shellcheck cannot see that the sourcing scripts read these variables. | exists() runs az <thing> show ... with its output and errors discarded and looks only at the exit code: success means it exists, failure means it doesn't, so create it. That makes the scripts safe to re-run. It's only safe when 'not found' is the only realistic reason for a failure, meaning you're signed in to the right subscription with enough rights. Then the create step that follows still fails loudly with Azure's real error if something else is wrong. With the wrong subscription selected, show fails because the resource isn't in that subscription, and the script treats everything as missing. For the resource group, it would quietly create a new, empty one in the wrong subscription. For the storage account, whose name is globally unique, the create would fail with 'name already taken'. That's a confusing message, because the real cause (wrong subscription) was in the error text that was thrown away. Checking az account show before running the bootstrap avoids it. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/01-providers-and-group.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | Registers the five providers (only those not yet registered) and creates the resource group if it does not exist. Never run by me; shellcheck clean. | resource_provider_registrations = "none" means Terraform will never register providers itself, and the pipeline identity couldn't anyway: registering is a subscription-level action and it only has Contributor on the resource group (Q21). A fresh subscription often hasn't registered namespaces like Microsoft.App (Container Apps), Microsoft.Sql or Microsoft.Storage. Someone with subscription rights has to do it once, and this script is that step. It registers only the five that aren't registered yet and creates the resource group if it's missing. If it were skipped, the first deploy would fail. The data source for the resource group fails with 'not found' at plan. Even with the group present, terraform apply would stop when it creates the Container Apps environment or the SQL server, with a MissingSubscriptionRegistration error ('The subscription is not registered to use namespace Microsoft.App'), and nothing would be deployed. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/02-storage.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | Creates the storage account (HTTPS only, TLS 1.2, no anonymous blob access) if missing, turns on the static website with `index.html` as the 404 page, and creates the private `tfstate` container if missing. Never run by me; shellcheck clean. | The site is a single-page app. /animals/3 isn't a real file in $web; only index.html, config.js and the hashed assets are. The static website endpoint can't find a blob at that path, so it sends the configured 404 document, index.html, with HTTP status 404. The browser shows the HTML anyway, because it renders a page whatever its status, and loads the JavaScript bundle. The app's client-side router reads the address bar (/animals/3), shows the animal page and fetches animal 3 from the animals service. To the visitor it looks like a normal page. The side effect is the 404 status: a search engine or uptime checker sees 'not found' for deep links. Getting a real 200 there would need a rewrite rule (Front Door or CDN), which isn't in the project's allowance. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/03-pipeline-identity.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | Creates the managed identity if missing, gives it Contributor on the resource group only (retried a few times, because a new identity takes a moment to be visible), and adds two OIDC trust entries for `main` only: by repository name and by numeric IDs from the GitHub API. Never run by me; shellcheck clean. | With OIDC, GitHub gives each workflow run a signed token whose subject says where it comes from. A push to main gets repo:<owner>/<repo>:ref:refs/heads/main, while a pull request gets repo:<owner>/<repo>:pull_request. Azure exchanges a token only if its issuer, audience and subject exactly match one of the identity's federated credentials, and both entries end in :ref:refs/heads/main. So when a PR workflow calls azure/login, Microsoft Entra refuses (AADSTS70021, 'No matching federated identity record found'), the login step fails and the job never gets Azure access. That's what you want. Code in a pull request hasn't been reviewed or merged and could be anyone's. If it could sign in as the pipeline identity, it could change or delete everything in the resource group with Contributor. Only code that has reached main, and passed the gates, can touch Azure. The second entry uses GitHub's numeric repository and owner IDs, which don't change and can't be re-used if the repository is renamed or the name is taken by someone else. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/04-github-settings.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | Sets the five variables, stores the three Azure IDs as secrets (piped in, never on the command line), and asks at a hidden prompt for each password secret not set yet. Stripe stays optional and is left out. No secret value is in the file. Never run by me; shellcheck clean. | Command-line arguments aren't private. While gh runs, anyone on the machine can read its full command line (ps, /proc/<pid>/cmdline). It can end up in shell history if typed, and set -x tracing would print it into a log. With --body "$value", the secret would be exposed in all of those places. Piping it in means gh reads the value from standard input, which none of those show. printf '%s' is used rather than echo because echo adds a newline at the end, which would be stored as part of the secret and make an ID or password silently wrong. echo can also interpret backslashes or a leading -n depending on the shell. printf '%s' sends exactly the bytes of the value. The script has no secret written in it either: password secrets are asked for at a hidden prompt. |
| 2026-11-28 / `docs/deployment-docs` `infra/bootstrap/05-professor-reader.sh` | Claude Code (Opus 5.5) | Task 3 of the day's prompt | Accepted | Gives Reader on the resource group to two addresses supplied at run time as `PROFESSOR_EMAIL_1` and `PROFESSOR_EMAIL_2`; without both it stops before calling Azure (checked). No address is written in the repository. Never run against Azure by me; shellcheck clean (it caught an apostrophe that broke the error message's quoting). | Least privilege: the professors need to see this project's resources and nothing more. Reader on the subscription would show every resource in the subscription, including other resource groups and projects. Reader on the resource group limits them to snsour-ieu2024's group. Even there, Reader is read-only on the management side. They can view the resources and their settings (Container Apps, revisions, scaling, the SQL server, the storage account, firewall rules), but they can't create, change, restart, scale or delete anything, or assign roles. Reader also can't run actions that return secrets. That means no storage account keys, no Container Apps secret values (listSecrets), no connection strings. It gives no data-plane access either: no SQL login, so no rows in the databases, and no permission to read blobs, so not the tfstate contents. The addresses are given at run time so no email address is committed, and the script stops before calling Azure unless both are set. |
| 2026-11-28 / `docs/deployment-docs` `system.schema.json` | Claude Code (Opus 5.5) | "wait before is it consistent w this or does this task have nothing to do w thid" (with the course's `system.schema.json` attached), then "Yes, on this branch" | Accepted | Checked `system.yaml` against the course's schema: one error, three services where it allows two. Also found the repository's copy had been rewritten on 2026-11-19 and had lost about 20 of the course's rules (name patterns, `https://` for `public_url`, `PORT` and `DATABASE_URL` required, `timeout_s` at most 30), so CI accepted things the course's file rejects. Replaced it with the course's file, changed in one rule only, `maxProperties` from 2 to 3, with the reason in the rule's description (ADR-6). `system.yaml` passes, a fourth service is rejected, and the contracts check passes. | JSON has no comment syntax, but JSON Schema has the description keyword. It's an annotation that validators ignore and that people and editors display. The changed rule keeps maxProperties: 3, and its description says maxProperties is 3, not 2, because this system has three feature domains and one service per domain (ADR-6). Anyone reading the schema sees the reason right next to the one line that differs from the course's file. If someone added a fourth service to system.yaml, check_contracts.py's jsonschema validation would fail on the services object with an error that it has too many properties (more than 3). The script would exit non-zero, the Contracts job would fail, and cd.yml wouldn't deploy. The row records this was checked: a fourth service is rejected, while the real three-service file passes. |
| 2026-11-28 / `feat/dast` `security/dast.py`, `security/tests/test_dast.py`, `docs/security/dast.md` | Claude Code (Opus 5.5) | The day's prompt, Task 2: DAST. Full prompt: [the prompt for 2026-11-28](#prompt-for-2026-11-28-verbatim). | Accepted | A hand-written dynamic scanner, standard library only, in the style of `sast.py`: a registry of 9 service checks plus the website CSP check, a frozen `Finding`, an injected transport (`http.client`, no redirects followed), exit codes 0/1/2. Staff routes come from the OpenAPI files (`security: [{staff: []}]`), 11 for animals. Read only by default: the one sending function refuses a state-changing request without `--allow-state-changing`. The wrong-password budget (1 per service) lives in the only class that can send a credential, with a test that a full run sends exactly one per service. 78 tests run each check against an in-process fake service, good and bad; scanner coverage 99%. Real local runs: in CI mode it found a real bug (a null character in a public form gave a 500, because pymssql cuts the SQL text at it), fixed in the next row; then 0 findings in CI mode (442 requests) and read only (412). The Azure section of `dast.md` is left for my own run. | A spent budget means the scanner has a bug: some code is trying to send more wrong passwords than it's allowed. Raising ToolError (exit code 2, 'the tool failed', not 'findings') stops the run loudly so the bug gets fixed. Skipping quietly would hide it. The check that wanted the request would silently not run, and the report would still look complete and clean, which is false confidence. The budget exists because on the live site every wrong staff password is real. It counts against the real limit of 5 per 15 minutes per address per service, and it writes a security event. If a later change called send_wrong twice, or in a loop, without a hard stop, a scan against Azure could use up the limit and lock that address out of staff login for 15 minutes. That could be the student's own address or an office shared with staff. It would also fill the security log with what looks like an attack. Keeping the budget inside the only class that can send a credential, and raising when it's spent, makes 'exactly one wrong password per service' something the code enforces and a test proves. |
| 2026-11-28 / `feat/dast` `services/*/models.py` and their tests | Claude Code (Opus 5.5) | Task 2 of the day's prompt ("If the scanner finds a real problem in a service, fix it if the fix is small") | Accepted | Each service's text check (`_text` in animals and enquiries, `_optional_text` in donations) now refuses a null character with a 400 instead of letting it reach the database, where pymssql cut the SQL text short and SQL Server answered error 105, "Unclosed quotation mark". One test per service; coverage still 100% in each (animals 339, donations 413, enquiries 157 passed). Found by the DAST run at 18:26 UTC, clean again at 18:33. | Parameterised doesn't mean the values travel separately here. pymssql doesn't use server-side parameters. It quotes and escapes each value and pastes it into the SQL text on the client, then sends one finished string to SQL Server through FreeTDS's C library. C strings end at the first null character (\0). So a \0 inside a form field cut the SQL text off in the middle of a quoted value, and SQL Server received a statement with an unclosed quote: error 105, 'Unclosed quotation mark', which became a 500. It couldn't be exploited for injection, because the text is only cut short, never extended, but anyone could crash the request. SAST didn't notice because it reads our source code, and the code did the right thing: execute(sql, params) with placeholders. There was no pattern to flag. SCA didn't notice because it only reports known, published vulnerabilities in package versions, and this is how the driver behaves, not a recorded advisory. Only sending unusual input to the running system, which is what DAST does, showed it. The fix refuses \0 with a 400 in each service's text check, before it reaches the database. |
| 2026-11-28 / `feat/dast` `.github/workflows/scanners.yml` (job `dast`) | Claude Code (Opus 5.5) | Task 2 of the day's prompt | Accepted | A `dast (security/dast.py)` job after `scanner-tests`: builds the three images from their Dockerfiles with compose, scans with `--allow-state-changing --check-recovery` and the right staff password, prints the service logs only if something failed, and always deletes the stack with its volumes. Pinned actions, `contents: read`, nothing from the event in `run:`. `cd.yml` already waits for every job in this workflow. actionlint and zizmor clean; it has not run on GitHub yet. The job name to add to the required checks is `dast (security/dast.py)`. | if: success(), which is the default, runs a step only if every step before it succeeded. A failed scan or a failed build is exactly when the logs step (if: failure()) runs, and with success() the tear-down would be skipped in exactly those cases. The compose stack, with SQL Server, the three services and their volumes holding the run's data, would be left running. On a GitHub-hosted runner the machine is thrown away after the job, which hides the problem, but within that job, or on a self-hosted runner or a local re-run, the leftover containers would hold ports, memory and disk. The next run would start against an old database with migrations already applied and old rows, so its results wouldn't be clean or reproducible. if: always() runs the tear-down after success, failure and cancellation, with -v so the volumes go too. Showing logs only on failure keeps the normal log short while still giving what you need to debug a failure. |
| 2026-11-28 / `feat/dast` `.github/scripts/dast-env.sh` | Claude Code (Opus 5.5) | Task 2 of the day's prompt | Accepted | Makes up the job's eight values (SQL sa and three database passwords, the staff password twice, a fake Stripe test key and webhook secret), masks each with `::add-mask::` before writing it to `$GITHUB_ENV`, letters and digits only, starting `Aa1` for SQL Server's complexity rule. Stops if run outside Actions. shellcheck clean; dry-run checked. | GitHub only hides a value in the logs once ::add-mask:: has registered it. From then on, every occurrence in later output is replaced with ***. Anything printed before that, for example by a command that echoes, set -x tracing or an error message, would appear in plain text in a log that everyone with read access can see, and on a public repository that's everyone. So the script registers each made-up value first and only then writes it to $GITHUB_ENV for later steps. A made-up sk_test_ key is safe because it isn't connected to any Stripe account. It's just a string with the right format so the donations service starts and the scan can reach its Stripe paths. Leaking it gives nobody access to anything. A real key, even a test-mode one, unlocks a real Stripe account's API: customer data and creating or refunding payments (charges with real money if it were a live key). It would have to live in a proper secret store and would trigger secret scanning. The values are letters and digits only and start Aa1, so they meet SQL Server's password complexity rule. |
| 2026-11-28 / `feat/dast` `security/dast.compose.yml` | Claude Code (Opus 5.5) | Task 2 of the day's prompt | Accepted | A compose override for the scan only: the public form limit becomes 3 per 5 seconds, so the scan finds its 429 quickly and the odd-input check waits seconds, not minutes. The staff password limit keeps its real values on purpose. Same images, same Dockerfiles; no secret in the file. | The scan is meant to check the configuration that actually runs in production. The form limit was lowered (3 per 5 seconds) only to save time. It's the same limiter code, and the scan just needs to see a 429 quickly instead of waiting minutes. The staff password limit is the security control the scan is there to confirm. With its real values (5 per 15 minutes), the scan's wrong-password check runs against the actual settings: they're accepted at start-up (a nonsense value stops the start), the wrong attempt is counted before the password is checked, and the answer is a no-store 401 with a security event. If RATE_LIMIT_STAFF_AUTH_MAX were 1000, a clean scan would only prove that a limiter allowing 1000 guesses works. It would say nothing about the deployed limit, and a mistake that broke the real values could pass unnoticed. It would also hide what the one-wrong-password-per-service budget protects against: in production, a few extra guesses cause a lockout. |
| 2026-11-28 / `docs/adr-10` `ADR.md` | Claude Code (Opus 5.5) | The day's prompt, Task 4: ADR-10 and the ADR-9 line. Full prompt: [the prompt for 2026-11-28](#prompt-for-2026-11-28-verbatim). | Accepted | ADR-10 records individual staff accounts as the thing deliberately not built, written from the code: one shared password in an identical `security.py` per service, constant-time comparison, 503 when unset, 5 wrong passwords per 15 minutes per address, security events with no identity, `no-store` on staff answers. It lists the costs (no name on a reversal or decision, rotation means redeploying, no per-person lockout, one leak is full access), the triggers for building accounts, what building them takes, and why Front Door and Redis were not built instead. ADR-6 keeps its text; its status now says its staff-token part is superseded by ADR-10. The ADR-9 line was read from GitHub with `gh api` (ruleset `protect-main`: pull request, no force push or deletion, nine required checks), which also showed SCA, DAST and Trivy are not required checks and squash merges are allowed. | 1) Treat it as compromised right away, wherever it leaked, and generate a new strong random password with a password manager or openssl rand. Never paste it into chat, a commit or a command line. 2) Replace the GitHub Actions secret for the staff password (gh secret set through stdin as in Q59, or Settings, Secrets). The pipeline passes it to Terraform as TF_VAR_ and Terraform puts it into each Container App's secret. 3) Deploy a new commit: merge a change to main through a pull request (protect-main allows nothing else). Don't just re-run CD on the same commit. That keeps the same image tag, and changing only a secret's value may not restart the running replicas, so they could keep the old password until they happen to restart. A new commit means a new image tag, so each app gets a new revision that starts with the new secret. 4) Verify: CD's health polling passes, then log in to the staff portal and do one staff action on each service (animals, donations, enquiries) with the new password. Check the old password gets 401 on all three. 5) Tell staff the new password through a safe channel. 6) Look at what happened while it was exposed. Security events show wrong-password and staff activity by time, though not by person, since there are no accounts. Check the ledger for unexpected reversals (correct any with a compensating row), the decisions on adoption and foster requests in the animals service, and enquiries marked handled that shouldn't have been. 7) If it leaked into the repository, it's still compromised even after removal, and gitleaks should confirm nothing else leaked. If it can't wait, do steps 2 and 3 at once: rotate the secret and deploy straight away. The old password keeps working until the new revision is live. |
| 2026-11-28 / no branch, Dependabot pull requests | Claude Code (Opus 5.5) | The day's prompt, Task 5: list Dependabot's pull requests, keep any that fixes a HIGH or CRITICAL finding, give one command to close the rest. Full prompt: [the prompt for 2026-11-28](#prompt-for-2026-11-28-verbatim). | Accepted | 19 open (#35 to #53). Our SCA, run fresh on each service's full dependency set and the website lock file, reports nothing at HIGH or above (flask 3.1.0 and pytest 8.3.4 have LOW and MEDIUM only). Trivy does: 5 fixable HIGH in each image's Debian packages (libpam CVE-2025-6020, libzstd1 CVE-2026-124851), which has failed `security.yml` on every push today and the CD run on `main` at 17:22 UTC, so `main` has not deployed since. No Dependabot pull request fixes them: the Python 3.15 base image bumps (#35 to #37) fail Trivy the same way, and the pinned 3.13.18 tag has no newer build. So none is kept open; all 19 are closed with one loop. Nothing was closed by Claude. | sca.py only knows about application dependencies: the Python packages installed from each service's requirements.txt, in an isolated environment, and the npm packages in the website's lock file. It asks OSV about those PyPI and npm packages. libpam and libzstd1 are Debian operating-system packages inside the base image, installed with dpkg and listed in the image's own package database. They aren't in any requirements file or virtual environment, so they're outside what sca.py looks at. Trivy scans the built image, including its OS packages, which is why it saw them. A new HIGH can appear on a commit that changed no Dockerfile because a scan's result depends on two things: the image's contents and the vulnerability database it's compared against. The base image is pinned by digest, so its packages didn't change. But Trivy downloads a fresh database on every run, and on that day Debian published fixes (making them 'fixable') for CVEs in those package versions. The same image went from passing to failing overnight, and every push and the CD run on main failed until the base image changed. |
| 2026-11-28 / `chore/alpine-base-images` `docs/security/scan-results.md`, `docker-compose.yml` | Claude Code (Opus 5.5) | "shouldnt we change debian to apache or smth lighter", then "the prof said in class its better to use alpine", then "Yes, switch to Alpine" | Modified | First advised a targeted Debian package upgrade for the deadline, warning that Alpine's different C library could force compiling `pymssql`. On the professor's recommendation, checked instead of assuming: every requirement has a ready-built Alpine (musllinux) wheel, `pymssql` and Pillow included, so Alpine needed only two lines per Dockerfile. Measured with CI's Trivy 0.76.2: Debian images 307 to 341 MB with 5 fixable HIGH (the gate) and 46 HIGH/CRITICAL in all; Alpine images 157 to 190 MB with 0 and 0. Conftest 18/18, Trivy config clean, encrypted connection from the Alpine image to SQL Server confirmed (`encrypt_option TRUE`), compose stack healthy, DAST in CI mode found nothing new. Results recorded in `scan-results.md`; one stale comment in `docker-compose.yml` corrected. Not yet run on Azure. | They came from the base image's Debian bookworm packages, not from anything in the commit. The pinned python:3.13.18-slim-bookworm image still had the same libpam and libzstd1 versions. What changed was the vulnerability database: Debian published fixed versions for those CVEs, so Trivy now counted them as fixable HIGH and the gate failed. No newer build of that tag existed to pick up the fixes. Moving to Alpine is a fix and not hiding because the gate itself didn't change. It's the same Trivy (0.76.2), the same severities and the same 'fail on fixable HIGH and CRITICAL', with nothing added to an ignore list. The vulnerable packages simply aren't in the new image. Alpine uses musl and a much smaller set of packages, so the images went from 307–341 MB to 157–190 MB. Trivy, using Alpine's own security database, reports 0 HIGH/CRITICAL in total, not just 0 fixable (down from 46 in all on Debian). That's less code to attack, not a quieter scanner. Function was checked too: Conftest 18/18, an encrypted connection from pymssql on Alpine to SQL Server (encrypt_option TRUE), the compose stack healthy, and DAST finding nothing new. |
| 2026-11-28 / `chore/alpine-base-images` `services/animals/Dockerfile` | Claude Code (Opus 5.5) | as above | Accepted | Base image `python:3.13.18-slim-bookworm` replaced by `python:3.13.18-alpine`, pinned by its multi-platform index digest, with the reason in the comment above `FROM`; `useradd --create-home --uid 10001 app` replaced by Alpine's `adduser -D -u 10001 app`. Same Python, same non-root user, no pip. Built and scanned locally: 0 HIGH/CRITICAL. | The digest (@sha256:...) names the exact image content, here the multi-platform index that points to the amd64 and arm64 images. A tag is only a movable label. If Docker Hub re-pushed python:3.13.18-alpine tomorrow, for example rebuilt with patched Alpine packages, the tag would point to a new digest. Our builds wouldn't change. Docker pulls by digest, so every build still gets exactly the image that was tested and scanned. Results stay reproducible, and nobody can swap the base image under us. What would change: Dependabot's docker update would notice the tag's new digest and open a pull request to move to it, so the update arrives as a reviewed, tested change. Until we merge it, we don't get the rebuild's fixes, and as new CVEs are published, Trivy's view of our pinned image can get worse (as happened with Debian in Q68). The tag in the FROM line is kept for people and Dependabot. The digest is what Docker actually uses. |
| 2026-11-28 / `chore/alpine-base-images` `services/donations/Dockerfile` | Claude Code (Opus 5.5) | as above | Accepted | Base image `python:3.13.18-slim-bookworm` replaced by `python:3.13.18-alpine`, pinned by its multi-platform index digest, with the reason in the comment above `FROM`; `useradd --create-home --uid 10001 app` replaced by Alpine's `adduser -D -u 10001 app`. Same Python, same non-root user, no pip. Built and scanned locally: 0 HIGH/CRITICAL. | Alpine's adduser is BusyBox's version, which uses different flags from Debian's useradd. -D means 'don't assign a password'. The account has no password, so nobody can log in with one, and the command doesn't stop to ask for one. Without -D it would prompt interactively and the docker build would hang or fail. BusyBox adduser creates the home directory (/home/app) by default, so it doesn't need an equivalent of --create-home. The uid stays 10001 so nothing else has to change: the image's USER app, any files or volumes owned by that uid, and the Conftest rule that the last USER isn't root all behave as before. A high uid like 10001 is also chosen so it doesn't clash with a real user on the host. If someone ever escaped the container, they'd land as an unused, unprivileged uid, not as an existing account. |
| 2026-11-28 / `chore/alpine-base-images` `services/enquiries/Dockerfile` | Claude Code (Opus 5.5) | as above | Accepted | Base image `python:3.13.18-slim-bookworm` replaced by `python:3.13.18-alpine`, pinned by its multi-platform index digest, with the reason in the comment above `FROM`; `useradd --create-home --uid 10001 app` replaced by Alpine's `adduser -D -u 10001 app`. Same Python, same non-root user, no pip. Built and scanned locally: 0 HIGH/CRITICAL. | pip install compiles nothing because every requirement, including pymssql and Pillow, has a ready-built musllinux wheel, a binary package made for Alpine's musl C library. If pymssql had no such wheel, pip would fall back to the source distribution and try to build it. That needs a C compiler and headers (gcc, musl-dev), Cython, and the FreeTDS and OpenSSL development packages, and python:alpine has none of them. The build would fail with a compiler or missing-header error (for example "command 'gcc' failed" or sybfront.h not found), the image wouldn't build, and CI would go red. To make it work you'd have to apk add build-base freetds-dev and similar, ideally in a separate build stage with only the runtime FreeTDS library copied to the final image. Builds would be slower, the image bigger, there'd be more packages for Trivy and more things that can break. That was exactly the risk the AI first warned about before checking that the wheels exist. |
| 2026-11-29 / `feat/dast-wake-each-service` `security/dast.py`, `security/tests/test_dast.py`, `docs/security/dast.md` | Claude Code (Opus 5.5) | Pasted the first Azure DAST output (2 findings, both `enquiries dast-unreachable ... TimeoutError`), then "Yes, fix and rerun" | Accepted | Diagnosed the two findings as a scanner gap, not a site problem: `--wait-ready` only waited at the start, and enquiries, with no traffic for about ten minutes while animals and donations were scanned, scaled to zero (the Container Apps default is five idle minutes), so its first two checks hit a cold start and timed out. The scan now waits for each service just before its own checks; one that never wakes is reported and skipped, and the scan goes on. Three new tests, using a scripted transport and a fake clock, no sleeps; 312 scanner tests pass, coverage 99%, SAST 0. The first run's output is kept as evidence. | Container Apps scales to zero. With min_replicas = 0, after a stretch with no HTTP traffic (the default cooldown of 300 seconds, the 'five idle minutes'), the platform removes the replica. The next request starts a new one, a cold start: starting the container, running migrations, logging in to the database, maybe also resuming a paused database. That takes long enough that the scanner's first checks timed out. Docker Compose has no autoscaler. Containers keep running until you stop them, so locally all three services were always warm, however long the scan spent on animals and donations. The Terraform setting that decides this is min_replicas = 0 in infra/container_apps.tf (with max_replicas = 1 and the HTTP scale rule). Setting min_replicas = 1 would keep each app warm, but it would cost money continuously, outside the brief's free allowance. So the fix was in the scanner: it now waits for each service just before that service's own checks, and reports and skips one that never wakes. |
| 2026-11-29 / PR #70 `docs/dast-azure-evidence` `docs/security/dast.md`, `docs/evidence/2026-11-28-dast-manual/` | Claude Code (Opus 5.5) | My three Azure DAST outputs and screenshots, pasted as they finished; "did u save the studd that needs to be saved i sent u check that everything is saved" | Accepted | I ran the scanner against Azure three times; the AI read each result, checked the live services, and wrote it up. Run 1 (2 findings, 397 requests): enquiries had scaled to zero while the scan spent ten minutes on the other two services, a gap in the scanner fixed in #69. Run 2 (3 findings, 398 requests): two timeouts on the animals form and one 500 on `GET /api/donations/impact?status=%00`; re-tested by hand within minutes, none reproduced (the impact request answered 200 in 0.7 s, every odd form body 400 or 415 in under 0.2 s). Run 3, animals and donations only: 0 findings, 332 requests. Recorded as transient, most likely a brief database or platform stall, which could not be confirmed because Container Apps keeps a container's log only while it runs. Every check passed on every target in at least one run. One new limitation written down: a database error on a connection already open reaches the visitor as a 500, not a 503. The AI also saved my screenshots and its re-test results into the evidence folder, which existed only in the chat. | Deleting them would be cherry-picking. A scan report is evidence, and keeping only the runs that came out clean would make the write-up look better than what actually happened. A failure that doesn't come back is still something that happened. It might be a rare real problem, and hiding it would also hide the one new limitation it revealed: a database error on a connection that's already open reaches the visitor as a 500, not a 503. So the findings stay, labelled for what they are. The evidence for calling them transient: they were re-tested by hand within minutes and none reproduced. The same GET /api/donations/impact?status=%00 answered 200 in 0.7 s, and every odd form body got 400 or 415 in under 0.2 s. Run 3 had 0 findings in 332 requests with no code changed in between. Every check passed on every target in at least one run. And the shape of the failures (two timeouts and one 500) fits a brief database or platform stall, not a code path that's wrong. The write-up says 'most likely' and not 'confirmed', because Container Apps keeps a container's log only while it runs, so the stall couldn't be seen directly. That's being honest about what can't be proved. |
| 2026-11-29 / no branch, production settings (Stripe dashboard, GitHub secrets, CD run 46204740752) | Claude Code (Opus 5.5) | "what do i need to do to get the stripe to work now that the website is deployed", then questions on each Stripe screen, then "how do i redeploy" | Accepted | Card donations were off in production because GitHub had no Stripe secrets. The AI walked me through the Stripe test-mode setup: an event destination with the Snapshot payload style (the webhook handler reads the full Checkout Session from the event; Thin would carry only a reference), only `checkout.session.completed`, destination type Webhook endpoint at the donations service's `/api/donations/stripe/webhook`; I set `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` with `gh secret set` at hidden prompts. Because the last deploy had run before the secrets existed, it had me re-run that CD run, so Terraform passed the keys to the donations app as Container Apps secrets. Verified: checkout went from 503 (payments off) to 400 on an empty body; my test payment with card 4242 reached the thank-you page; the ledger went from 90.000 to 99.997 JOD (medical fund 25.000 to 34.997, 3 donations). No code changed. | Re-running a CD run uses the same commit and the same image tags, but it reads the GitHub secrets as they are when the re-run starts, not as they were the first time. The first run had happened before STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET existed, so Terraform had deployed the donations app without them. On the re-run, the pipeline passed them in as TF_VAR_ values, Terraform saw a difference and added them to the donations app as Container Apps secrets, referenced by secret_name. The keys were new to the app's configuration, not just a changed value, so the app's container template changed and a new revision started with them. That was confirmed from outside: checkout went from 503 (payments off) to 400 on an empty body, and a test payment with card 4242 reached the thank-you page and the ledger. With only one of the two set, nobody could pay, and two separate checks make sure of that. The secret key is what creates Checkout sessions, and the webhook secret is what verifies that a webhook really comes from Stripe, so one without the other is useless. First, Terraform only passes the Stripe secrets when both are set (infra/container_apps.tf line 36: stripe_secret_key != "" && stripe_webhook_secret != ""), so with one missing the app gets neither. Second, even if the app got only one, services/donations/app.py line 155 turns payments off when either is missing (if not key or not webhook_secret). Checkout then answers 503, the same 'payments off' state as before the keys existed, rather than taking money it can't record. |
| 2026-11-29 / `docs/report` `docs/report-assignment-2.md` sections 1 to 3 | Claude Code (Opus 5.5) | The day's prompt, Task 1: the Assignment 2 report. Full prompt: [the prompt for 2026-11-29](#prompt-for-2026-11-29-verbatim). | Accepted | Read the brief first (section 8b: 4 to 5 pages, the diagrams and evidence it lists) and posted a checklist. The Assignment 1 report is kept untouched; the new report reuses only its problem paragraph, in my wording. Section 2 describes the three services, the browser calling each, `config.js` from Terraform, one worker with four threads, the two calls across the seam (the earmark check always fresh, the batched names cached 5 minutes) and partial failure, with the local screenshot of the homepage when animals is stopped as Figure 3. Section 3: one database per service, the migration runner, and migration 003 on Azure with the log line, the before and after table and the reversal as a compensating row, all taken from `docs/evidence/`. | Nothing in the database stops it, because the donations and animals data are in different databases. The protection is the earmark check at write time. Before a donation with an earmark is recorded, the donations service asks the animals service directly, through its uncached HttpAnimalDirectory, whether that animal exists. If it doesn't (a 404), the donation is refused. If the animals service can't be reached, a staff donation gets a 503 and is not recorded, while a checkout or webhook is recorded with the earmark marked unverified so the money isn't lost (ADR-6). Through the app, it can only still happen one way: a checkout or webhook arrives while the animals service is down, so the earmark is saved unverified and may point at an id that doesn't exist. That's why it's flagged for staff to check, and the staff list shows an unknown id as a plain #id because the name lookup finds nothing. An animal can't disappear later. The animals service has no delete endpoint (no delete: in its openapi.yaml, no DELETE FROM animals in the code). Animals only change status, to adopted for example, and are never removed, so an earmark that was valid stays valid. The only other way would be someone editing the database by hand, which nothing in the app does. This is the integrity-at-the-seam trade-off ADR-7 records. |
| 2026-11-29 / `docs/report` `docs/report-assignment-2.md` section 4 | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | The pipeline and deployment, checked against the workflows and ADR-9: five workflows on every push, the protect-main ruleset with 17 required checks, cd.yml's `needs:` on all five, SHA-tagged images, OIDC, the five-minute health check. The failed run and its fix were read with `gh` rather than from memory: run 46170175232 failed on Trivy's 5 HIGH in Debian packages (libpam, libzstd1) with no Dockerfile changed; run 46180109289 deployed the Alpine images. Also states the one difference from the brief: the databases are not on the free offer. | Flaky means the same input gives a different result by chance, and re-running makes it pass. That isn't what happened. Trivy compares the image against a vulnerability database it downloads fresh on every run. The base image was pinned by digest, so its packages hadn't changed. But Debian had just published fixed versions for CVEs in two of them (libpam, CVE-2025-6020, and libzstd1). From that moment the same packages counted as 5 fixable HIGH findings, which is exactly what the gate is set to fail on. Every re-run would have failed the same way until the image changed, so the result was consistent, not random. The pipeline did its job: it refused to deploy images with known, fixable vulnerabilities, even though our own code hadn't changed, and Azure kept running the last good version meanwhile. The fix was a real change, not a re-run: moving the base images to Alpine, which doesn't contain those packages. Run 46180109289 then passed the same unchanged gate and deployed. |
| 2026-11-29 / `docs/report` `docs/report-assignment-2.md` section 5 | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | Cold starts, DAST and Stripe in a page. The prompt's 47 s worst case is not recorded anywhere in the repo, so the report uses the measured 51.6 s from `retest-after-run2.txt` instead and said so. Cold-start numbers are copied from `ui/src/net/timing.js` (90 s window, 15 s attempts, backoff 0.5 to 5 s, earmark tried 3 times, Retry-After at most 20 s). DAST: the local null-character bug and the three Azure runs. Stripe is called test mode on the deployed site, never live. | client.js handles writes differently from reads. A read (GET) is safe to repeat, so it's retried with backoff for up to 90 s. A write is sent only once, because the browser can't tell 'never arrived' from 'arrived, but the answer was lost'. If the service hasn't answered in the last 5 minutes, client.js first wakes it through /health, which is a read and can be retried freely. Then it sends the write once, with a 30 s timeout. 401, 429 and 500 are never retried. The one retry a write does get is the earmark check being unavailable (up to 3 tries in total, waiting what Retry-After says or 5 s, never more than 20 s). That's safe because the service's answer says definitely that nothing was recorded. If the outcome stays unknown (a timeout or a dropped connection after the write was sent), the page doesn't pretend either way. It says 'We could not confirm that went through', and for staff money records it points them to the donations list to check whether the record is there before trying again. For checkout, this means one click can't quietly become two Stripe sessions. |
| 2026-11-29 / `docs/report` `docs/report-assignment-2.md` sections 6 to 8 | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | The backend components table maps the slides' areas to what was built, with the file, or to the brief's section 1c and ADR-10 where something was deliberately not built. Follow-ups read from the code and runs: the nine actions behind the Node 20 warning, taken from the CD run's annotations (no deadline date is in the annotation, so none is given); the 500 for a database error on an open connection, confirmed in `app.py` and `ui/src/net/classify.js`; staff accounts pointing to ADR-10. The AI disclosure adapts my Assignment 1 statement. | classify.js counts a 502, 503 or 504 as 'waking' only when it comes from the platform and doesn't carry a JSON error from our service. A 500 isn't in that list at all, so it's classified as a plain failure and never retried. That's the line that decides it: the waking test checks for 502/503/504 without our service's JSON error body. Changing the service to answer 503 wouldn't be enough on its own. Our service's 503 comes with our JSON error body, and classify.js deliberately reads a 503 with our JSON error as 'the service answered', not 'the platform is waking it'. That's how it tells the earmark check being unavailable apart from a cold start. So a database 503 from our own code would still not be treated as waking, or would be confused with a different case. It would need a change on both sides: the service sends a 503 with its own error code (for example 'database unavailable', with Retry-After), and classify.js recognises that code and treats it as worth waiting for, with tests for both. The service side also has to be sure nothing was written before it says 503, so retrying is safe. |
| 2026-11-29 / `docs/report` `docs/diagrams/*.svg` | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | Four diagrams as plain SVG source: before and after architecture, the databases per service, the deployment with every Azure resource named, and the pipeline. Each has a title and description for screen readers. Checked by looking at the rendered page, which found labels crossed by arrows and text running out of boxes; both fixed (a halo behind the labels, lines split). | That's the one-direction rule from ADR-6 and CLAUDE.md: calls across the seam only go from donations to animals, never back. The donations service depends on animals for the earmark check and the batched names, and animals depends on nothing. If animals started calling donations, the services would depend on each other in a loop. Neither could be started, tested or reasoned about without the other, and the brief's warning about a misplaced seam would apply. Failures would spread both ways: today the animal pages keep working when donations is down, and that would stop being true. Cold starts would chain, because waking one could have to wait on waking the other, and with both on 2-second deadlines they could time out on each other. A request could even go animals to donations and back to animals. It would also break the contract: system.yaml lists only donations calling animals, so the contract check would fail in CI until the new call was declared. And it would be a sign that some data or rule sits in the wrong service. |
| 2026-11-29 / `docs/report` `docs/build_report.py` | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | The report's build, standard library only: the markdown subset to the print HTML with the SVGs inlined (ids made unique per figure), then headless Chrome prints the PDF, the same approach as Assignment 1. It refuses to build the final PDF while any `TODO-EVIDENCE` marker is left (markers inside HTML comments ignored) and, if pypdf is installed, fails over 5 pages or on a font that is not embedded. Chrome stores the Inter web font as Type 3 fonts, glyphs drawn inside the PDF, so the check counts those as embedded. Draft builds go to `--draft PATH`. | Remembering is a manual step, and manual steps get skipped, especially at the deadline, which is exactly when the final PDF gets built. A placeholder that slips through means submitting a report that says TODO where the evidence should be, and that's visible to whoever grades it. A check in the build runs every time, costs nothing and can't be forgotten. It's the same idea as the CI gates: the rule is enforced by the tool, not by memory. It also doesn't get in the way of working. Draft builds go to --draft PATH and are allowed with markers, so only the final build is strict. Markers inside HTML comments are ignored, so a note to yourself doesn't block the build by mistake. The same script also checks the page limit (5) and that fonts are embedded, which are the other things easy to get wrong at the last minute. |
| 2026-11-29 / `docs/report` `docs/evidence/2026-11-29-stripe-test-mode/` | Claude Code (Opus 5.5) | Task 1 of the day's prompt | Accepted | My two screenshots from the night (the thank-you page and the homepage at 99.997 JOD) cropped to the page, leaving out the browser tabs and the taskbar. The README records the setup, the secrets' dates from `gh secret list` (never their values), the re-run CD link, and the before and after total, with the earlier 90.000 JOD taken from the migration evidence rather than from the live ledger. The checkout's 503 before the keys is stated as the designed behaviour, not as something captured. Stripe's 200 delivery screenshot is still mine to add. | Because there's no captured evidence of it. The evidence folder holds screenshots and logs from the live site, and none of them shows the checkout answering 503 before the keys were set. Writing 'it answered 503' in an evidence README would claim something that the folder doesn't back up. What can be stated honestly is that the 503 is the designed behaviour: the donations service answers checkout with 503 when payments are off, which is in the code and its tests. The README keeps the two kinds of claim apart: what was measured and captured (the thank-you page, the homepage at 99.997 JOD, the secrets' dates, the re-run CD link) and what the code is designed to do. That's the same rule as the earlier 90.000 JOD figure, taken from the migration evidence and not from memory of the live ledger. A reader, or the professor at the comprehension check, can then see exactly which statements rest on proof and which on design. |
| 2026-11-29 / `docs/readme-final` `README.md` | Claude Code (Opus 5.5) | The day's prompt, Task 2: final numbers and the clean-clone check. Full prompt: [the prompt for 2026-11-29](#prompt-for-2026-11-29-verbatim). | Accepted | Re-ran every suite at `5c235bb`: animals 339, donations 413, enquiries 157 (each 100%), the scanners 312 (99%), the website 33; SAST 0; SCA against OSV, nothing at HIGH or above. Waited for port 8080 to be free instead of overriding it, then cloned `main` (`5e99647`) into an empty folder and followed only the README: compose up healthy in 47 s with cached layers, every `/health` 200 with `db: ok`, every migration applied once, partial failure checked by stopping animals, the same test numbers in the clone, then everything torn down. That run found two README gaps, fixed: the Tests section never said to install the requirements or where its SQL Server on port 1434 comes from, and the partial-failure paragraph described the site before the cold-start banner. Task 3 (UI polish) was not started: it was past 20:30, and the prompt says not to start it after 21:00. | The version comes from the image build. Each Dockerfile has ARG GIT_SHA (placed below the dependency install so it doesn't break the cache, Q28), with dev as the default, and passes it into the app's environment. /health reports that value. In CI and CD, the image build passes the commit SHA as the GIT_SHA build argument, so the images in GHCR, tagged with that SHA, report the exact commit on Azure. In the clean clone, docker compose does pass it: GIT_SHA: ${GIT_SHA:-dev} (docker-compose.yml line 73). The shell had no GIT_SHA set, so compose used its default, dev. The Dockerfile's own default (ARG GIT_SHA=dev, line 44) is the same value, which is why both read dev. That's the honest answer for a local build: it isn't a specific released commit. On Azure, the version line in /health tells you exactly which commit is running, and it matches the image tag Terraform deployed. |
| 2026-11-29 / `feat/ui-polish` `ui/src/staff/messages.js`, `ui/src/shop/order.js`, `ui/src/staff/messages.test.js` | Claude Code (Opus 5.5) | The day's prompt, Task 3, after "dont cut ui we have time lets work on iy". Full prompt: [the prompt for 2026-11-29](#prompt-for-2026-11-29-verbatim). | Accepted | The gift shop already existed (16 products, prices from the rescue's old site) and its "Order" link already filled the contact form from the catalogue; what was missing was the staff side. Two small modules hold the rules so they can be tested: topic labels (an unknown topic shows "Message", never its own text), the Shop orders filter, the catalogue product a shop order names (exact name match only), the honest empty text, and the contact form's prefill (only an exact catalogue slug fills anything; `__proto__`, HTML and unknown slugs fill nothing). 9 new Vitest tests; the website now has 42. | Because the filter can only see what's loaded. The browser has the 50 newest messages, so 'Shop orders' shows the shop orders among those 50, not all of them. If the page didn't say so, staff could read an empty 'no shop orders' as 'there are none', when an older order might sit beyond the newest 50. Saying it keeps the empty text honest, which was one of the rules: empty states say exactly what is empty. To filter on the server instead, the enquiries service would need a topic filter on its list endpoint, for example GET ...?topic=shop_order. It would be validated against the known topics and passed as a SQL parameter in a WHERE clause, never pasted into the SQL, maybe with an index on the topic column. The endpoint would be documented in the service's openapi.yaml, with tests for the new parameter including an unknown topic, and the enquiries service would need deploying. The website would then send the topic with the request instead of filtering what it already has. That's an API change, which this branch deliberately avoided (only limit=50 was added, with no API change). |
| 2026-11-29 / `feat/ui-polish` `ui/src/pages/staff.jsx`, `ui/src/pages/about.jsx`, `ui/src/api.js` | Claude Code (Opus 5.5) | The day's prompt, Task 3, after "dont cut ui we have time lets work on iy". Full prompt: [the prompt for 2026-11-29](#prompt-for-2026-11-29-verbatim). | Accepted | The Messages tab gets an All topics / Shop orders filter, an orange Shop order badge and edge, the product's catalogue price and category under an order, `dir="auto"` on names, subjects and messages, and empty states that say what is empty. The list asks for its page size explicitly (`limit=50`), with no API change. Loading and errors are announced to screen readers, and the Reverse step now opens by naming what it reverses (number, amount, purpose, donor, date). Checked in the browser on the local stack: a real shop order through the contact form, the badge, the price line, the filter, the empty state, the Reverse step (cancelled), and no horizontal scroll at 360 px. | Because anyone can make a link with any text after ?product=. If the form copied the URL's text straight into the field, a crafted link could put misleading text in a message that staff will read as a real order. It could also insert HTML or extremely long strings, or trick a plain object lookup with names like __proto__. Looking the slug up in the catalogue turns untrusted input into a choice from our own data. Only an exact match on a known slug fills anything, and the text that's filled in ('Order: The Cat Coffee Mug') is the product's real name from the catalogue, not what the visitor typed. Unknown slugs, HTML and __proto__ fill nothing, and the tests check exactly those cases. It also makes the staff side work: because the order names a real catalogue product by its exact name, the Messages tab can match it and show the product's catalogue price and category under the order. |
| 2026-11-29 / `feat/ui-polish` `ui/src/styles.css` | Claude Code (Opus 5.5) | The day's prompt, Task 3, after "dont cut ui we have time lets work on iy". Full prompt: [the prompt for 2026-11-29](#prompt-for-2026-11-29-verbatim). | Accepted | A contrast check of the badges and text against WCAG AA (4.5:1) found two existing failures: green badge text on sage at 3.37:1 and white text on the active orange chip at 4.16:1. Two new tokens fix them with the closest passing shades, `--green-deep` (4.87:1 on sage) and `--orange-strong` (4.97:1 with white); green and orange backgrounds elsewhere are unchanged. The new Shop order badge passes at 4.79:1. | WCAG AA asks for 4.5:1 for normal-size text but only 3:1 for large text (about 24 px, or about 18.5 px bold), because big letters with thick strokes stay readable at lower contrast. Small badge text has thin strokes and few pixels per letter. It's read at a glance, often on a phone in daylight, and it's the text people with low vision or colour-vision differences struggle with first. Headings are large enough to meet the lower bar easily. The check works out each colour's relative luminance from its RGB values (gamma-corrected, then weighted 0.2126 red, 0.7152 green, 0.0722 blue) and divides the lighter by the darker, each plus 0.05. The old green badge text on sage came out at 3.37:1. That's below the 4.5:1 required for small text, so it failed (it would only pass as large text). The white text on the active orange chip was 4.16:1, also a fail. The two new tokens are the closest shades that pass, --green-deep at 4.87:1 and --orange-strong at 4.97:1. --green-deep also replaced the green text in the success messages and the checklist ticks, not only the failing badge text. What stayed unchanged are the green and orange backgrounds elsewhere. |
---

## Explanation 1: why domain branches stay open across two days

If the feature and its tests went in as separate PRs, main would contain
untested business logic between the two merges. If work stopped at that point,
through illness or the October 4 deadline, the submitted codebase would include
code with no tests, and coverage is 15% of the grade. Keeping one branch open
across two days means main only ever receives a feature together with its tests.
Every merge leaves main in a state I would be happy to submit.

## Explanation 2: why committing the built bundle is what makes React work here

The Assignment 2 deployment script runs only git clone, pip install -r
requirements.txt and python app.py. It never runs npm install or npm run build,
and the target machine may not have Node installed at all. Without a committed
static/dist, the clone would contain no HTML, CSS or JavaScript, so Flask would
start but serve nothing. Committing the compiled bundle means the frontend
arrives with the clone. Node is needed only on my machine, and only when I
change the frontend. The running application never needs it: I commit the
photograph, not the camera.

## Explanation 3: how the configuration layer works

load_config() reads os.environ once at startup. It returns a single Config
object holding host, port, data_dir and debug, with each value converted from a
string to its real type: port to an int, data_dir to a Path and debug to a bool.
The dataclass is frozen=True, so assigning to a field after construction (for
example config.port = 9999) raises an error. That matters because everything
downstream assumes the config never changes. The Database is built from
config.database_path, so if later code could reassign data_dir, the database
would still point at the old file while the rest of the app believed it had
moved. Freezing makes that bug impossible rather than just unlikely.
database_path is a @property computed as data_dir / "alrahmeh.db", so only one
line in the project knows the filename, and it can never drift out of sync with
data_dir.

create_app() accepts an optional Config (config = config or load_config()) for
testing. A test can pass Config(host="0.0.0.0", port=8000, data_dir=tmp_path,
debug=False) and get a database in a temporary folder. It never has to set
os.environ["DATA_DIR"], which would change global state for the whole test
process and could leak into later tests. This is dependency injection, and
create_app() is the composition root: the one place where concrete objects are
built and wired together.

_read_port() returns 8000 in three cases: when PORT is unset, when it is not a
number and when it is outside 1–65535. The deployment script starts the process
with nobody watching, so raising an error would turn a typo like PORT=80OO into
a dead site. Falling back keeps the app running and logs a warning with the
reason. The trade-off is that silently ignoring configuration can hide a
mistake, and if the host requires a specific port, starting on the wrong one
fails quietly instead of loudly. I chose availability because an unattended
deployment has nobody there to read a crash.

## Explanation 4: what Flask gives me over a bare WSGI application

A bare WSGI app would make me hand-write URL parsing, method dispatch, JSON
serialisation, error-to-status mapping and a test harness. Flask gives me
routing decorators, jsonify(), Blueprints (the boundary that lets each domain
own its routes without importing the other) and app.test_client(), which
exercises every endpoint without starting a server or binding a port.

## Explanation 5: the shared admin password

This stage of the project has three parts, each on its own feature branch and
merged into main through a pull request. First, I brought in shared-password
authentication for staff actions. Second, I updated the project scope to include
Stripe payments, which my professor asked for so the project can show more
SOLID principles and design patterns. Third, I built the first of the two
feature domains: animal intake and adoption. This domain gives the rescue real
animal records with a guarded placement lifecycle. Replacing the Google Forms
"Adopt Now" and "Foster Now" links with a request workflow built on these
records (`placement_requests`) is deliberately deferred to the frontend stage.

The organisation has a small team, so I chose one shared staff password over
individual user accounts. The password is read once at startup from the
`ADMIN_PASSWORD` environment variable into the application's `Config` object. A
decorator in `security.py`, `require_admin`, checks each staff request against
that stored value. Because the value is read once, changing the password means
restarting the application. Every endpoint that creates or changes data carries
this decorator.

The design fails closed. If no password is configured, staff endpoints answer
with HTTP 503 and do not allow access. There is no default password anywhere in
the code. A missing or wrong password in the request gets HTTP 401. The
comparison uses `hmac.compare_digest`, which takes the same time whether a guess
is nearly right or completely wrong. This stops an attacker from working out the
password by timing responses. `tests/test_security.py` checks all three cases:
not configured, wrong password and correct password.

**Q: Why 503 and not 401 when no password is set?** A 401 means "your
credentials are wrong, try again." When no password is configured, no
credential could ever succeed. The problem is on the server, not with the person
making the request. A 503 ("service unavailable") says exactly that: this
feature is switched off until whoever runs the server fixes the configuration.
It also makes the two failures easy to tell apart in logs. A wave of 401s
suggests someone is guessing passwords. A 503 means a setting is missing.

## Explanation 6: bringing Stripe into scope

My original plan named Stripe as the feature I deliberately chose not to build
(ADR-5). After my professor asked me to integrate it, I updated the project
brief (`CLAUDE.md`) to show the new scope and replaced ADR-5's subject with
another feature left out on purpose. This part changes documentation and
planning only. The payment code will be written on its own branch,
`feat/stripe-donations`, after the donation ledger exists.

The updated brief sets the rules the payment integration must follow:

- **Adapter pattern and Dependency Inversion.** The donation service depends on
  a `PaymentGateway` interface, not on Stripe directly. A Stripe adapter
  implements the interface in production, and a fake adapter implements it in
  tests. Which one is used is decided in one place, `create_app`.
- **Trustworthy ledger.** A donation is recorded only after Stripe itself
  confirms it through a signed webhook (a message Stripe sends to our server).
  The browser redirect and any amount the donor's browser sends are never
  trusted. Each Stripe Checkout session ID is stored as unique, so a repeated
  confirmation for the same payment cannot count the donation twice.
- **Safe configuration.** Stripe keys come only from environment variables, are
  never committed or logged, and only test-mode keys are accepted.
- **Two documented exceptions to `@require_admin`.** Both payment write
  endpoints are open by necessity:
  - The checkout endpoint, which starts a payment. Donors are members of the
    public, so they can't be asked for the staff password.
  - The webhook endpoint, which Stripe calls to confirm a payment. Stripe can't
    provide the staff password either, so this endpoint is authenticated by
    checking Stripe's cryptographic signature instead.

**Q: Why does a live key block payments but not startup?** If
`STRIPE_SECRET_KEY` holds a live key (`sk_live_...`), the application still
starts, and only the payment endpoints refuse to work: they return 503 and log a
warning. The alternative, refusing to start at all, would let one payment
misconfiguration take down the whole site, including animal profiles and the
impact counters that have nothing to do with payments. It would also break the
requirement that the app starts without anyone needing to step in. Disabling
only the affected feature follows the same fail-closed approach as
`ADMIN_PASSWORD`: real charges are still impossible, and everything else keeps
running.

## Explanation 7: the animal intake and adoption domain

The domain is in `domains/animals/`. It follows a layered structure where each
file has one job.

**Models (`models.py`).** This file defines what the domain works with and
checks incoming data. `Animal` holds an animal's name, species, breed, intake
date and current placement status. Medical and vaccination history are held as
separate records linked to the animal. Placement status is an enumeration,
`PlacementStatus`, with four values: AVAILABLE, FOSTERING, PENDING and ADOPTED.
Using an enumeration instead of plain text strings means a misspelt status is
caught immediately instead of being saved silently.

Input validation lives here too, in `NewAnimal.from_payload`. It takes the raw
data from a request, checks it (required fields present, dates valid) and
either returns a clean `NewAnimal` object or rejects the input. Because
validation happens when the object is built, the rest of the domain never
receives an invalid animal and doesn't need to check again.

**Repository (`repository.py`).** The repository is the only part of the domain
that contains SQL. `SqliteAnimalRepository` stores and retrieves animals, status
history and medical records using Python's built-in `sqlite3` module. All
queries are parameterised, which prevents SQL injection.

The status update is written to be safe when two people act at once. It changes
the row only if the animal is still in the expected status. So if two staff
members act on the same animal at the same moment, only one change succeeds and
the other is rejected rather than silently overwriting it.

**Service (`service.py`).** `AnimalService` holds the business rules. Two
important definitions live in this file.

The repository contract. `AnimalRepository` is a Protocol: a description of the
operations the service needs, with no database code. Defining it in the service
file rather than the repository file is deliberate. The high-level business
logic states what it needs, and the low-level SQLite code must conform to it.
The service never imports SQLite, and the repository is handed to it when it is
created.

The transition table. Allowed movements between statuses are written as a
lookup table, `ALLOWED_TRANSITIONS`:

| From | May move to | Real-world meaning |
|---|---|---|
| Available | Fostering, Pending | Placed with a foster, or an adoption application received |
| Fostering | Available, Pending | Foster returned the animal, or an application received |
| Pending | Available, Adopted | Application withdrawn, or adoption finalised |
| Adopted | (none) | Adoption is final |

Fostering is a full state rather than an afterthought, because fostering is
central to how Al-Rahmeh actually works. Any move outside this table is rejected
with a domain error naming both statuses, such as "cannot move from adopted to
available."

The service's main operations are:

- `admit`:  takes the raw request payload. It calls
  `NewAnimal.from_payload` itself, then `repository.add`. That is why the
  routes never validate anything.
- `get` and `list_animals`: fetch one animal or a list of them.
- `transition`: checks the requested move against `ALLOWED_TRANSITIONS`, then
  either saves it or rejects it.
- `status_history`: returns the record of every status change for an animal.
- `record_medical`: adds a medical or vaccination entry.
- `medical_history` and `vaccinations`: return an animal's full medical record,
  or its vaccinations only.

**Routes (`routes.py`).** The routes form a Flask blueprint that exposes the
service as a JSON API:

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /api/animals` | Public | List animals |
| `GET /api/animals/<id>` | Public | View one animal, with vaccinations only |
| `GET /api/animals/<id>/staff` | Staff | Full record, including medical history |
| `POST /api/animals` | Staff | Admit a new animal |
| `POST /api/animals/<id>/transitions` | Staff | Change placement status |
| `POST /api/animals/<id>/medical-records` | Staff | Add a medical record |

The split between public and staff views is deliberate. Vaccinations are useful
to a potential adopter, while detailed medical notes are internal to the
organisation.

Route handlers contain no business logic. They read the request, call the
service and turn the result into JSON. Errors map to the right HTTP codes: 400
for invalid input, 404 for a missing animal, 409 for an illegal transition, and
401 or 503 for authentication problems. Error responses never include stack
traces or database details.

**Wiring (`app.py`).** All the parts are connected in one place, `create_app`.
It builds the SQLite repository, passes it into `AnimalService`, and registers
the blueprint with that service. This is the composition root: the only place
where concrete classes are chosen.

**Applying SOLID and design patterns.**

- **Single Responsibility:** models describe and validate data, the repository
  stores it, the service enforces rules, and routes handle HTTP. Each layer has
  one reason to change.
- **Open/Closed:** allowed transitions are data in a table, not a chain of if
  statements. Changing the rules means editing one table, not rewriting logic.
- **Liskov Substitution:** the service works with anything that satisfies the
  `AnimalRepository` contract. The tests show this with a `StaleRead` wrapper
  around the real repository. It reports an out-of-date status, simulating a
  second staff member who changed the animal a moment earlier. The service runs
  against this substitute unchanged and correctly rejects the late change as a
  lost race.
- **Interface Segregation:** the `AnimalRepository` protocol lists only the
  operations the service actually uses, not everything the SQLite class could
  do.
- **Dependency Inversion:** the protocol is defined by the service that needs
  it, in `service.py`, and the SQLite repository conforms to it. The high-level
  rules don't depend on the database. The database code depends on the rules'
  contract. The concrete class is injected at the composition root.
- **Patterns used:** Repository (hiding the database behind an interface) and
  Dependency Injection. I deliberately did not use the State or Strategy pattern
  for transitions. A simple lookup table is clearer, and forcing a pattern where
  it doesn't fit would make the code worse.

**Q: What would adding a `medical_hold` status take?** For example, an animal
that is unwell and temporarily can't be placed. Three places would change:

- **The enum:** add `MEDICAL_HOLD` to `PlacementStatus` in `models.py`.
- **The transition table:** add rows to `ALLOWED_TRANSITIONS` in `service.py`,
  such as available → medical_hold, fostering → medical_hold, and
  medical_hold → available. No other service code changes, which is the
  Open/Closed design paying off.
- **The schema:** the database's CHECK constraints only accept the four current
  statuses, so they must include the new value. Here I hit a real limitation.
  SQLite can't modify a CHECK constraint on an existing table, and
  `CREATE TABLE IF NOT EXISTS` never touches a table that already exists. New
  installations would pick up the change, but an existing database would need a
  migration that rebuilds "animals". `status_changes` also has CHECK constraints on `from_status` and
  `to_status`, so the migration rebuilds two tables, not one.

The parameterised transition test would also grow from 16 combinations to 25.

**Keeping the domains independent (ADR-2).** The animals package never imports
the donations package, and the reverse is also true. The two refer to each other
only by ID values. This boundary means either domain could later be split into
its own service without rewriting the other. It is enforced by an automated
test that fails if such an import ever appears. The decision is recorded in
ADR-2 using the required Context / Decision / Alternatives considered /
Consequences format.

**Testing and verification.** `tests/test_animals_service.py` tests the service
and models against a real SQLite database rather than a simulated one, so the
SQL is exercised as well. One parameterised test runs through all 16 possible
status combinations (four statuses moving to four statuses). It confirms that
the 6 allowed moves succeed and the other 10 are rejected. Further tests cover
invalid input, missing animals, and the lost-race case using the `StaleRead`
wrapper. Test coverage is measured with pytest-cov, focused on business logic
rather than routing code.

I also started the application and exercised it with sample requests. These
confirmed that an unauthenticated write is refused (401), an authenticated one
succeeds (201), a legal transition is accepted (200) and an illegal one is
rejected (409). The work was committed in logical steps (models, repository,
service and tests, routes and wiring, then ADR-2), so the history shows how the
feature was built.

## Explanation 8: the donation and impact ledger

This stage builds the second feature domain, the donation and impact ledger, on
the branch `feat/donation-impact-ledger`. It records every donation the rescue
receives and computes the impact statistics shown on the homepage. This directly
fixes the first problem from my audit: the live site's counters ("More than 300
pets found homes...") were typed into the HTML by hand. In the rebuild, every
figure is calculated from real records at the moment the page asks for it.

The domain is in `domains/donations/` and follows the same four-layer structure
as the animals domain: models, repository, service and routes.

**Models (`models.py`).** This file defines the donation data and checks
incoming requests.

- `DonationPurpose` is an enumeration with three values: MEDICAL_FUND, FOOD_FUND
  and GENERAL. Its values match the database's CHECK constraint exactly, and a
  test fails if the two ever drift apart.
- `Donation` is a stored ledger record: amount, purpose, the date it was
  received, an optional donor name, and an optional earmarked animal.
- `NewDonation.from_payload` takes the raw data from a request, validates it and
  returns a clean `NewDonation` object, or rejects the request. It uses the same
  validation style as the animals domain: unknown fields are rejected, required
  fields must be present, text fields have length limits and dates must be
  valid.
- `ImpactSummary` holds the calculated statistics returned to the homepage.

Three rules apply to every donation:

- **Amount limit.** The amount must be above zero and at most 10,000 JOD, stored
  as the named constant `MAX_DONATION_FILS`. This catches typing mistakes such
  as an extra zero.
- **Received date.** Cash is often recorded days after it arrives, so staff can
  enter an optional `received_on` date. It can't be in the future and defaults
  to today.
- **Deliberate duplication.** Some validation helpers repeat logic from the
  animals domain. I accepted that small duplication on purpose: sharing the code
  would force one domain to import the other, which the independence rule
  (ADR-2) forbids.

**Repository (`repository.py`).** The repository is the only donations code that
runs SQL. It has four operations: adding a donation, fetching one, listing
donations, and the aggregate queries behind the statistics.

The ledger is append-only, and that is enforced by the code's shape. The
repository has no update or delete methods at all, so no part of the application
can change or remove a recorded donation. A test confirms these methods don't
exist. The HTTP API matches: PUT and DELETE requests on a donation return 405
("method not allowed"). Beneath that, two SQLite triggers make the database
itself refuse any UPDATE or DELETE on the donations table, so even code that
bypasses the repository cannot change the ledger, and a test proves it.

A consequence is that mistakes can't be corrected yet. The schema comment
originally said "a correction is a new compensating row." That was impossible,
because the database requires every amount to be greater than zero, so a
negative correction row can never be stored. I rewrote the comment to state
honestly that corrections aren't supported yet, and recorded this as a known gap
in ADR-4.

The statistics use SQL SUM, COUNT and GROUP BY, so the database does the
arithmetic. COALESCE makes an empty ledger return 0 rather than nothing. All
three purposes appear in the per-purpose totals even when one of them has
received nothing yet. All queries are parameterised, and database rows are
converted to dataclasses before they leave this file.

**Service (`service.py`).** `DonationService` holds the business rules. As in
the animals domain, the service defines the contract it needs, the
`DonationRepository` Protocol, and the SQLite repository is handed to it when it
is created.

The service provides:

- Recording a donation. It checks that any earmarked animal really exists, then
  saves the donation.
- Listing donations, with a limit and offset so the list can never be returned
  unbounded.
- Calculating impact statistics from the ledger each time they are requested.
  Nothing is cached, hardcoded or kept as a running total, so the homepage
  figures can never fall out of date.

"Today" is passed into the service as a small clock function instead of the
service calling `date.today()` itself. This lets the tests fix the date and
check the "no future dates" rule reliably. The clock uses Asia/Amman time (a
fixed UTC+3 offset, since Jordan has no daylight saving), so the date matches
the rescue's local day even on a server that runs in UTC.

**Routes (`routes.py`) and wiring.**

| Endpoint | Access | Purpose |
|---|---|---|
| `POST /api/donations` | Staff | Record a cash or bank-transfer donation |
| `GET /api/donations` | Staff | List donations, paginated |
| `GET /api/donations/<id>` | Staff | View one donation |
| `GET /api/donations/impact` | Public | Impact statistics for the homepage |

Listing donations is staff-only because donor names are private. The public
impact endpoint returns totals only and never exposes an individual donation or
donor. Route handlers contain no business logic. Errors map to 400 for invalid
input or a missing earmarked animal, 401 or 503 for authentication problems, and
405 for update or delete attempts.

**The homepage statistics.** The public impact endpoint returns four figures:

- the total raised, all time;
- the total for each purpose (medical, food and general);
- the number of donations;
- the number of distinct animals helped through earmarked gifts. Two gifts to
  the same animal count as one.

I deliberately did not include a "number of donors." Donor names are optional,
so anonymous gifts would make any donor count inaccurate, and I didn't want the
homepage to show a number I couldn't back up.

The original site's "pets found homes" figure is an adoption count, which
belongs to the animals domain, not the donation ledger. I added a small public
endpoint, `GET /api/animals/stats`, that returns the number of animals in each
placement status. The homepage will call both endpoints separately. Combining
them into one backend endpoint would have tied the two domains together.

**How the donations domain checks that an animal exists.** A donor can earmark a
gift for a specific animal, for example to pay for one dog's surgery. The
donations service must refuse an earmark to an animal that doesn't exist.
However, the donations package is not allowed to import the animals package
(ADR-2). The two domains may only refer to each other by ID number.

I solved this in three pieces.

1. **The donations domain states what it needs.** Inside `domains/donations/`, I
   defined a Protocol called `AnimalDirectory` with exactly one method:
   `exists(animal_id) -> bool`. The donations service depends only on this small
   contract. It has no idea animals are stored in a database or managed by
   `AnimalService`.
2. **An adapter connects the two, outside both domains.** In `create_app`, the
   composition root, a small class called `AnimalDirectoryAdapter` wraps the
   existing `AnimalService`. Its `exists` method calls
   `AnimalService.get(animal_id)` and returns True if the animal is found, or
   False if a "not found" error is raised. This is the only place in the
   codebase that knows about both domains.
3. **`create_app` passes the adapter in.** When the application starts, it
   builds the `AnimalService`, wraps it in the adapter, and hands the adapter to
   `DonationService` as its `AnimalDirectory`.

This is the Adapter pattern: `AnimalService` has an interface of its own that
doesn't match what donations expects, and the adapter converts one into the
other without either side changing. It also shows:

- **Dependency Inversion:** the donations service depends on a contract it owns,
  not on the animals code.
- **Interface Segregation:** donations sees one method, not the whole of
  `AnimalService`.
- **Liskov Substitution:** in tests, a small fake directory with a fixed set of
  IDs replaces the adapter. The service can't tell the difference.

The automated boundary test checks both directions (animals never imports
donations, and donations never imports animals) and still passes. If the domains
were later split into separate services, only the adapter would change: instead
of calling `AnimalService` directly, it would make an HTTP request to the
animals service. The donations code itself would stay the same.

**Why money is stored as integer fils and received as a string.** The Jordanian
dinar divides into 1,000 fils, so 25.500 JOD is 25,500 fils. The ledger stores
every amount as a whole number of fils (`amount_fils`), and the API receives
amounts as text (`"amount_jod": "25.500"`). There are two reasons.

1. **Decimal numbers in computers are inexact.** Most programming languages,
   including Python, store decimal numbers as binary floating-point values
   ("floats"). Many everyday amounts, such as 0.1, can't be represented exactly
   in binary, only very close approximations. In Python, `0.1 + 0.2` gives
   `0.30000000000000004`. For one donation the error is tiny. But the ledger
   adds up every donation ever recorded, and those small errors build up, so a
   total can end up a fraction of a fils off. For financial records that is
   unacceptable. Whole numbers don't have this problem: 25,500 + 100 is always
   exactly 25,600, and SQLite stores and sums integers exactly. Storing fils as
   integers is the ADR-3 schema decision.
2. **A JSON number would already be a float before my code saw it.** If the API
   accepted `"amount_jod": 25.5` as a JSON number, Python's JSON parser would
   turn it into a float immediately, and the precision problem would start
   before any validation could run. Sending the amount as text means it reaches
   my code exactly as the staff member typed it. The model then:
   - checks the text against a strict pattern: digits, optionally a decimal
     point, and at most three decimal places. This rejects values such as
     "1e3", "NaN", "Infinity", "-5" and "25.5555" before they are converted;
   - converts the text with Python's `Decimal` type, which works in exact
     decimal arithmetic;
   - multiplies by 1,000 to get a whole number of fils.

A request that sends the amount as a JSON number is rejected with a message
asking for a string.

The alternative I considered was accepting whole fils directly
(`"amount_fils": 25500`). It would be simpler to code, but staff would have to
type 25500 to record 25.5 dinars, which invites exactly the extra-zero mistakes
the upper limit is there to catch.

For output, responses include both `amount_fils` (the exact integer) and
`amount_jod` (a ready-formatted string such as "25.500"). The string is built
with whole-number division and remainder on the fils value, never floats. So the
frontend displays money without doing any currency arithmetic itself.

**Applying SOLID and design patterns.**

- **Single Responsibility:** models validate, the repository stores and
  aggregates, the service applies rules, routes handle HTTP, and money
  formatting is one small function.
- **Open/Closed:** per-purpose totals loop over the `DonationPurpose`
  enumeration, so a new fund needs only a new enum value and a database
  constraint update, not new code paths.
- **Liskov Substitution:** the fake animal directory and the real adapter behave
  identically: they take an ID and return true or false, never raising for "not
  found."
- **Interface Segregation:** `AnimalDirectory` has one method, and
  `DonationRepository` lists only what the service uses.
- **Dependency Inversion:** the service depends on Protocols it owns, and
  concrete classes are chosen only in `create_app`.
- **Patterns used:** Repository, Dependency Injection, and Adapter. Adapter is
  used because it genuinely solves the cross-domain problem, not to add a
  pattern for its own sake.

**Security and privacy.**

- All SQL uses parameterised queries.
- Recording and listing donations require the staff password.
- Donor names appear only in the staff list, never in the public statistics,
  logs or error messages.
- Text fields are length-limited and stored as plain text. The frontend must
  never render them as raw HTML.
- Every typed field rejects values of the wrong type, including booleans, which
  Python otherwise treats as numbers.

**Testing approach (ADR-4).** `tests/test_donations_service.py` covers:

- every validation rule, including malformed amount strings;
- the 10,000 JOD limit, both exactly at it and one fil over;
- an earmark to a missing animal, using the fake directory;
- the ledger's append-only shape;
- the statistics on an empty ledger and on a mixed one, including per-purpose
  totals and distinct animals.

ADR-4 records my testing approach. I prioritised the parts where a bug would do
real damage: all 16 placement transitions, input validation, the lost-race
case, append-only storage and the money aggregates. I left some areas thin, and
said why:

- Route files are excluded from coverage because they contain no business
  logic.
- There are no true multi-threaded race tests.
- There are no frontend tests yet.
- Stripe will only ever be tested through a fake adapter, never against the real
  service.
- Donation corrections aren't supported yet.

With this entry, the ADRs land on three different commit dates (28, 29 and 30
September), which meets the assignment requirement.

**Verification.** I ran the full test suite with coverage across both domains
and recorded the real figure in the README, marked provisional until the final
run on 4 October. I then started the application and checked it with sample
requests:

- an empty ledger returned zero totals for all three purposes;
- a donation without the password was refused (401) and with it was accepted
  (201);
- invalid amounts were rejected (400);
- an earmark to a missing animal was rejected (400);
- the totals updated immediately after new donations;
- update and delete attempts were refused (405).

The boundary test still passed in both directions, and the work was committed in
separate logical steps: models, repository, service and tests, routes and
wiring, the animal statistics endpoint, README coverage, then ADR-4.

## Explanation 9: Stripe card donations and the start of the React frontend

On 1 October I added online card donations to the donation domain and started
the React frontend. The card work was built on `feat/stripe-donations` (7
commits, merged through a pull request). The frontend was started on
`feat/react-frontend` (4 commits, pushed, merging on 2 October).

Before writing any payment code, I tested what my Stripe account could actually
do. That test changed the design: Stripe could not charge in Jordanian dinars at
all. The rest of this section explains how I handled that without breaking the
ledger's rule that every amount is stored in fils.

### Preparation and the currency problem

I created a Stripe account in test mode, where no real money moves. I installed
the Stripe command-line tool after checking its SHA-256 checksum (a fingerprint
of the file) against the one Stripe publishes, which confirmed the download
hadn't been tampered with. I entered my secret keys through a `Read-Host`
prompt, so they never reached PowerShell's history file. I only ever checked
them by their prefix (`sk_test_`), and the AI assistant never saw them.

The currency test failed. My account, registered in Spain, could not charge in
JOD or in any other currency with three decimal places. A second test showed
the real minimum charge is €0.50, because a Spanish account settles in euros.

I considered three options:

| Option | Outcome |
|---|---|
| Charge in US dollars and convert at the Central Bank of Jordan's fixed rate (1 USD = 709 fils, unchanged since 1995) | **Chosen** |
| Store several currencies in the ledger | Rejected: a large redesign, and the totals would no longer be a simple sum |
| Charge in euros | Rejected: the euro's rate against the dinar changes daily, so any fixed rate would be made up |

The conversion happens only inside the Stripe adapter, so the ledger still
stores whole fils, as ADR-3 requires. For a full audit trail, the exact amount
and currency Stripe charged are saved next to each card donation.

### What was built: Stripe donations

**Configuration (`config.py`).** Three new settings are read from the
environment:

- `stripe_secret_key` and `stripe_webhook_secret`, which have no default values;
- `public_base_url`, which must be a bare address such as
  `https://example.org`. An invalid value switches payments off instead of
  guessing.

Secret fields are hidden from the configuration's printed form. While adding
this, I found and fixed an existing leak: the admin password used to appear
whenever the configuration object was printed.

**Dependency.** `stripe==15.6.1` was added to `requirements.txt`, pinned to the
exact version installed.

**Database (`schema.sql`).** A new table, `stripe_payments`, links each card
payment to its ledger row. It stores the Stripe session ID (unique), the
donation ID (also unique), and the amount and currency actually charged. I
added a new table instead of new columns because `CREATE TABLE IF NOT EXISTS`
never modifies a table that already exists, so new columns would never reach
existing databases.

**Models (`models.py`).**

- `CheckoutRequest.from_payload` validates a donor's request by reusing the
  existing amount, purpose and earmark checks. It adds a minimum of 500 fils
  (`MIN_CHECKOUT_FILS`), which keeps every charge above Stripe's €0.50 minimum.
- Three new types describe payments without mentioning Stripe:
  `CheckoutSession`, `ProviderCharge` and `PaymentConfirmed`. If a charge can't
  be converted to fils, `PaymentConfirmed.amount_fils` is empty (`None`).

**Repository (`repository.py`).** `add_paid` saves a card donation in one
transaction:

1. it inserts the donation row;
2. it inserts the payment row with `ON CONFLICT (session_id) DO NOTHING`;
3. if the payment row wasn't inserted, it raises a private `_AlreadyRecorded`
   error, which cancels the whole transaction, donation row included.

Staff-recorded and card donations share a single insert function,
`_insert_donation`, so there is one way to add a row to the ledger.

**Service (`service.py`).**

- The `PaymentGateway` Protocol is defined here, owned by the service. It has
  two methods: `create_checkout` and `verify_event`.
- New errors and outcomes: `PaymentsUnavailable`, `InvalidWebhookSignature`,
  `PaymentProviderError` and the `WebhookOutcome` enumeration.
- `start_checkout` validates the request, checks the earmarked animal, asks the
  gateway for a payment page and writes nothing to the ledger.
- `handle_webhook` has the gateway verify the incoming message, then records the
  payment.
- Two edge cases are handled deliberately:
  - **Gap A:** a donation earmarked for an animal that no longer exists is still
    recorded, and a warning is logged.
  - **Gap B:** a payment that can't be expressed in fils, is outside the allowed
    range, or has an unknown purpose is marked `NEEDS_RECONCILIATION`. Nothing
    is recorded, and only the session ID is logged.

**Stripe adapter (`payments.py`).** This is the only file that imports the
Stripe library, and a test enforces that.

- `StripeGateway.create_checkout` asks Stripe for a card-only, one-off payment
  in US dollars. It converts the fils amount to cents, attaches the purpose,
  earmark and donor name as metadata, and builds the return addresses from
  `PUBLIC_BASE_URL`.
- It switches off Stripe's Adaptive Pricing, which could otherwise show the
  donor a different currency.
- It sends the secret key with each request rather than setting it globally.
- `verify_event` checks the webhook signature with a 300-second time window and
  ignores everything except a completed, paid checkout. It converts cents back
  into fils using whole-number rounding.

**Routes (`routes.py`).** There are two public endpoints, each commented as one
of the only two exceptions to `@require_admin`:

- `POST /api/donations/checkout` accepts JSON only;
- `POST /api/donations/stripe/webhook` reads the raw request bytes before
  anything parses them.

Errors map to 400 (bad input or bad signature), 503 (payments unavailable) and
502 (Stripe unreachable).

**Wiring (`app.py`).** `_payment_gateway(config)` decides whether payments are
enabled. It refuses live keys and missing keys, logs the reason without ever
logging a key, and returns `None` in those cases. Request bodies are limited to
64 KiB.

**ADRs.** ADR-5 now records the regional-gateway decision. One sentence in
ADR-4 was corrected, because the real Stripe adapter is now tested directly, not
only through a fake.

### Testing and verification

The test suite has 232 tests with 100% coverage of the measured code. Webhook
messages are signed locally with a dummy secret, so no network is needed.
Stripe's session creation is replaced with a stand-in during tests, and a test
checks that only `payments.py` imports the Stripe library.

The live run confirmed the whole flow:

- A test payment with card 4242 4242 4242 4242 charged $35.97, which was
  recorded once as 25.503 JOD.
- Resending the same Stripe event returned 200 and added no second row.
- A forged signature was rejected with 400.
- With no keys, and with a dummy live key, the payment endpoints returned 503,
  and no key appeared in the logs.
- The live event showed Adaptive Pricing was still on, so I switched it off.

### Frontend: the first four commits

- **Build setup.** `package.json` and its lockfile sit at the repository root,
  and `vite.config.js` builds `frontend/` into `static/dist`. During
  development, `/api` requests are forwarded to Flask. There are now 10 declared
  dependencies, under the limit of 12.
- **Serving.** `_register_frontend_routes` in `app.py` does three things:
  - serves real build files;
  - returns `index.html` for any other address not starting with `/api`;
  - returns a JSON 404 for unknown `/api` addresses.

  Files are served with `send_from_directory`, so nothing outside the build
  folder can be read. The `.woff2` font type is registered so browsers accept
  the font files.
- **API client.** `api.js` is the only code that calls `fetch`. It turns every
  failure into one `ApiError` type and provides a `useApi` hook for the pages.
- **Visual design.**
  - `art.jsx` holds line icons and drawn species portraits.
  - `animals.jsx` holds the list, filter chips, cards, profile page and friendly
    status sentences.
  - `styles.css` holds a warm palette, soft shapes, hover effects and a
    reduced-motion setting.
  - The Nunito font is bundled as two `.woff2` files.
- **Photos.** A staff photo-upload endpoint is planned for 2 October. Until
  then, each card shows a drawing of the animal's species.

### Answers to the review questions

#### Card donations

**1. Walk one card donation from the button to the ledger row.**

1. The donor fills in the donate form and presses the button. The browser sends
   `POST /api/donations/checkout` with the amount, purpose, any earmarked animal
   and an optional name. (The donate form itself arrives on 2 October; in
   today's live run the same request was sent directly.)
2. The server validates the request (`CheckoutRequest.from_payload`), checks the
   earmark, and asks `StripeGateway` to create a Checkout session. Stripe
   returns a session ID and a payment-page address. Nothing is written to the
   ledger yet.
3. The browser receives that address as JSON and redirects the donor to
   Stripe's hosted payment page.
4. The donor enters their card details on Stripe's page, not ours. Card numbers
   never reach our server, which keeps us out of most card-security
   obligations.
5. After payment, Stripe does two separate things:
   - it sends the donor's browser to `/donate/thanks`, which only ever says
     thank you and writes nothing;
   - it sends a `checkout.session.completed` event to
     `POST /api/donations/stripe/webhook`. During development, `stripe listen`
     forwarded this event to my local server.
6. The webhook route passes the raw message to the service. The gateway
   verifies the signature and converts the event into a `PaymentConfirmed`.
   `confirm_payment` then calls `add_paid`, which writes the ledger row and the
   `stripe_payments` row together, and the server answers 200.

**2. How does the webhook prove a message really came from Stripe?**
Stripe and my server share a secret, the `whsec_...` webhook secret, which
nobody else knows. For each message, Stripe takes the send time and the exact
bytes of the body, and computes an HMAC-SHA256 code from them using that secret.
It sends the time and the code in the `Stripe-Signature` header. My server,
through `stripe.Webhook.construct_event`, recomputes the code from the bytes it
received and compares the two. Anyone without the secret can't produce a
matching code, so a forged message fails. The time is also checked: a message
more than 300 seconds old is rejected, so a captured message can't be replayed
much later.

`request.get_data()` must run first because the code covers the exact bytes. If
the body were parsed as JSON and turned back into text, details such as
spacing, key order or how special characters are written could change. The
code would then no longer match, even for a genuine message.

**3. What stops a replayed webhook from counting twice?**
The `session_id` column in `stripe_payments` is UNIQUE, so the database itself
won't store the same session twice. `add_paid` inserts the donation first,
because the payment row needs its ID, and then inserts the payment row with
`ON CONFLICT (session_id) DO NOTHING`. On a replay, that second insert does
nothing. The code notices no row was added and raises `_AlreadyRecorded` while
the transaction is still open. That cancels the whole transaction, so the
donation row inserted a moment earlier is removed too. The service reports
"already recorded" and the route answers 200.

Checking first with a SELECT and then inserting would be unsafe because of
timing. Stripe can deliver the same event twice almost at once. Both requests
could run the check, both find nothing, and both insert, counting the donation
twice. Letting the database enforce uniqueness in a single step closes that
gap.

**4. Why trust `amount_total` from the verified event but never the amount the
browser asked for?**
Anything coming from the browser can be changed by whoever controls it, and a
requested amount is only a request. The donor might never complete the
payment, or someone could tamper with the request. `amount_total` comes inside
a message signed by Stripe and states what was actually charged. The ledger is
a financial record, so it records money that really moved.

**5. You asked to give 25.500 JOD. Why did the ledger record 25.503?**
The peg is 1 USD = 709 fils, so 1 cent = 7.09 fils.

- Fils to cents (`fils_to_cents`): 25,500 fils × 100 ÷ 709 = 3,596.61 cents,
  rounded to 3,597 cents = $35.97. Stripe charged this.
- Cents back to fils (`cents_to_fils`): 3,597 cents × 709 ÷ 100 = 25,502.73
  fils, rounded to 25,503 fils = 25.503 JOD. The ledger recorded this.

A cent is about seven times coarser than a fil, so converting to cents means
rounding, and the donor can only be charged a whole number of cents. The ledger
records what $35.97 is actually worth in fils, not what was asked for. That is
the honest figure, and the gap is never more than about 3.5 fils.

**6. Why charge in USD, and why is the peg defensible when EUR wouldn't be?**
I charge in USD because my Stripe account can't charge in JOD or any other
three-decimal currency. The peg is defensible because the Central Bank of
Jordan has held the dinar at 0.709 per US dollar since 1995. The rate is
official, public and unchanged, so the conversion gives the same answer every
time and an accountant can check it. The euro's rate against the dinar changes
every day. A fixed euro rate would be one I made up, and a live rate would need
an outside data service the project doesn't have. For a full audit trail, the
actual amount and currency charged are also stored in `stripe_payments`.

#### Safety and failure

**7. What happens with no keys, or with an `sk_live_` key?**
`_payment_gateway(config)` in `app.py` decides this. If the keys are missing,
or the secret key starts with `sk_live_`, it logs the reason without any part of
the key and returns `None`, so the service has no gateway. Any payment request
then raises `PaymentsUnavailable`, which the routes turn into a 503.

The application still starts because a payment problem shouldn't take down
unrelated features. Animal profiles, homepage counters and staff tools keep
working, and only card donations are switched off. This is the same fail-closed
approach as `ADMIN_PASSWORD`, and it meets the requirement that the app starts
without anyone needing to step in.

**8. Gaps A and B: what happens, and why does the webhook still answer 200?**

- **Gap A, the earmarked animal no longer exists:** the donation is still
  recorded and a warning is logged for staff. The money has been received, and
  losing the record of a real donation would be worse than an earmark that no
  longer points anywhere.
- **Gap B, the charge can't be expressed in fils, or the amount or purpose is
  invalid:** nothing is recorded, the outcome is `NEEDS_RECONCILIATION`, and
  only the session ID is logged. Staff can look up that session in the Stripe
  dashboard and settle it manually.

Both answer 200 because an error response tells Stripe to try again, and Stripe
keeps retrying for days. Retrying can't fix either case, since the same event
would hit the same problem every time. A 200 means "received and handled," and
the problem goes to staff through the log instead of an endless retry loop.

**9. Why build the success and cancel URLs from `PUBLIC_BASE_URL` and never
from the Host header?**
The Host header comes from whoever sends the request, so an attacker can set it
to anything. If the server built return addresses from it, an attacker could
create a checkout session whose return address was their own site. A donor sent
there after paying could see a fake "payment failed, please re-enter your card"
page. `PUBLIC_BASE_URL` is fixed by whoever runs the server, so donors can only
ever return to the real site. If it's invalid, payments are switched off rather
than falling back to the header.

#### Design

**10. Where is the Adapter, what does it translate, and why does the Protocol
live in `service.py`?**
The Adapter is `StripeGateway` in `payments.py`. It converts between two
interfaces that don't match. The service expects a `PaymentGateway` with
`create_checkout` and `verify_event` that speak in fils and in our own
dataclasses. Stripe's library offers `stripe.checkout.Session.create` and
`stripe.Webhook.construct_event`, which speak in US cents and Stripe objects.
The adapter translates:

- **calls:** our two methods become Stripe's functions;
- **data:** Stripe objects become `CheckoutSession` and `PaymentConfirmed`;
- **units:** fils become cents and back again, at the peg;
- **errors:** Stripe's exceptions become `PaymentProviderError` and
  `InvalidWebhookSignature`.

`AnimalDirectoryAdapter` from 30 September is a second, separate Adapter.

The Protocol lives in `service.py` because of Dependency Inversion: the code
that uses an interface should own it. If the Protocol lived in `payments.py`,
the service would have to import `payments.py`, which imports Stripe. The
business rules would then depend on Stripe, which is exactly backwards. As
built, the service depends on nothing outside itself, and the Stripe adapter
depends on the service's contract.

**11. If the rescue switched to PayTabs, what would change and what would stay
untouched?**

What changes:

- A new `PayTabsGateway` class implementing `create_checkout` and
  `verify_event`. PayTabs can probably charge in JOD directly, which would
  remove the peg conversion.
- One change in `app.py`, so `_payment_gateway` builds the PayTabs gateway.

Where the code is still tied to Stripe, to be honest about it:

- The configuration fields are named `stripe_secret_key` and
  `stripe_webhook_secret`. PayTabs uses different credentials (a server key and
  a profile ID), so new fields would be needed.
- The table is named `stripe_payments`. Its columns (`charged_amount_minor`,
  `charged_currency`) are general, but the name isn't, so it would need
  renaming or a parallel table.
- The webhook address is `/stripe/webhook`, and PayTabs signs its callbacks
  differently. The route would need a new path, and I'd need to check whether
  it reads Stripe's header name directly.

What stays untouched: `DonationService`, the models (`CheckoutSession`,
`PaymentConfirmed`, `ProviderCharge` were designed not to mention Stripe), the
ledger, the impact statistics and the animals domain. The business rules don't
change at all.

**12. Why is the fake gateway in the tests and not in production code?**
Production should never contain code that can approve a payment without real
money. If the fake shipped with the application, a configuration mistake could
switch it on and record donations that never happened. Keeping it in the tests
means it can't run in production. Because the service depends on the Protocol
rather than on Stripe, the tests can still pass the fake in without the
production code knowing it exists.

#### Frontend

**13. Why does reloading `/animals/1` work, while `/api/nope` stays a JSON 404?
Which function decides that?**
`_register_frontend_routes` in `app.py`. `/animals/1` isn't a file on the
server. It's a page that React Router draws inside the browser. When the page is
reloaded, the browser asks the server for `/animals/1` directly, so the server
answers any non-`/api` address it doesn't recognise with `index.html`. React
then loads and shows the right page.

Addresses starting with `/api` are excluded from that fallback. If `/api/nope`
returned `index.html`, the frontend's data code would receive a web page when it
expected JSON and fail confusingly. Returning a JSON 404 tells it clearly that
the endpoint doesn't exist.

**14. Why is the font bundled into the build instead of loaded from Google
Fonts?**

- **Privacy:** loading from Google sends every visitor's IP address to Google. A
  German court ruled in 2022 that this breached GDPR without consent, and the
  rescue has visitors from Europe as well as Jordan.
- **Self-containment:** the brief requires a single process that runs everything
  itself, so the site shouldn't depend on an outside service just to display its
  text.
- **Reliability and speed:** the font arrives from the same server as the page,
  with no extra connection, and it still works if Google is slow or blocked.

**15. Where will real animal photos come from, and what does a card show until
then?**
Staff will upload photos through a staff-only photo-upload endpoint, planned for
2 October. Until then, each card shows a hand-drawn portrait of the animal's
species from `art.jsx`, so the page never shows a broken image or an empty box.

## Explanation 10: adoption and foster requests, and photos

### The adoption and foster form (audit fix #3)

The live site's "Adopt Now" and "Foster Now" buttons sent visitors to Google
Forms that weren't connected to any animal record. In the rebuild, a member of
the public asks to adopt or foster a specific animal through
`POST /api/animals/<id>/requests`. The request is stored in the
`placement_requests` table with the outcome `open`. Submitting a request never
changes the animal's status by itself. Only a staff decision can do that. This
is why the endpoint can safely be public: the worst a visitor can do is create a
request for staff to review.

### Staff decisions

Staff approve or decline each request. Every change one decision causes is made
in a single function, `decide()` in `domains/animals/repository.py`:

- **The request's outcome changes.** `UPDATE placement_requests ... WHERE id = ?
  AND outcome = ?` changes the request only if it is still in the expected
  state, normally `open`.
- **The animal moves.** `_move_animal()` runs `UPDATE animals ... WHERE id = ?
  AND status = ?`, which moves the animal only if it is still in the expected
  status. It also records the move as a new row in `status_changes`.
- **Related requests close.** Other open requests for the same animal are
  declined, where the rules call for it.
- **All or nothing.** Everything runs inside `unit_of_work()`. If either guarded
  UPDATE matches no row, a `_Conflict` error is raised and every change is
  rolled back.

This reuses the safety technique from the animals domain. Each update states
what it expects the current value to be, so a change made by someone else in the
meantime is detected instead of silently overwritten.

### The honeypot

The request form contains a hidden field called `website`. People never see it,
but automated spam bots usually fill in every field they find. `is_honeypot()`
in `domains/animals/models.py` checks this field before any other validation. If
it contains anything, nothing is stored, but the route still answers with the
same generic "received" reply (`RECEIVED`, 201) that a genuine request gets,
without a request ID.

### Photos

`prepare_photo()` in `domains/animals/photos.py` processes every upload with the
Pillow image library:

- It opens the file as an image, which rejects anything that isn't really one.
- It applies the camera's rotation setting, so the picture stays the right way
  up once the metadata is removed.
- It saves a completely new WebP file with no metadata (`exif=b""`).

It also limits the image's pixel dimensions to block "decompression bombs": small
files built to unpack into enormous images that would exhaust the server's
memory.

### Answers to the review questions

**1. What happens, table by table, when staff approve an adoption request? Why
must it all be one transaction?**

When staff approve an adoption request for an available animal, the following
happens in order inside one `unit_of_work()`:

1. `placement_requests`: the request's outcome changes from `open` to
   `approved`, but only if it is still open.
2. `animals`: the animal's status changes from `available` (or `fostering`) to
   `pending`, but only if it is still in that status.
3. `status_changes`: a new row records the move, so the animal's history shows
   when it became pending.
4. `placement_requests`, other requests: nothing changes. Any other open
   adoption requests for the same animal stay open on purpose, as backups in
   case the approved adoption falls through. The rule is set by
   `APPROVAL_DECLINES_OPEN` in `domains/animals/service.py`. Other requests are
   declined automatically in only two situations: when a foster request is
   approved (the animal's other open foster requests are declined), and when the
   animal finally reaches `adopted` (all its remaining open requests are
   declined).
5. The transaction commits, and all the changes become visible together.

It must be one transaction because the request and the animal describe the same
real-world event, so they can never be allowed to disagree.

- If only the first half happened, the request would say "approved" while the
  animal still showed as available. Another family could then be approved for
  the same animal, and the rescue might promise one dog to two households.
- If the second half happened without the first, the animal would be pending
  with no approved request to explain why.
- If two staff click at the same moment, for example each approving a different
  family's request for the same dog, both start from an available animal. The
  first `UPDATE animals ... WHERE status = 'available'` succeeds. The second
  matches no row, because the dog is already pending. That raises `_Conflict`,
  which undoes the second staff member's request approval as well, and they get
  a conflict response instead of a false success. Without the transaction, the
  second family's request would remain "approved" for an animal that went to
  someone else.

**2. Why does a filled-in honeypot get the same answer as a real request?**

Because the person running a bot learns from the response. If a filled-in
honeypot got an error, or even a slightly different success message, the
spammer could see that the trap had been detected and adjust the bot to leave
that field empty. Giving exactly the same "received" reply means the bot
believes it succeeded and has no reason to change. The reply also contains no
request ID, so a bot can't use IDs to tell real submissions from caught ones.
The check runs before validation, so a bot doesn't even get validation messages
to learn from. Real visitors never see the field, so they are never affected.

**3. Why is every uploaded photo re-encoded instead of stored as sent?**

There are two reasons.

- **Hidden personal data.** A phone photo carries metadata inside the file,
  called EXIF data. This often includes the GPS coordinates of where it was
  taken, along with the date, time and phone model. A photo of an animal in a
  foster family's garden could reveal that family's home address to anyone who
  downloads it. Re-encoding builds a brand-new file containing only the pixels,
  so all of that information is discarded.
- **Malicious files.** A file can claim to be a picture while being something
  else, or both at once. For example, a file can be a valid image and also
  contain HTML or script that a browser might run. A file can also be crafted to
  exploit bugs in image-viewing software, or to unpack into a huge image that
  crashes the server. Re-encoding means we never store or serve what the
  uploader sent. The file is opened as an image, the pixels are drawn into a
  fresh, clean WebP, and anything that can't be decoded as a real image is
  rejected. The size cap protects the server during decoding itself. Pillow
  still has to read the original file, so the library is pinned and must be kept
  up to date.

A side benefit is that every stored photo has the same format and a sensible
size, which keeps the site fast.

## Explanation 11: the old site's content, enquiries and the staff portal

### Content carried over

The rescue's existing pages (About, Contact, Volunteering, the gift shop and
"Where your gift goes") were brought over from alrahmehforanimals.org, so the new
site doesn't lose anything the organisation already publishes.

### The enquiries domain

A third domain, `domains/enquiries/`, stores contact and volunteer messages sent
through the site. Staff mark each message as handled. It follows the same
structure and independence rules as the other two domains.

### Offline adoptions

Many adoptions happened before the new site existed, or are arranged in person.
The `offline_adoptions` table in `db/schema.sql` records each batch: how many
animals (`animal_count`), when (`adopted_on`), an optional `note`, and when it
was entered (`recorded_at`). `homes_found()` in `domains/animals/service.py`
adds the animals adopted through the site to the total of these entries. That
sum is the "animals found homes" figure on the homepage, calculated fresh on
every request.

### The staff portal

Staff now have a web page at `/staff` instead of using command-line requests:

- **Where the password lives.** When a staff member logs in,
  `staffApi(password)` in `frontend/src/api.js` keeps the password in an
  ordinary JavaScript variable.
- **How requests carry it.** The portal adds the password to every request in an
  `Authorization: Basic ...` header.
- **How the server checks it.** `require_admin` in `security.py` compares it with
  `ADMIN_PASSWORD`, and answers 503 if that variable isn't set.
- **Nothing is stored in the browser.** There are no cookies, no localStorage
  and no server sessions. Closing or reloading the tab forgets the password.

### Answers to the review questions

**1. How does the staff portal prove the user is staff, where is the password
kept, and why is there no cross-site request forgery risk?**

**Proof.** Every request from the portal carries the password in an
`Authorization: Basic` header. The server's `require_admin` compares it against
`ADMIN_PASSWORD` on every request, so there is no separate "logged in" state to
steal or forge.

**Storage.** The password exists only in a JavaScript variable in the open
page's memory. It isn't written to a cookie, localStorage or anywhere on disk,
and it disappears when the tab is closed or reloaded.

**Why there's no forgery risk.** A cross-site request forgery (CSRF) attack works
like this: a malicious website makes the visitor's browser send a request to our
site, and the browser automatically attaches whatever credentials it holds for
our site, usually cookies. The request then succeeds with the victim's authority
without them knowing. Our design gives the browser nothing to attach
automatically:

- there is no cookie;
- the `Authorization` header is added by our own code, not by the browser;
- another website can't read our page's variables, so it doesn't know the
  password;
- if another site tried to add an `Authorization` header to a request to our
  server, the browser would first ask our server for permission (a "preflight"
  check). Our server doesn't grant that permission to other sites, so the
  request is blocked.

Two conditions keep this true:

- The server must never answer a 401 with a `WWW-Authenticate: Basic` header.
  That header makes the browser show its own login box and then remember the
  password and attach it automatically, which would reopen the CSRF risk.
- Basic authentication only encodes the password; it doesn't encrypt it. So the
  live site must use HTTPS. And because the password sits in page memory,
  malicious scripts must never run on the page, which is why
  `dangerouslySetInnerHTML` is banned in the frontend.

**2. Why are offline adoptions stored as dated records rather than one number in
the configuration?**

A single number in the configuration would bring back the problem from audit
fix #1. The old site's "300 pets" was a number someone typed in once, which
nobody could check and which went stale as soon as another animal was adopted.
Moving that number from the HTML into a configuration file would only change
where the hardcoded number lives.

Dated records solve this in several ways:

- **Real data.** Each entry says how many animals were adopted, when, and with
  what note, so the figure is built from evidence rather than an estimate.
- **Always current.** The homepage total is added up from the records each time
  the page is requested, the same principle as the donation statistics.
- **Accountable.** Each entry has a date and a recorded time, so staff can see
  where the number came from, and a wrong entry can be found and explained.
- **No restart needed.** Staff add entries through the portal. Changing a
  configuration value would mean editing the server's settings and restarting
  the application.
- **Room to grow.** Because each entry is dated, the site could later show
  figures such as "adoptions this year" without any change to the data.

## Prompt for 2026-09-29 (verbatim)

```text
Read CLAUDE.md and assignment_1.md before doing anything. Today is 2026-09-29.
Today has THREE steps, in this order. Each step gets its own branch. Do NOT run
git commit/push/gh yourself: write the files, show me the diff summary, and give
me the exact commands (branch, add, commit with full message and body, push,
gh pr create, gh pr merge --merge). Wait for me to confirm each step is merged
before starting the next.

────────────────────────────────────────
STEP 0: land the uncommitted admin-auth work first (branch: feat/admin-auth)
────────────────────────────────────────
I'm on main with uncommitted work that isn't on the schedule: security.py,
tests/conftest.py, tests/test_security.py, and changes to app.py, config.py,
README.md, CLAUDE.md (47 lines). The animal routes need require_admin, so this
lands first.
- Run `git status` and `git diff` and summarise what's actually there. Don't
  assume.
- Check require_admin: it reads ADMIN_PASSWORD at request time (not import
  time), fails closed with 503 when unset, returns 401 on a wrong or missing
  password, compares with hmac.compare_digest (constant time, not ==), never
  logs or echoes the password, and has no default value anywhere.
- Run pytest and show the output. Then give me the commands to move this work
  onto feat/admin-auth and merge it. Split it into 2–3 logical commits if that
  reads better (e.g. security module + tests / wiring into app & config / docs).

────────────────────────────────────────
STEP 1: scope change: Stripe (branch: chore/stripe-scope)
────────────────────────────────────────
My professor has now asked me to integrate Stripe as well, so I can show more
SOLID and design-pattern work. This reverses a decision in CLAUDE.md. Before
editing, tell me every place this conflicts with CLAUDE.md or assignment_1.md.
At minimum:
  (a) "Stripe is out of scope" and ADR-5 = Stripe. ADR-5 needs a new subject.
      Propose 2–3 candidates (e.g. user accounts / per-staff login, email
      notifications, recurring donations) and recommend one.
  (b) "Every write endpoint gets @require_admin". The Stripe webhook can't send
      the admin password. It must be authenticated by Stripe's signature
      instead. Propose the exact wording of that exception.
  (c) Dependency count: `stripe` makes it 9 of 12. Use Stripe Checkout
      (redirect), so there's no frontend npm dependency.
Then edit CLAUDE.md only (no Stripe code today):
- Replace the "Stripe is out of scope" section with a "Payments (Stripe)"
  section: test mode only; STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET from
  env; unset means the payment endpoints fail closed with 503 (same philosophy
  as ADMIN_PASSWORD); refuse to start or refuse to charge if the key starts
  with sk_live_; never commit keys; never log them.
- Design constraints for later: Stripe lives inside domains/donations/ behind a
  PaymentGateway interface (Adapter pattern, Dependency Inversion). The service
  depends on the interface. The Stripe adapter and a fake adapter for tests
  both implement it, chosen in create_app. The ledger stays append-only: a
  donation row is written ONLY by the verified webhook
  (checkout.session.completed), never from the browser redirect or from a
  client-supplied amount. It is made idempotent by a UNIQUE Stripe
  session/event id so replayed webhooks don't double-count. The amount comes
  from the server, not the client.
- Add it to the schedule/plan in CLAUDE.md as its own future branch
  (feat/stripe-donations), after the donations ledger branch.
- Update the ADR-5 line to the new subject once I pick it.
Give me the commit commands. The message should explain why the scope changed
(professor's request, to demonstrate Adapter/DIP), not just "update CLAUDE.md".

────────────────────────────────────────
STEP 2: feat/animal-intake-adoption (today's scheduled work)
────────────────────────────────────────
1. domains/animals/models.py: Animal entity (name, species, breed, intake
   date) plus medical/vaccination history records, and a PlacementStatus enum:
   AVAILABLE, FOSTERING, PENDING, ADOPTED. Use frozen dataclasses where it
   makes sense, and the enum everywhere. No bare status strings outside
   models.py.
2. domains/animals/repository.py: the ONLY file that runs SQL for animals,
   against the existing tables in db/schema.sql. If the schema is missing
   something (e.g. a status-history table), STOP and tell me rather than
   quietly changing it, because ADR-3 already documents the schema.
3. domains/animals/service.py: business rules, mainly guarded transitions.
   Before coding, show me this proposed transition table and let me confirm it:
     available → fostering   (placed with a foster)
     available → pending     (adoption application received)
     fostering → available   (foster returned the animal)
     fostering → pending     (foster or other applicant applies to adopt)
     pending   → available   (application withdrawn/rejected)
     pending   → adopted     (adoption finalised)
     adopted   → (terminal: nothing)
   Everything else (adopted → available, available → adopted, same-state moves)
   is rejected with a domain exception (e.g. IllegalTransition) whose message
   names both states.
4. domains/animals/routes.py: a Flask blueprint returning JSON. Every
   POST/PUT/PATCH/DELETE has @require_admin. Wire it in create_app.
5. tests/test_animals_service.py: parametrize over ALL 16 (from, to) pairs,
   so every allowed transition succeeds and every rejected one raises. Also
   cover validation and not-found.
6. ADR-2 in ADR.md: how the domains stay independently modularizable. Use
   the exact format from assignment_1.md section 5 (Context / Decision /
   Alternatives considered / Consequences). Only ADR-2. Don't touch 1 or 3,
   and don't write 4 or 5.

SOLID: apply where it genuinely fits, and tell me in one line per item where it
shows up so I can defend it:
- SRP: routes parse the request, call the service and serialise; the service
  holds the rules; the repository holds the SQL. No business logic or SQL in
  routes.py.
- DIP: the service depends on an AnimalRepository Protocol (typing.Protocol),
  not on sqlite3. The concrete repository is injected in create_app (the
  composition root). Tests use either an in-memory SQLite repository or a
  fake, which must honour the same contract (LSP).
- ISP: keep the repository interface small, only the methods the service
  actually calls.
- OCP: allowed transitions are a data table (dict[Status, frozenset[Status]]),
  so adding a state means editing one table, not an if/elif chain.
- Patterns: I expect Repository and DI at the composition root. Do NOT force
  State/Strategy onto the transitions. A lookup table is clearer, and I'll
  justify that choice. If you think a pattern genuinely fits somewhere, say
  why before using it.

Code smells to avoid: primitive obsession (status as strings), magic strings
and numbers, fat route handlers, a god service, sqlite3.Row leaking out of the
repository (map to dataclasses), duplicated validation between routes and
service, long parameter lists (pass a dataclass), bare `except Exception`, and
dead code or speculative abstractions.

Security and correctness:
- Parameterised queries only (`?` placeholders). No f-strings or `%` in SQL,
  ever.
- Make the status change race-safe: `UPDATE animals SET status=? WHERE id=?
  AND status=?` and check rowcount, so two staff clicking at once can't both
  win. The status change and any history row go in one transaction.
- `PRAGMA foreign_keys = ON` per connection.
- Validate input: required fields, length limits, ISO dates, no intake date in
  the future. Reject unknown fields.
- Map errors to status codes: validation 400, missing 404, illegal transition
  409, no admin password 503, wrong password 401. Return JSON error bodies with
  no stack traces or SQL in the response.
- Public GET endpoints must not expose internal medical notes unless we decide
  they should. Ask me.
- Module boundary: domains/animals must never import domains/donations. They
  refer to each other by primary-key value only. Add a small test that fails
  if that import ever appears, so I can point to it in ADR-2.

Hard constraints (from CLAUDE.md): bind 0.0.0.0, PORT default 8000, DATA_DIR
default ./data, schema applies itself on boot, no .env required, no Dockerfile
/ compose / .github/workflows / IaC, fewer than 12 dependencies, 15–50 files.
Don't split things into extra files unnecessarily.

Verify before you claim. Show me the actual output of:
- `pytest --cov` with the coverage % for domains/animals (service + models)
- `python app.py` starting, plus curl calls: list animals, create one without
  the admin header (expect 401), create one with it (201), a legal transition
  (200) and an illegal one (409)
- the file count and dependency count

Finally, give me the git commands for this branch as several commits that
follow the natural order (models → repository → service + tests → routes +
wiring → ADR-2), each with a message that explains what changed and why.
Merge with --merge, never --squash.
```

## Prompt for 2026-09-30 (verbatim)

```text
Read CLAUDE.md, assignment_1.md, ADR.md and db/schema.sql before doing anything.
Today is 2026-09-30. The schedule says: feat/donation-impact-ledger. This is the
second feature domain and the data behind the homepage counters (audit fix #1:
numbers computed from real data at request time, never hardcoded).

Git rules as always: do NOT run git commit/push/gh yourself. Write the files,
show me what changed, and give me the exact commands. First check `git status`:
confirm yesterday's animals branch is merged, main is clean and pulled, and then
branch feat/donation-impact-ledger from main. Merge with --merge, never --squash.

────────────────────────────────────────
BEFORE WRITING ANY CODE: confirm these decisions with me
────────────────────────────────────────
My recommendation comes first each time. List all of them back in one message,
tell me where any of them conflicts with CLAUDE.md, assignment_1.md, ADR-2 or
ADR-3, and wait for my answers.

1. Money over the API. Accept "amount_jod" as a STRING like "25.500", check it
   against ^\d{1,5}(\.\d{1,3})?$ BEFORE parsing with Decimal (so "1e3", "NaN",
   "Infinity", "-5", " 5" and "5.1234" are all rejected), then convert to
   integer amount_fils inside the model. Reject a JSON number (float) with a
   400 that says to send a string. Alternative: accept an integer amount_fils.
2. Upper limit per donation: 10,000 JOD, as a named constant
   (MAX_DONATION_FILS). Zero or less is rejected too.
3. Date received: optional received_on (ISO date), which can't be in the future
   and defaults to today. Check whether schema.sql already has this column. If
   not, STOP and tell me, because it's a schema change in ADR-3's territory.
4. The schema contradiction: the comment says "a correction is a new
   compensating row", but CHECK (amount_fils > 0) makes negative rows
   impossible. Recommended: no corrections today. Reword the comment to "mistakes
   are not yet correctable" and name it as a known gap in ADR-4. Alternative: a
   separate reversals table (a schema change and more scope). Optional extra:
   BEFORE UPDATE / BEFORE DELETE triggers so SQLite itself refuses to change a
   ledger row. Tell me if that's worth it or scope creep.
5. Checking earmarked animals: donations declares a one-method AnimalDirectory
   Protocol (exists(animal_id) -> bool). create_app adapts AnimalService to it
   with a small adapter at the composition root, inside neither domain package.
   That's the Adapter pattern, used where it genuinely fits, and exactly what
   ADR-2 promised. Tests use a tiny fake directory. The boundary test must stay
   green IN BOTH DIRECTIONS.
6. Homepage impact stats: total raised (all time), total per purpose, number of
   donations, and number of distinct animals helped through earmarked gifts. NO
   "number of donors", because donor_name is optional and the count would be
   dishonest.
7. "More than 300 pets found homes" is an adoption count, which belongs to the
   animals domain. Recommended: a small public GET /api/animals/stats (counts by
   status) in the animals domain, with the homepage calling both endpoints. Do
   NOT merge them in the backend, because that couples the domains. Ask me
   whether this is today's scope or goes with the frontend days.
8. Money in responses: return both amount_fils (integer) and amount_jod (string
   "25.500"), so the frontend never does currency arithmetic. Format with
   integer division and modulo on fils, never float.
9. Donor privacy: donor names appear ONLY in the staff list, never in /impact,
   logs or error messages.

────────────────────────────────────────
WHAT GETS BUILT, one commit per step
────────────────────────────────────────
1. domains/donations/models.py
   - Donation, NewDonation.from_payload(...), ImpactSummary (frozen dataclasses).
   - DonationPurpose enum: MEDICAL_FUND, FOOD_FUND, GENERAL. Its values must match
     the schema's CHECK constraint exactly. Add a test that proves they match, so
     the two can't drift apart.
   - Validation in the same style as NewAnimal.from_payload: unknown fields
     rejected, required fields, length limits (donor_name, note), dates, and the
     amount rules above. If this duplicates helpers from the animals domain, do
     NOT import across domains. Accept small duplication and tell me where it is
     (it's the price of the ADR-2 boundary, and I'll mention it).
2. domains/donations/repository.py
   - The only donations code that runs SQL: add, list and the aggregate queries.
   - NO update or delete methods at all. Append-only is enforced by the code's
     shape, not just promised. Add a test asserting these methods don't exist.
   - Aggregates use SUM/COUNT/GROUP BY with COALESCE(SUM(...), 0), so an empty
     ledger returns 0, not None. All three purposes appear in the per-purpose
     totals even when a purpose's total is 0.
   - Map rows to dataclasses. sqlite3.Row never leaves this file.
3. domains/donations/service.py + tests/test_donations_service.py
   - DonationService plus a DonationRepository Protocol defined HERE, owned by
     the consumer, the same Dependency Inversion as the animals domain.
   - Impact stats computed at request time from the ledger. Nothing cached,
     hardcoded or stored as a running total.
   - Inject "today" (a clock callable) instead of calling date.today() inside
     the service, so the future-date rule is testable without flaky tests.
     Decide and tell me whether "today" means Asia/Amman or UTC.
   - Tests: every validation rule (including the nasty amount strings), the
     10,000 JOD boundary (exactly at the limit, and 1 fil over), an earmark to a
     missing animal (via the fake directory), append-only, aggregates on an
     empty and on a mixed ledger, per-purpose totals, and distinct animals
     (two gifts to the same animal count once).
4. domains/donations/routes.py + wiring in create_app
   - POST /api/donations: @require_admin (staff record cash and bank
     transfers).
   - GET  /api/donations: @require_admin (donor names are private). Add a
     sensible limit/offset so it can't dump everything unbounded.
   - GET  /api/donations/impact: public, no donor data.
   - No business logic in the handlers. Errors: 400 for validation or a missing
     earmarked animal, 401/503 for auth, 405 for PUT/DELETE. JSON error bodies
     with no stack traces or SQL.
   - Wire DonationService, the SQLite repository and the AnimalDirectory adapter
     in create_app, the only place concrete classes are chosen.
5. Coverage run across both domains. Put the REAL number in README.md, marked
   provisional (final on Oct 4).
6. ADR-4 (testing approach) in the exact assignment_1.md section 5 format
   (Context / Decision / Alternatives considered / Consequences).
   - Prioritised: all 16 transition pairs, validation, the lost race
     (StaleRead), append-only, the aggregates.
   - Left thin, and why: routes.py is excluded from coverage, there are no real
     multi-threaded race tests, no frontend tests yet, Stripe will only ever be
     tested through the fake adapter, and there are no corrections/reversals
     (if decision 4 goes that way).
   - Don't touch ADR 1–3 except the schema comment from decision 4 if I approve
     it, and don't write ADR-5. Tell me the ADR commit dates after this lands
     (it should be 3 distinct dates: Sep 28, 29, 30).

────────────────────────────────────────
SOLID: tell me in one line each where it shows up, so I can defend it
────────────────────────────────────────
- SRP: models build and validate, the repository does SQL, the service holds
  rules and aggregates, routes do HTTP. Formatting money for JSON is one small
  function, not repeated in every handler.
- OCP: adding a fourth purpose means changing the enum + CHECK constraint, not
  if/elif chains. Per-purpose totals iterate the enum.
- LSP: the fake AnimalDirectory and the adapter over AnimalService must behave
  identically (bool in, bool out, no exceptions for "not found").
- ISP: AnimalDirectory has ONE method. The donations domain must not see the
  rest of AnimalService. DonationRepository lists only what the service uses.
- DIP: the service depends on its own Protocols. Concrete classes are injected
  in create_app.
- Patterns: Repository, Dependency Injection, Adapter (AnimalDirectory). Do not
  force anything else. If you think another pattern fits, argue it before
  writing it.

────────────────────────────────────────
CODE SMELLS to avoid
────────────────────────────────────────
Floats anywhere near money. Primitive obsession (purpose as bare strings,
amounts as unlabelled ints: name them *_fils). Magic numbers (10000, 1000
fils/JOD, 3 decimals: all named constants). Feature envy (the service reaching
into animals internals). A god service. Duplicated validation between routes
and models. date.today() hidden inside logic. Aggregates computed in Python
loops when SQL can do it. Bare `except Exception`. Speculative code for Stripe
today: leave a clean seam, don't build it.

────────────────────────────────────────
SECURITY and CORRECTNESS
────────────────────────────────────────
- Parameterised SQL only (`?` placeholders). No f-strings or `%` in SQL, even
  for ORDER BY or LIMIT.
- The amount regex runs before Decimal. Reject bools (True is an int in
  Python), floats, lists and nulls for every typed field.
- Donor names and notes: length-limited, stored as plain text, never logged.
  (React escapes them later. Note in the README that dangerouslySetInnerHTML is
  banned.)
- /impact must not leak individual donations. Aggregates only.
- Staff list: paginated, admin-only.
- ledger inserts go in a transaction. PRAGMA foreign_keys = ON if
  earmarked_animal_id has a foreign key. Tell me if it has none, since the
  domain split may mean the FK was deliberately left out.
- Hard constraints unchanged: bind 0.0.0.0, PORT default 8000, DATA_DIR default
  ./data, schema applies itself on boot, no .env required, no Dockerfile /
  compose / workflows / IaC, fewer than 12 dependencies, 15–50 files.

────────────────────────────────────────
VERIFY: show me the actual output, don't summarise it
────────────────────────────────────────
- pytest --cov=domains --cov-report=term-missing (per file and total, both
  domains).
- python app.py, then curl:
    /api/donations/impact on an empty ledger (all zeros, all three purposes);
    POST a donation without the password → 401, with it → 201;
    an invalid amount ("25.5555", "1e3", 25.5 as a number) → 400;
    an earmark to a missing animal → 400;
    /impact again, showing the new totals;
    PUT and DELETE on /api/donations/<id> → 405.
- The boundary test passing, plus the file count and dependency count.

────────────────────────────────────────
COMMITS: cadence matters
────────────────────────────────────────
Sep 29 holds 12 of 24 commits (50%, over the 40% cap), so today must be split
properly. Give me separate commits, each with a subject plus a body explaining
WHY:
  models → repository → service + tests → routes + wiring (+ adapter)
  → README coverage → ADR-4 (+ schema comment fix, if approved)
Then the PR and `gh pr merge --merge` commands.

Also remind me at the end: ADR-1 is dated 2026-09-25 but was committed Sep 28.
I need to be ready to explain that the decision was made on the 25th.
```

## Prompt for 2026-10-01 (verbatim)

```text
Read CLAUDE.md, assignment_1.md, ADR.md, AI_USAGE.md, db/schema.sql and the whole
domains/donations/ package before doing anything. Today is 2026-10-01.

Git rules as always: do NOT run git commit, push or gh yourself. Write the files,
show me what changed, and give me the exact commands with full commit messages
(subject + body explaining WHY). Merge with --merge, never --squash.

SECRETS RULE, which overrides everything else today: never ask me to paste a key,
never print, echo, log or write any value of STRIPE_SECRET_KEY or
STRIPE_WEBHOOK_SECRET. To check whether they're set, print only "set" / "not
set" and the prefix (sk_test_ / sk_live_ / whsec_), never more characters. If a
key ever appears in output, a file or a diff, stop and tell me so I can roll it.

════════════════════════════════════════
PART 0: start of session
════════════════════════════════════════
- Give me the commands: git checkout main, git pull, git checkout -b
  feat/stripe-donations. Check that yesterday's donations branch is merged and
  main is clean.
- Log this prompt word for word in AI_USAGE.md, in the usual format, as an
  uncommitted change. It goes into the separate docs/ai-usage commit in Part D,
  not into any feature commit.

════════════════════════════════════════
PART A: prep, NO commits
════════════════════════════════════════
I'm doing steps 1–5 myself: a Stripe test-mode account (registered in Spain), the
sk_test_ key set only in my PowerShell session, stripe login, `stripe listen
--forward-to localhost:8000/api/donations/stripe/webhook` with the whsec_ set
in $env:STRIPE_WEBHOOK_SECRET, then the CLI checkout sessions create test with
unit_amount=25500 and then 25505.
- Remind me of the exact test command. Don't run anything that needs the keys.
- When I paste the output, tell me in plain words:
  (1) does Stripe accept JOD on this account;
  (2) is unit_amount in fils (1 JOD = 1000);
  (3) must the last digit be 0 (25505 rejected?);
  (4) what minimum amount Stripe states.
  This settles decisions 3 and 9 below. If JOD is NOT accepted, STOP. We decide
  together, because a second currency would break the fils-only SUM in the
  ledger.

════════════════════════════════════════
DECISIONS: already made, restated so you can check them against the repo
════════════════════════════════════════
Tell me before coding if any of these conflicts with CLAUDE.md, assignment_1.md or
an existing ADR.
1.  ADR-5 = the regional-gateway decision: Stripe as a test-mode reference
    adapter, with PayTabs/HyperPay as the production path, deliberately not
    built. Written after the code works, dated 2026-10-01. Per-staff accounts
    stay argued in the README and move to the report as a second deliberate
    omission.
2.  Pattern claims: ONLY Adapter (StripeGateway, AnimalDirectoryAdapter), DIP and
    DI. Don't claim Strategy. See the pattern honesty table below.
3.  Currency: JOD, if the prep test passes.
4.  Purpose, earmark and optional donor name travel in Checkout session metadata
    and come back inside the signed event. No pending-sessions table.
5.  The ledger records the event's amount_total, NEVER the amount originally
    requested.
6.  "Payments unavailable" = a service check (gateway is None) that answers 503.
    No Null Object class.
7.  Success and cancel URLs are built from PUBLIC_BASE_URL, NEVER from the
    request's Host header (an attacker-controlled Host could redirect donors to
    a phishing page).
8.  Test the real StripeGateway too: verify_event with a locally HMAC-signed
    payload (no network), and create_checkout with stripe.checkout.Session.create
    monkeypatched. That makes ADR-4's "Stripe only through the fake" untrue, so
    fix that one sentence in ADR-4 and say in the commit body that it's a
    correction, not a backfill.
9.  MIN_CHECKOUT_FILS: a named constant set from Stripe's stated minimum. If
    Stripe requires JOD amounts divisible by 10, enforce that in the model
    (NewDonation / checkout validation) with a clear 400, not by letting Stripe
    fail.
10. Accepted risk: the public checkout endpoint can be spammed (rate limiting
    would need Redis, which is forbidden). No money moves without a card, and no
    ledger row without a verified payment. This goes in the report.
11. Donate page (Oct 2): card via Checkout, CliQ alias, and bank transfer (the
    last two recorded by staff). Use CLEARLY MARKED placeholders for the CliQ
    alias and bank details unless I give you the real ones.
12. Frontend today stops at the animal pages.

Two gaps I want you to raise with me, not decide silently:
- A: the earmarked animal can vanish between checkout and payment. The donor has
  already paid, so a 4xx/5xx would make Stripe retry forever and lose the
  record. My proposal: record the donation anyway and keep the earmark, or drop
  it to general and log a warning. Recommend one.
- B: the event's currency isn't jod, or amount_total is outside
  MIN..MAX_DONATION_FILS. Should we log a warning, return 200 and not record it,
  or record it anyway? Recommend one, keeping in mind money has already moved.

════════════════════════════════════════
PART B: feat/stripe-donations, 6 commits (7 if ADR-5 is separate)
════════════════════════════════════════
1. docs: move ADR-5 to the regional-gateway decision. CLAUDE.md ONLY: change
   the ADR-5 line and the Oct 3 schedule row from per-staff accounts to "Stripe
   as a test-mode reference adapter; PayTabs/HyperPay as the production path",
   and add that production-path sentence to the Payments section.
2. feat: read Stripe keys and PUBLIC_BASE_URL from the environment.
   config.py gets stripe_secret_key, stripe_webhook_secret and public_base_url.
   Secrets have NO defaults. Validate public_base_url (http(s) scheme, no
   trailing slash, no path tricks). Add stripe to requirements.txt, pinned to the
   exact version pip installed (show me `pip show stripe`), and update the
   README env table. Config's __repr__ must never print the secret values: use
   dataclass field(repr=False) or equivalent, and add a test for it.
3. feat: add PaymentGateway interface with Stripe and fake adapters.
   domains/donations/payments.py is the ONLY file that imports stripe (add a
   test that enforces this, like the boundary test).
   CheckoutSession(id, url) and PaymentConfirmed(session_id, amount_fils,
   purpose, earmarked_animal_id, donor_name) are our own frozen dataclasses. No
   Stripe object ever leaves this file. StripeGateway translates Stripe errors
   into our own domain exceptions.
4. feat: record paid Checkout sessions idempotently.
   A new table stripe_payments(session_id TEXT NOT NULL UNIQUE, donation_id
   INTEGER NOT NULL REFERENCES donations(id), recorded_at) via CREATE TABLE IF
   NOT EXISTS. One repository method inserts the donation row and the payment
   row in ONE transaction. A replayed session hits the UNIQUE constraint → roll
   back → report "already recorded", not an error. There's still no update or
   delete anywhere in the ledger. Note in the commit body that this is a schema
   change in ADR-3's territory.
5. feat: start checkout and confirm payments in the donation service, plus tests.
   - start_checkout(payload) reuses the existing amount, purpose and earmark
     rules (no duplicated validation), then calls the gateway. It writes NOTHING
     to the ledger.
   - confirm_payment(event) records the donation using the amount from the
     verified event.
   - FakeGateway tests: replay recorded once, unpaid session ignored, bad amount,
     missing earmark (per gap A), payments unavailable (gateway None → error the
     route turns into 503). Plus the real StripeGateway tests from decision 8.
6. feat: expose checkout and the signature-verified webhook.
   Routes, wiring in create_app, the 503 paths, route tests. ADR-5 last, in this
   commit or as a 7th, once the live run works.

WEBHOOK behaviour, fixed by CLAUDE.md, so check the code against every line:
- It reads raw request bytes (request.get_data()) BEFORE any JSON parsing,
  because the signature covers the exact bytes. Never request.json first.
- It verifies with stripe.Webhook.construct_event, using the default timestamp
  tolerance (replay protection).
- A missing or bad Stripe-Signature → 400, nothing written, nothing sensitive
  logged.
- It acts ONLY on checkout.session.completed with payment_status == "paid". Any
  other event → 200 and ignored, so Stripe stops retrying.
- Replay → 200 "already recorded", no second row.
- It is exempt from @require_admin (authenticated by signature instead), and so
  is POST /api/donations/checkout (donors are the public). These are the ONLY
  two exceptions. Comment both in the code, pointing at CLAUDE.md.
- /donate/thanks NEVER writes to the ledger and never trusts query parameters.

════════════════════════════════════════
SOLID: one line each saying where it shows up, so I can defend it
════════════════════════════════════════
- SRP: payments.py talks to Stripe, the repository does SQL, the service decides,
  routes do HTTP. The webhook route must not contain event-handling logic.
- OCP: adding PayTabs means a new PaymentGateway implementation plus one line in
  create_app, with ZERO edits to DonationService. Tell me whether that's
  literally true of the code.
- LSP: FakeGateway and StripeGateway return the same dataclasses and raise the
  same domain exceptions. The service can't tell them apart.
- ISP: PaymentGateway has only what the service calls (create_checkout,
  verify_event). There are no Stripe-specific methods on it.
- DIP: the service owns the PaymentGateway Protocol. The stripe SDK is a detail
  that is injected, never imported by the service.

════════════════════════════════════════
PATTERN HONESTY TABLE: include this in your final summary
════════════════════════════════════════
I'm assessed on creational, structural and behavioral patterns, but I must only
claim what's really there. For each category, tell me what the code actually
has and whether I may claim it:
- Structural: Adapter. StripeGateway adapts the Stripe SDK to PaymentGateway,
  and AnimalDirectoryAdapter adapts AnimalService to AnimalDirectory. CLAIM.
- Creational: create_app is Flask's "application factory", and NewDonation /
  NewAnimal.from_payload are named constructors. Tell me honestly whether either
  counts as GoF Factory Method (I believe not). Config read once at startup is
  NOT a Singleton class, so don't label it one.
- Behavioral: webhook handling that picks behaviour by event type is a
  conditional or dict dispatch, not Strategy or Command. Say so plainly.
If a GoF pattern would genuinely improve something here, argue it before
writing it. Don't add one to fill a category.

════════════════════════════════════════
CODE SMELLS to avoid
════════════════════════════════════════
Stripe types leaking past payments.py. Duplicated amount/purpose/earmark
validation between direct donations and checkout. Magic strings
("checkout.session.completed", "paid", "jod", metadata keys): named constants.
Floats anywhere near money (amount_total is already an integer, so keep it one).
The service reading os.environ directly (config goes through Config only). Bare
`except Exception` around Stripe calls: catch stripe.error.* specifically inside
payments.py. Speculative PayTabs code: leave the seam, don't build it. A
webhook handler that grows into a god function.

════════════════════════════════════════
SECURITY checklist: confirm each one in your summary
════════════════════════════════════════
- sk_live_ key → app still boots, payment endpoints return 503, and the log line
  says "live key refused" WITHOUT any part of the key.
- No keys set → 503 on both payment endpoints, and the rest of the site works.
- Secrets never in logs, error bodies, Config repr, test output or git. Check
  .gitignore covers any local env files.
- Webhook payloads and donor names are never logged in full.
- Metadata is set server-side only, from validated input. Respect Stripe's
  metadata limits (key count and value length) and truncate or reject donor
  names that exceed them.
- Checkout session: mode="payment", card only, currency and amount fixed on the
  server. The client never supplies a price ID or a currency.
- Success and cancel URLs come from PUBLIC_BASE_URL only (decision 7).
- Recorded amount = the event's amount_total (decision 5). Check the currency
  (gap B).
- Idempotency is enforced by the database (UNIQUE) plus the transaction, not by
  a check-then-insert race.
- Parameterised SQL only.
- The checkout endpoint accepts application/json only, with a request size
  limit (MAX_CONTENT_LENGTH).

════════════════════════════════════════
VERIFY: show the actual output
════════════════════════════════════════
- pytest --cov=domains --cov-report=term-missing (both domains + payments.py,
  per file and total).
- A live run with `stripe listen` running:
    POST /api/donations/checkout → Checkout URL (I pay with 4242 4242 4242 4242);
    the webhook arrives → exactly one ledger row → /impact changes;
    stripe events resend <event_id> → still one row;
    a forged signature (curl with a fake header) → 400;
    no keys → 503; sk_live_ dummy key → 503, and show the log line.
- The boundary test (both directions) and the "only payments.py imports stripe"
  test are green. Show the file count and dependency count.

════════════════════════════════════════
PART C: start feat/react-frontend (branch off main AFTER the Stripe branch
merges; the branch itself merges Oct 2). 3–4 commits today
════════════════════════════════════════
1. chore: add Vite + React build tooling at the repo root. package.json +
   lockfile + vite.config.js, output to static/dist, dev proxy /api →
   http://localhost:8000. Deps: react, react-dom, react-router-dom, vite,
   @vitejs/plugin-react (5), which makes 9 declared with stripe (under 12).
   NO manifest in any subfolder.
2. feat: serve the built frontend from Flask with a client-side routing
   fallback. /api/* is never swallowed: an unknown API path gives a JSON 404, not
   index.html. Unknown non-API paths → index.html. Serve files with
   send_from_directory only (no path traversal). A missing static/dist → a clear
   message, not a crash.
3. feat: add api client and router: frontend/src/main.jsx, App.jsx, api.js.
   api.js centralises fetch and error handling (one place, no fetch calls
   scattered through components).
4. feat: add animal list and detail pages: the public view only (vaccinations,
   no medical notes).
Frontend security: no dangerouslySetInnerHTML anywhere, and no secrets in the
frontend. Any VITE_ variable is PUBLIC and shipped to browsers, so Stripe keys
never go near Vite. Checkout is a redirect, so no publishable key is needed.
Don't split every button into its own file (the file count must stay ≤ 50).
Give me the push command for tonight even though it merges Oct 2 (GitHub
records push timestamps, not local dates).

════════════════════════════════════════
PART D: end of session
════════════════════════════════════════
- Ask me for my own-words explanation of today's work and add it to
  AI_USAGE.md. Don't write it for me.
- Then give me the commands for a separate branch/commit
  docs/ai-usage-2026-10-01 containing only AI_USAGE.md.
- Show me the commit count per day after today (target: ~10 commits + merges on
  Oct 1, ~46 total, no day above ~28%).

PRIORITY if we run short on time: the Stripe branch and its tests first, then
ADR-5, then the frontend commits.
```

## Prompt for 2026-10-02 (verbatim)

```text
Read CLAUDE.md, assignment_1.md, ADR.md, AI_USAGE.md, README.md, db/schema.sql,
app.py, config.py, the whole domains/ folder and frontend/src/ before doing
anything. Today is 2026-10-02.

Git rules as always: do NOT run git commit, push or gh yourself. Write the files,
show me what changed, and give me the exact commands with full commit messages
(subject + body explaining WHY). Merge with --merge, never --squash. Secrets rule
from yesterday still applies: never print, log or write any key or password
value, only "set" / "not set" and the prefix.

════════════════════════════════════════
PART 0: start of session (no commits)
════════════════════════════════════════
- Give me the commands to check out main and pull. Confirm feat/stripe-donations
  is merged, and that feat/react-frontend exists on the remote with its 4 commits.
- Log this prompt word for word in AI_USAGE.md as an uncommitted change. It goes
  into the separate docs/ai-usage-2026-10-02 commit in Part 4, never into a
  feature commit.
- Branch order, to avoid clashes in app.py:
    a. feat/placement-requests  (from main, merged first)
    b. feat/animal-photos       (from main AFTER a is merged)
    c. feat/react-frontend      (existing branch; merge main into it after a and
                                 b are merged, then do the final build)

════════════════════════════════════════
DECISIONS: confirm these against the repo before coding
════════════════════════════════════════
Tell me first if any of these conflicts with CLAUDE.md, assignment_1.md, an ADR
or the existing schema. Don't silently pick one.
1. A third public write endpoint. CLAUDE.md says there are exactly two exceptions
   to @require_admin, both for Stripe. POST /api/animals/<id>/requests becomes a
   named THIRD exception, added to CLAUDE.md in its own commit. It only creates
   an open request and never changes an animal's status. Only a staff decision
   does that.
2. Declining a request: if the animal is pending and no other open adoption
   request remains, it goes back to available automatically. Otherwise it stays
   pending.
3. Applicants' personal data (name, email, message): staff-only, never logged,
   never in public JSON, never in error messages, with length limits. No
   automatic emails (that would need SMTP, an outside dependency), so staff
   reply by hand.
4. Spam: no rate limiting (it would need Redis). One cheap measure: a hidden
   honeypot field. If it's filled in, answer exactly as if the request succeeded
   (same status and body shape) but store nothing, so bots learn nothing.
5. Photos: add Pillow (dependency 11 of 12, pinned to the exact installed
   version) and re-encode every upload as WebP. This strips ALL metadata,
   including GPS coordinates that could reveal a foster family's home. It caps
   the longest side at 1600 px and rejects corrupt files and decompression bombs.
6. CliQ and bank details come from environment variables (CLIQ_ALIAS,
   BANK_NAME, BANK_IBAN, BANK_ACCOUNT_NAME) through Config, served by a public
   GET /api/donations/offline-methods. Unset means the section is hidden. For
   the demo, use obvious placeholders like RAHMEH-DEMO, set in my shell, never
   in source.
7. Bilingual: the header and page title only. A full Arabic RTL version is
   future work, named in the report.
8. No staff pages before the deadline. A README section gives one
   ready-to-paste command per staff task, and it's named as a known gap.

Gaps I want you to raise with me, not decide silently:
- C: an animal is already pending and staff approve a SECOND adoption request.
  pending → pending is an illegal transition. Should the approval fail with 409,
  or should approving be refused while another approved request exists?
  Recommend one.
- D: when an animal finally becomes adopted, what happens to its other open
  requests (adoption AND foster)? I'd expect them to be declined automatically,
  in the same transaction. Confirm or argue otherwise.
- E: can people submit requests for a PENDING animal? Recommend one.
- F: the photo version number in photo_url. Can it come from the file's
  modification time (no schema change), or does it need a column (a schema
  change in ADR-3's territory)? Prefer no schema change, and tell me the
  trade-off.

════════════════════════════════════════
PART 1: feat/placement-requests (audit fix #3, a MUST), about 5 commits
════════════════════════════════════════
The placement_requests table already exists in schema.sql, so there should be
no schema change. If the table doesn't match what's needed, STOP and tell me.
1. docs: CLAUDE.md, adding the third public endpoint as a named exception
   (decision 1).
2. models.py: RequestKind (ADOPTION, FOSTER), RequestOutcome (OPEN, APPROVED,
   DECLINED), the PlacementRequest dataclass, and
   NewPlacementRequest.from_payload. It covers name, email and message length
   limits, a BASIC email-shape check (no giant regex), unknown fields rejected,
   and the honeypot field recognised. The enum values must match the schema's
   CHECK constraints, with a test like the donations one.
3. repository.py: add_request, list_requests (by animal_id, or open only), and
   decide_request(id, expected=OPEN, outcome), which is race-safe through
   UPDATE ... WHERE outcome = 'open' with the rowcount checked (the same trick
   as status changes).
4. service.py + tests:
   - Submitting is refused for an adopted animal, and a foster request is
     refused for an animal that's already fostering (plus gap E).
   - Approving ADOPTION: available | fostering → pending, using the existing
     check_transition. Never bypass it.
   - Approving FOSTER: available → fostering.
   - Declining changes only the request, plus decision 2.
   - The request decision and the status change happen in ONE transaction:
     either both land or neither does.
   - Tests: every kind × status combination (parametrised, like the 16
     transition pairs), the lost race on decide_request (two staff deciding at
     once, only one wins), every validation rule, the honeypot, gaps C/D/E as
     decided, and that a failed status change rolls back the decision.
5. routes.py + wiring:
   - public  POST /api/animals/<id>/requests (JSON only), commented as the third
     exception;
   - staff   GET  /api/requests?status=open;
   - staff   POST /api/requests/<id>/decision.
   Route tests prove the public can't read requests (401/503) and that public
   animal JSON never contains applicant data.

Keep this in the animals domain. It's about animals' placement, and it must not
import donations.

════════════════════════════════════════
PART 2: feat/animal-photos, about 3 commits (CUT THIS FIRST if time runs short)
════════════════════════════════════════
- Staff PUT /api/animals/<id>/photo takes the raw image body (Content-Type
  image/jpeg | image/png | image/webp), up to 2 MB. Raise the 64 KiB
  MAX_CONTENT_LENGTH for THIS ROUTE ONLY (Flask 3.1 lets you set
  request.max_content_length per request). Every other route keeps 64 KiB, and
  a test proves it.
- Public GET /api/animals/<id>/photo serves image/webp with
  X-Content-Type-Options: nosniff and sensible cache headers.
- Public animal JSON gains photo_url, null when there's no photo, with a version
  value (gap F) so a replaced photo isn't served stale.
- Storage: DATA_DIR/photos/<animal_id>.webp. The filename comes from the integer
  id ONLY, never from the upload, so no path traversal or filename tricks are
  possible. Write to a temp file in the same folder and then os.replace, so a
  crash never leaves half a photo. The folder is created on boot (no manual
  step).
- Design: a PhotoStore Protocol owned by the animal service (save, load,
  exists/version), with FileSystemPhotoStore behind it, injected in create_app.
  Tests use a temporary folder (tmp_path). Image processing (Pillow) lives in
  ONE place, and the service never imports Pillow directly.
- Pillow safety: set Image.MAX_IMAGE_PIXELS explicitly, call verify() and then
  reopen before processing, check the DECODED format matches the claimed
  Content-Type, convert the mode, thumbnail to 1600 px, and save as WebP with no
  exif.
- Tests: an oversized body (413), the wrong Content-Type (415), a file that
  claims to be JPEG but isn't (400), a decompression bomb (400), replacing a
  photo (the version changes), that the public can't upload, a missing animal
  (404), and PROOF that GPS is gone: upload a JPEG with GPS exif, then show the
  stored WebP has no exif.

════════════════════════════════════════
PART 3: finish feat/react-frontend and merge it, about 5 commits
════════════════════════════════════════
First merge main into the branch (after Parts 1 and 2 are merged) so it has the
new endpoints.
1. feat: GET /api/donations/offline-methods (decision 6), with config fields,
   tests and the README env table. Backend, but it exists for the donate page.
2. Homepage / (audit fix #1, made visible):
   - live counters: "N animals found homes" (the adopted count from
     /api/animals/stats), "X JOD raised for their care" and "N animals helped by
     earmarked gifts" (from /api/donations/impact);
   - three featured animals;
   - Meet the animals and Donate buttons.
   Show the numbers exactly as the API formats them (amount_jod is a string), so
   the frontend does no money arithmetic. While loading or on an error, show a
   neutral state, NEVER a made-up number.
3. Donate page /donate (audit fix #2), linked from every page:
   - amount chips 5 / 10 / 25 / 50 JOD plus your own amount, sent as STRINGS
     ("25.000"), never JS numbers. Client-side hints only; the server decides,
     and its 400 message is shown.
   - purpose cards (medical / food / general, one kind sentence each), an
     optional name, and a hidden honeypot is NOT needed here (checkout already
     has its own accepted risk).
   - /donate?animal=1 pre-fills "for <animal name>", fetched from the API, so
     the name is never taken from the URL and shown raw.
   - the note: "Card payments are charged in US dollars at the Central Bank of
     Jordan's fixed rate."
   - on 503, a gentle message pointing to CliQ and bank transfer from
     offline-methods, hidden if unset.
4. The adopt / foster form on each profile posts to Part 1's endpoint, with the
   honeypot field visually hidden and aria-hidden, tabindex -1 and
   autocomplete off, so screen readers and keyboard users never reach it. Show a
   clear confirmation and the server's validation messages. This is the visible
   end of fix #3.
   Thank-you page /donate/thanks: warm thanks plus "your gift appears in our
   totals once the payment is confirmed". It NEVER reads the address bar.
5. The bilingual header: use the Arabic name EXACTLY as written in CLAUDE.md
   (جمعية الرحمة للرفق بالحيوان), copied from that file, never retyped, marked
   lang="ar" dir="rtl" on its own element. Check that photo_url shows real
   photos on cards and profiles, with the species drawing as the fallback.
   Then: npm run build, commit static/dist, and the README frontend + staff
   commands section (decision 8). Every staff curl reads the password from an
   environment variable ($env:ADMIN_PASSWORD), never a literal.
   Then the PR and the merge commands.

════════════════════════════════════════
SOLID: one line each saying where it shows up today
════════════════════════════════════════
- SRP: AnimalService must not become a god class. Tell me whether placement
  requests belong in a separate small service (e.g. PlacementService in the
  animals domain, sharing the repository and check_transition) or in
  AnimalService, and why. Image processing is not the service's job.
- OCP: adding a third request kind (e.g. "sponsor") should mean an enum value
  plus a rule-table entry, not new if/elif chains. Use a mapping from
  RequestKind to target status where it reads cleanly.
- LSP: FileSystemPhotoStore and any test store behave the same (same return
  types, same exceptions for "no photo").
- ISP: PhotoStore has only what the service calls. Public serializers expose
  only public fields.
- DIP: the service owns PhotoStore and the repository Protocols. Pillow and the
  filesystem are details injected in create_app.

════════════════════════════════════════
PATTERN HONESTY TABLE: include it again in your final summary
════════════════════════════════════════
For creational, structural and behavioral patterns, say what today's code
actually has and whether I may claim it. My expectation: FileSystemPhotoStore
is Dependency Inversion behind a Protocol, not GoF Adapter (nothing incompatible
is being adapted), unless you can argue the Pillow wrapper is. The
RequestKind → status mapping is a lookup table, not Strategy. The one-transaction
decision is a unit of work, which isn't on my list. Don't add a pattern to fill
a category. Only Adapter (StripeGateway, AnimalDirectoryAdapter), DIP and DI
remain claimed unless you argue otherwise first.

════════════════════════════════════════
CODE SMELLS to avoid
════════════════════════════════════════
Backend: a god service; check_transition duplicated or bypassed; email or length
validation copied across domains (accept small duplication over a cross-domain
import, and tell me where it is); magic numbers (2 MB, 1600 px, field lengths:
named constants); magic strings for outcomes and kinds; open() calls scattered
outside the photo store; bare except.
Frontend: fetch outside api.js; giant 400-line components (but don't explode the
file count either; the total must stay within 15–50 files excluding lockfiles,
node_modules, .venv and static/dist if it's excluded from the count, so
check how CLAUDE.md counts it); prop drilling more than two levels; money
arithmetic or float amounts in JS; copy-pasted form logic between the donate
and request forms; hardcoded CliQ/bank details.

════════════════════════════════════════
SECURITY checklist: confirm each item in your summary
════════════════════════════════════════
- @require_admin on every new staff route. The public request POST is the ONLY
  new exception and is documented in CLAUDE.md.
- Applicant name, email and message never appear in logs, public JSON or error
  bodies.
- Parameterised SQL only.
- decide_request is race-safe, and the decision + status change are atomic.
- Photo upload: per-route size limit, decoded-type check, re-encoding (GPS
  stripped), the MAX_IMAGE_PIXELS bomb guard, id-only filenames, atomic write,
  nosniff on serve.
- Offline payment details come only from env vars, and placeholders are clearly
  fake.
- Frontend: no dangerouslySetInnerHTML; nothing from the URL rendered without
  going through the API; no secrets or VITE_ variables holding anything
  private; the honeypot is invisible to assistive tech; the build in
  static/dist contains no keys (grep it for sk_, whsec_ and the admin variable
  name and show me the result).

════════════════════════════════════════
VERIFY: show the actual output
════════════════════════════════════════
- pytest --cov=domains --cov-report=term-missing, per file and total, after
  each branch.
- Part 1 live: submit a request (public, 201), the honeypot (same response, no
  row), list as public (401), list as staff, approve adoption (the animal goes
  to pending), decline the only request (back to available), and approve on a
  decided request (409).
- Part 2 live: upload as staff, GET the photo, photo_url appears in public JSON,
  a 3 MB upload → 413, a fake JPEG → 400, and the exif/GPS proof.
- Part 3: python app.py serving the BUILT site. Walk the homepage counters, the
  donate flow to Stripe Checkout (test card 4242), /donate/thanks, the request
  form on a profile, the 503 fallback (keys unset), and the Arabic header. Take
  screenshots of the homepage, donate page and a profile.
- The boundary tests (both directions + only payments.py imports stripe) are
  green, and show the file count and dependency count (expect 11).

════════════════════════════════════════
PART 4: end of session
════════════════════════════════════════
- Ask me for my own-words explanation of today's work and add it to
  AI_USAGE.md. Don't write it for me.
- Then the commands for the separate docs/ai-usage-2026-10-02 commit containing
  only AI_USAGE.md.
- Show the commit count per day (target: about 12 on Oct 2, about 66 total, no
  day above about 25%).

PRIORITY if time runs short (the brief's order: domains and tests, then docs,
then frontend):
  1. Part 1, placement requests: MUST.
  2. Part 3, the homepage counters, donate page, request form, build and merge:
     MUST (this makes the three audit fixes visible).
  3. Part 2, photo upload: CUT FIRST. The drawings already stand in, so name it
     as next work in the report.
```

## Prompt for 2026-11-18 (verbatim)

```text
BEFORE TOUCHING ANYTHING
- Explore the repo: service layout, each db.py, every repository, the current SQLite schema and triggers, the tests and coverage config, the ADRs, the setup guide, and the AI_USAGE file with its existing row format.
- Read the setup guide in full. It warns that Azure's own CORS setting breaks POST requests, which is why CORS is handled in code (step 8).
- Give me a short plan listing anything ambiguous or risky, then continue unless something actually blocks you.

GROUND RULES
- One commit per numbered step, with a clear message.
- Migrations and the runner never drop anything. (Test setup may create and drop its own throwaway test database; that is the only exception.)
- No secrets in any committed file: Dockerfiles, compose, env examples, docs. Local passwords come from my shell environment, and compose should fail loudly if a variable is missing (${VAR:?message}).
- Don't invent facts in ADRs or docs. Base them on what the repo actually does and the decisions below.
- Write prose (docs, ADRs, comments, commit messages) in a natural, direct tone. No em dashes.
- Run the tests after each step. If something fails or you skip something, say so plainly in your final report.

=== BRANCH feat/sqlserver-migrations ===

1. Create the branch from the current main state.

2. Add `pymssql` to each service's dependencies. Rewrite each `db.py` to:
   - connect using `DATABASE_URL`;
   - retry with backoff while the database wakes up (Azure error 40613, pymssql errors 20002/20003), with a sensible cap on attempts and total wait;
   - use encrypted connections for Azure.

3. Write `migrate.py`, our own small runner (no Alembic or similar):
   - applies `migrations/NNN_*.sql` in order;
   - records each applied file in a `schema_migrations` table, so a second start applies nothing;
   - never drops anything;
   - handles `GO`-free scripts cleanly and runs each migration in a transaction where SQL Server allows it.

4. Write `001_init.sql` per service in SQL Server's dialect:
   - `IDENTITY` replaces `AUTOINCREMENT`, `NVARCHAR` replaces `TEXT`, `DATETIME2` stores dates;
   - append-only triggers become `INSTEAD OF UPDATE, DELETE` triggers;
   - the unique constraint on the Stripe session id stays.

5. Port every repository's SQL:
   - `?` placeholders become `%s`;
   - `LIMIT` becomes `OFFSET ... FETCH`;
   - new ids come back through `OUTPUT INSERTED.id`;
   - `datetime('now')` becomes `SYSUTCDATETIME()`;
   - the table-list query is ported too.

6. Move photos from disk into an `animal_photos` table (`VARBINARY(MAX)`), because a Container App's disk is wiped when it scales to zero. Add the migration, update the repository and endpoints that read and write photos, and remove the on-disk photo handling. Keep the API contract the website relies on unchanged unless you tell me why it can't be.

7. Tests run against a real SQL Server container, with a fresh database per test run (create a uniquely named database at session start, drop it at the end). Coverage must stay at 70% or above per service. The target is still 100%, so tell me where the gaps are and close the cheap ones.

8. CORS in each service's code, allowing only the origins in `CORS_ORIGINS` (env var, comma separated). No wildcard. Preflight must work for POST. Compose needs this too, because there the browser calls the services directly. Add tests for allowed and disallowed origins.

9. Write ADR-7 (data and migrations): why SQL Server, why our own migration runner, why photos live in the database, how the cold-start retry works. Set ADR-1 and ADR-3 to `Superseded by [7]` and keep their original content. Follow the existing ADR format and numbering.

=== BRANCH feat/containers (branch off feat/sqlserver-migrations, since the images run its migrations) ===

10. Three Dockerfiles, one per service:
   - pinned `python` base image (specific version tag, not `latest`);
   - non-root user;
   - no `COPY . .`, copy only what each service needs, plus a `.dockerignore`;
   - no secrets baked in;
   - `gunicorn` in production, with migrations run before it starts (small entrypoint, and the app must not start if migrations fail).

11. `docker-compose.yml`:
   - one SQL Server, plus a one-off `db-init` service that runs `db/init.sql` (three databases, three logins, each login limited to its own database; write `db/init.sql` too and make it safe to run twice);
   - the three services, which wait for the database to be healthy and init to be done;
   - `nginx:alpine` serving the website;
   - local passwords come from my shell, never from a file;
   - set `CORS_ORIGINS` so the website's origin is allowed.

12. Verify from a clean start (`docker compose down -v` first) that `docker compose up --build` works end to end. Then run `docker compose stop animals` and take a screenshot of what the site shows. That screenshot is report evidence for partial failure, so save it under `docs/evidence/` with a descriptive name. Use whatever browser tooling you have. If you can't take it, stop and tell me exactly what to capture. Bring the stack back up afterwards.

13. Add an AI_USAGE row for each Dockerfile (three) and for the compose file, following the existing row format. Each row must include a question about one specific line of that file. Write the question only. Do not write the answer, I'll answer them myself.

WHEN YOU FINISH
Give me a short report: what's done per step, test and coverage numbers per service, anything you skipped or couldn't verify, and the exact commands I need to run locally (including which env vars I must export).
```

## Prompt for 2026-11-19 (verbatim)

```text
You're continuing in my repo for the university software development project: three Python services (animals, donations and a third one, check the repo), a static website, SQL Server migrations and containers already done on earlier branches. Today's work is three branches in order: CI, then health and contract, then Terraform and CD. Read before you write.

BEFORE TOUCHING ANYTHING
- Check which earlier branches are merged. Branch feat/ci from the latest finished work (main if everything is merged, otherwise feat/containers), then stack feat/health-and-contract on feat/ci and feat/terraform-cd on feat/health-and-contract. Tell me which base you used.
- Re-read the existing Dockerfiles, compose file, db.py and migrate.py, the tests, the ADRs, the setup guide and the AI_USAGE format.
- Find the brief in the repo (look for the document containing section 8a, the system.json/system sample, and any Azure naming rules). If you can't find it, stop and tell me instead of guessing the sample.
- Give me a short plan with anything ambiguous, then continue unless something truly blocks you.

GROUND RULES
- Nothing runs against Azure. No `az login`, no `terraform apply`, no `terraform plan` that needs credentials. Terraform work is written and checked locally only.
- No secrets in committed files. Placeholders where my prefix or IDs are needed, for example `<PREFIX>`, and list each placeholder in your final report.
- Pin versions: Docker images by explicit tag, GitHub Actions by major version (or SHA), ruff by exact version.
- Do not weaken checks to get green. If you silence a lint rule or lower a threshold, justify it in a comment and in your report.
- Write prose (docs, ADRs, comments, commit messages) in a natural, direct tone. No em dashes.
- Don't invent facts in ADR-8 or any doc. Only state what the code and Terraform actually define.
- COMMIT BUDGET: no more than 8 commits in total across all three branches today. Suggested split: feat/ci 2, feat/health-and-contract 3, feat/terraform-cd 3. Group steps into commits sensibly, and put the AI_USAGE rows into the commit that adds the files they cover.
- Run the tests after each step. Report failures and skipped checks honestly.

DECISIONS ALREADY MADE (follow these)
- The health check's write goes to a new tiny `health_probe` table, not to a real domain table with a rollback.
- OpenAPI files are written by hand, with a test comparing them to Flask's route list. No generator plugin.
- The SQL server admin login uses a password stored as the GitHub secret `SQL_ADMIN_PASSWORD` (passed to Terraform as a sensitive variable). No Entra admin.
- If the Terraform provider can't set the Azure SQL free offer, fall back to an `az` step in the pipeline that sets it on the databases, and say so clearly in the report and in ADR-8.

=== BRANCH feat/ci ===

1. Lint with ruff.
   - Pin ruff in each service's `requirements.txt`.
   - Put config in a `ruff.toml` inside each service folder (a config file, not a manifest).
   - Run it and fix whatever it flags. Prefer fixing the code over ignoring rules.

2. Create `.github/workflows/ci.yml`.
   - Triggers: `push` on all branches except `main` (`branches-ignore: [main]`), `pull_request`, and `workflow_call` so CD can call it.
   - One job per service. Each uses a SQL Server service container (pinned `mcr.microsoft.com/mssql/server` tag, with a healthcheck) and does: install, ruff check (and format check if the repo uses it), run the tests against the container, fail below 70% coverage.
   - The SA password for the throwaway CI container is a CI-only value, defined once as workflow-level env and labeled as such. It must never be reused anywhere else. Flag this in your report so I can veto it.
   - Add a job that builds all three images with `docker/build-push-action`, `push: false`, `provenance: false`, passing `GIT_SHA` as a build arg (this arg is added in step 3, so wire it in once that exists).
   - Set minimal `permissions` (contents: read) and cache pip where it helps.

=== BRANCH feat/health-and-contract ===

3. `GET /health` on each service, replacing `/api/health` (update every reference: website, compose, tests, docs).
   - Returns 200 `{"status":"ok","db":"ok","version":"<git sha>"}` when the service can read and write its own database, and 503 otherwise (same JSON shape with `"status":"error"` and `"db":"error"`, no internals or exception text leaked).
   - The write goes to a `health_probe` table created by a new migration in each service (tiny table, bounded size: upsert a single row, do not grow forever).
   - The git sha comes from a build argument `GIT_SHA` in each Dockerfile, exposed as an env var, and is `"dev"` when not set. Compose passes it through.
   - Update the compose healthchecks to use `/health`. The images are slim, so use a Python one-liner or similar for the check, not `curl`, unless curl is already installed.
   - Tests cover healthy, DB-down (503), and the `dev` default.

4. Fix the 3.9 s timeout. Find it in the donations service's call to the animals service. The whole call, including the name lookup, gets ONE deadline (compute a deadline once and pass the remaining time to each request, rather than a per-request timeout). Add a test with a deliberately slow lookup that proves the overall deadline holds. Explain in one or two sentences in your report what the bug was.

5. Write `openapi.yaml` per service by hand (OpenAPI 3.x), including `/health`.
   - Add a test per service that fails if a Flask route is missing from the OpenAPI file, or if an OpenAPI path or method has no Flask route. Ignore Flask's built-in `static` route and automatic HEAD/OPTIONS.
   - The endpoints that donations calls on animals must match exactly between donations' client code, the animals Flask routes and animals' `openapi.yaml` (paths, methods, parameters, response codes). Add a test or check that makes drift fail.

6. Create `system.schema.json` and `system.yaml`.
   - Write `system.schema.json` from the brief's section 8a sample (none was provided as a file). Keep it faithful to that sample, and tell me about any field you had to interpret.
   - `system.yaml` describes the three services, their environment variables (names only, never values), the calls between them, and the Azure resource names (placeholders such as `<PREFIX>` where my prefix is needed).
   - Add a CI job (or steps) that validates `system.yaml` against `system.schema.json` and validates each `openapi.yaml` against the OpenAPI 3 specification (for example with `openapi-spec-validator` and `jsonschema`, pinned). Install these in the CI job only, not in the service images.

=== BRANCH feat/terraform-cd ===

7. Write `infra/*.tf`.
   - A Container Apps environment and three Container Apps: min replicas 0, max replicas 1, HTTPS ingress, startup and readiness probes on `/health`, secrets as `secret` blocks (referenced from env vars via secret_name), images from GHCR by tag.
   - An Azure SQL server with three serverless databases on the free offer, and the "allow Azure services" firewall rule (0.0.0.0 to 0.0.0.0).
   - Everything is a variable: prefix, region, SQL region, image tags (one per service). The SQL admin password is a sensitive variable.
   - Register NO providers (no `provider` blocks; the bootstrap does that). You may declare `required_providers` only if needed for validation, and tell me if you did.
   - Check the current provider documentation for how to set the free offer on a database. If it can't be set, use the fallback decided above.
   - Add outputs the CD needs (the three app FQDNs, the storage account static website info if the website is in scope of the Terraform, otherwise state clearly what the bootstrap must already provide).
   - It must pass `terraform fmt -check` and `terraform validate` locally. If `terraform init` can't download providers in this environment, say so plainly, run what you can (`fmt -check`, and `validate` if possible), and do not claim a check passed that didn't run.

8. Write `.github/workflows/cd.yml`, which only runs on `main`.
   - Calls CI first (`uses: ./.github/workflows/ci.yml`) and everything else `needs` it.
   - Signs in to Azure with OIDC (`azure/login`, with `id-token: write`), no client secrets.
   - Builds and pushes the three images to GHCR tagged with the commit SHA (with `GIT_SHA` build arg, `provenance: false`), then runs `terraform apply -auto-approve` with the image tags and `SQL_ADMIN_PASSWORD` passed in.
   - Builds the website with a generated `config.js` (service URLs from Terraform outputs) and uploads it to `$web` with cache headers: `config.js` and `index.html` no-cache, other assets long-lived.
   - Polls `/health` on every service for up to 5 minutes and fails the run if any service doesn't return 200 with `"status":"ok"`.
   - Uses a `concurrency` group so two deploys don't overlap, and minimal `permissions` per job.
   - At the top of the file (as a comment) AND in a short doc, list every GitHub secret and variable it expects, with what each is for. Include the Terraform state backend settings if you used a backend.

9. Write ADR-8 (deployment and infrastructure), based ONLY on what the Terraform and workflows define. Mark anything that depends on the first real deploy as "to confirm" (for example actual FQDNs, whether the free offer applied, cold start timing). Follow the existing ADR format and numbering.

=== WRAP-UP ===

110. AI_USAGE: you don't need to log every interaction, only the major ones. Add a single row for this task prompt itself (the prompt I gave you today), following the existing row format. Then add one row for each workflow file (ci.yml, cd.yml) and one for each `.tf` file, each with a question about one specific line of that file. Write the QUESTIONS ONLY. Do not write the answers, I'll answer them myself.

11. Count your commits. It must be 8 or fewer across all three branches.

WHEN YOU FINISH
Give me a short report:
- what's done per step and what's not;
- test and coverage numbers per service;
- which checks you could not run and why;
- every placeholder I need to fill and every GitHub secret and variable I need to create;
- the exact git commands per branch (create, push, and open the PR, in order), without running the pushes yourself.
```

## Prompt for 2026-11-25 (verbatim)

```text
# Task: DevSecOps pipeline (Part B) and hand-written scanners (Part C)

Items 1 to 4 (migration runner, DB connection, role checks, courses CRUD, tests, UI shell, tooling, ADRs) are covered in a separate brief and live on other branches. This brief covers items 5 to 11. Start by reading the repo: every workflow in `.github/workflows/`, every Dockerfile, `infra/`, the service folders, `ui/`, the website folder, the README and the existing ADRs. Match existing conventions. If anything here conflicts with what the repo already does (for example `infra/` is Bicep when I assumed Terraform), stop and tell me before choosing.

Do the two parts on two separate branches, both created from `main`:
- Part B on `feat/devsecops-pipeline` (items 5 to 8)
- Part C on `feat/hand-written-scanners` (items 9 to 11)

`cd.yml` is edited on both branches, so keep each edit to `cd.yml` minimal and isolated (one added job or one `needs` line) to avoid painful merge conflicts. One commit per numbered item, conventional commit messages. Never push to `main`.

SAST and SCA are today. DAST is on Friday: do NOT build it, but structure `scanners.yml` so a `dast` job can be added later without restructuring anything.

---

## Part B: `feat/devsecops-pipeline`

### 5. Supply chain hardening
- Pin every `uses:` in every workflow to a full 40 character commit SHA, with the human version in a trailing comment (`uses: actions/checkout@<sha> # v4.2.2`). Includes third party and first party actions. Local reusable workflow calls (`./.github/workflows/x.yml`) cannot and need not be pinned.
- Resolve SHAs from the real repositories (`gh api`, `git ls-remote`). Never guess or invent a SHA. For annotated tags, dereference to the underlying commit (`^{}`), not the tag object. Verify each SHA actually belongs to the stated tag before writing it.
- Set top level `permissions: {}` or `contents: read` on every workflow, then grant extra permissions per job, only what that job needs and with a comment saying why. Check every existing workflow, not just the new ones, and fix over broad ones (`write-all`, missing block). Remember a `workflow_call` workflow can only receive up to what its caller grants, so check the caller permissions in `cd.yml`.
- Avoid `pull_request_target`, avoid interpolating `${{ github.event.* }}` directly into `run:` steps (pass through `env:`), and set `persist-credentials: false` on checkouts that do not push.
- Pin each Dockerfile base image by digest, keeping the tag readable: `python:3.12-slim@sha256:<digest>`. Get the digest of the multi-arch index (for example `docker buildx imagetools inspect` or `crane digest`), not a single platform manifest, unless our deploy target is one fixed architecture, in which case tell me. This must stay compatible with the Rego rule "no `latest` tag" in item 8. Multi-stage builds: pin every `FROM`.

### 6. `.github/dependabot.yml`
- `pip`: one entry per service folder (find them, do not assume names), `directory` set to that folder.
- `npm`: `/ui`.
- `github-actions`: `/`.
- `docker`: one entry per folder containing a Dockerfile.
- Weekly schedule on all. Set `open-pull-requests-limit`, sensible labels, and group minor and patch updates to reduce PR noise. Security updates should still come through ungrouped if the config allows it.
- Validate the YAML against the Dependabot schema or at least lint it. Every directory referenced must exist.

### 7. `.pre-commit-config.yaml`
- Hooks: ruff (lint with `--fix` and format) and gitleaks. Pin `rev` to a SHA or exact tag, following the same pinning philosophy as item 5.
- Add a short README section: `pip install pre-commit`, `pre-commit install`, and how to run `pre-commit run --all-files`.
- Run it once across the repo and report what it found. Do not mass reformat unrelated files without telling me. If ruff would reformat a lot, make that a separate commit.

### 8. `security.yml` (use real tools, do not hand write scanners here)
Triggers: `push`, `pull_request`, `workflow_call`, and a weekly `schedule` cron (pick an off peak minute, not `0 0`). Add `concurrency` with cancel in progress for PRs. `cd.yml` must call this workflow and gate deployment on it (`needs:`).

Jobs:
- **Trivy image scan**: build each service image (and the website/UI image if it has one) and scan it. Fail on HIGH and CRITICAL. Decide explicitly about `ignore-unfixed` and document the choice in a comment. Matrix over images, `fail-fast: false` so I see all results.
- **Trivy config scan**: scan `infra/` and the Dockerfiles as misconfiguration (`trivy config`), failing on HIGH and CRITICAL.
- **gitleaks**: scan the whole Git history, so `fetch-depth: 0`. Prefer running the gitleaks binary or the action in a way that needs no paid license; check what the action requires and tell me if a license is needed.
- **Conftest**: apply Rego policies we write ourselves in `policy/`. Check how `infra/` is defined first. Terraform HCL can be parsed by Conftest directly, Bicep needs compiling to JSON first (add that step if so). Policies:
  - Container Apps: `min_replicas = 0`, `max_replicas = 1`, HTTPS only ingress (no insecure connections allowed, `allowInsecure` false or equivalent).
  - Dockerfiles: a non root `USER` exists and is the last `USER` instruction in the final stage, and no base image uses `latest` (also flag an untagged `FROM`, which defaults to latest).
  - Write the policies so each violation message says what is wrong and which resource or line. Add Rego unit tests (`opa test` or `conftest verify`) with passing and failing fixtures in `policy/` and run them in the workflow too.
- Upload SARIF to code scanning only if it is available for this repo (check visibility and plan). If not, skip it and say so. Do not break the job if it is unavailable.

Smells to avoid here: copy pasted job blocks (use matrix or reusable steps), `continue-on-error: true` hiding failures, `|| true` after scanners, unpinned tool versions (pin Trivy, gitleaks and conftest versions or action SHAs), secrets echoed into logs, and one giant job that does everything.

---

## Part C: `feat/hand-written-scanners`

All scanners are Python, standard library only (no new dependencies), type hinted, with a small `main()` and the logic in testable pure functions. Tests use `pytest` if the repo already does, otherwise `unittest`. Match the repo.

### 9. `security/sast.py`
Our own rules. Python files via the `ast` module (services). The website JavaScript via text rules (regex or a simple line scanner, with comments and string contents handled sensibly). Rules, each with a stable rule id:
- SQL built from strings and passed to `execute()` or `executemany()`: f-strings, `%` formatting, `.format()`, and `+` concatenation, including when the string is first assigned to a variable then passed in. Parameterised queries (`execute(sql, params)` with a constant `sql`) must pass.
- `eval` / `exec` calls.
- `subprocess` with `shell=True` (all subprocess entry points, plus `os.system`).
- `pickle` load/loads, and `yaml.load` without `SafeLoader` or `yaml.safe_load` being used.
- MD5 or SHA-1 (`hashlib.md5`, `hashlib.sha1`, `hashlib.new("md5")`). Allow `usedforsecurity=False` only if I confirm; default is to flag it.
- Hard coded secrets: assignments to names like `password`, `secret`, `token`, `api_key` with a non empty string literal. Do not flag `os.environ`/`getenv` lookups, empty strings, or obvious placeholders. Keep the heuristic simple and documented.
- `debug=True` (Flask `run`, `app.debug = True`, and similar).
- Network calls without a timeout: `requests.*`, `httpx.*`, `urllib.request.urlopen`. Handle import aliases (`import requests as r`, `from hashlib import md5`) so renaming does not bypass a rule.
- Website JS: `dangerouslySetInnerHTML`, `innerHTML =` (also `outerHTML`, `insertAdjacentHTML` are optional extras, tell me if you add them) and `eval(`.

Behaviour:
- Output one line per finding: `file:line rule message`. Sort deterministically. Exit 1 if there is any finding, 0 if clean. Use exit 2 for tool errors (unreadable path, bad arguments), so CI can tell "found issues" from "scanner broke".
- A file that fails to parse must produce a clear finding or error, never silently skip.
- Suppression only via `# sast: ignore[rule] reason` (Python) and `// sast: ignore[rule] reason` (JS) on the finding line. The reason is mandatory: an ignore without a reason, or with an unknown rule id, is itself a finding. An ignore for rule A must not silence rule B.
- Accept paths and directories as arguments, skip `node_modules`, `.venv`, `__pycache__`, `tests` fixtures only if configured, and say which exclusions are built in.
- Tests: for EVERY rule, at least one bad example it must catch and one safe example it must not flag. Plus tests for aliases, ignore comments (valid, no reason, wrong rule), unparsable file, and exit codes. Run the scanner against the repo itself and fix real findings (or suppress with a reason) so it starts green.

### 10. `security/sca.py`
- Check every Python requirements file in each service: every package pinned with `==` (flag `>=`, `~=`, unpinned, URLs and VCS installs). Check `package-lock.json` exists for `ui/` and the website.
- Read the FULL installed Python set, transitive dependencies included (for example `importlib.metadata` in the installed environment, or `pip freeze` output), and every package in `package-lock.json` (handle lockfile v2 and v3 `packages`, skip the root entry and `link` entries, handle nested `node_modules` paths).
- Query the OSV batch API (`https://api.osv.dev/v1/querybatch`) using `urllib`, with ecosystems `PyPI` and `npm`. Normalise PyPI names (PEP 503). Respect the batch size limit by chunking, handle `next_page_token` pagination, set request timeouts, and retry transient failures a limited number of times.
- querybatch only returns vulnerability ids, so fetch details (`/v1/vulns/{id}`) to get severity. Map to HIGH or CRITICAL using the database specific severity where present, and compute from the CVSS vector if it is not (implement CVSS v3 base score math in stdlib, or tell me if you want to scope that down). Decide and document what happens when severity is unknown. My preference is to fail closed.
- Decide and document what happens when OSV is unreachable (fail closed in CI, with a clear message). Do not silently pass.
- Exit 1 on any HIGH or CRITICAL finding or any pinning violation, 0 if clean, 2 on tool error. Print package, version, vulnerability id, severity and a fixed version if OSV gives one.
- Inject the HTTP layer (a `fetch_json` function passed in), so tests never touch the network. Tests use a fake OSV response and cover: clean, one HIGH, one CRITICAL, only LOW or MEDIUM (passes), unknown severity, unpinned requirement, missing lock file, npm v2 and v3 lock parsing, chunking over the batch limit, pagination, and network failure.

### 11. `scanners.yml`
- A `sast` job and an `sca` job. `sca` runs once per service plus once for the website (matrix, `fail-fast: false`). Triggers: `push`, `pull_request` and `workflow_call`. `cd.yml` calls it and gates deployment on it.
- Same hardening as Part B: actions pinned to full SHAs with version comments, least privilege `permissions`, `persist-credentials: false`, no untrusted interpolation in `run:`. Pin the Python version, install only what the scanner needs, cache nothing that could poison results.
- For the Python SCA job, install that service's requirements into a clean virtual environment first so the transitive set is real, then run `security/sca.py`.
- Leave a short comment marking where the DAST job will slot in on Friday.
- Add a short `security/README.md`: what each scanner checks, how to run it locally, how to suppress a finding, how to add a rule.

---

## Quality bar

Avoid:
- Rule logic inside `main()`, giant if/elif chains (use a rule registry: each rule is a small function or class with an id, description and a check), duplicated AST walking per rule (one pass, dispatch to rules), magic strings for rule ids (constants), global mutable state.
- Regex that matches inside comments or strings by accident without being acknowledged, and false positives that will teach people to ignore the tool. A noisy scanner is worse than a narrow one.
- Swallowed exceptions, bare `except`, hidden network calls in pure functions, tests that depend on the clock, the network, or run order.
- Workflow smells: `continue-on-error`, `|| true`, unpinned actions or tool versions, `latest` anywhere, duplicated steps across jobs, secrets in logs, over broad `permissions`, scripts of more than a few lines inline in YAML (move them to a file).

Apply:
- Registry/strategy pattern for rules, dependency injection for IO (file reader, HTTP fetcher), immutable finding objects (frozen dataclass), parse don't validate for inputs, deterministic output, clear exit codes.
- Fail closed by default, and make every deliberate exception explicit, documented and justified in a comment.

## Verification before you report back
1. Run every scanner on the repo and show the output.
2. Prove each rule and each Rego policy can fail: temporarily introduce a violation, show it is caught, then revert it.
3. Run `actionlint` (and `zizmor` if it is available) over all workflows and report the results.
4. Grep to confirm no `uses:` outside `./` is missing a 40 character SHA, and no Dockerfile `FROM` lacks a digest.
5. Run the full test suite and linters.

## Final report
What was built per item, decisions I should double check (severity handling, fail closed choices, `ignore-unfixed`, digest type, any rule heuristics), anything you could not verify locally (for example workflows that only run on GitHub), and anything deliberately left out. No TODOs without a note in the report.
```

## Prompt for 2026-11-26 (verbatim)

```text
# Task: ledger reversals, batched animal names, API hardening, ADR-9

Four tasks on four branches, all from `main`:
1. `feat/ledger-reversal` (most important, do it first and do it best)
2. `feat/cross-seam-names`
3. `feat/api-hardening`
4. `docs/adr-9` (last, written from what actually exists)

Budget: this is about two days of work and the deadline is the 29th. After it come DAST, the cold-start screen (brief section 7.5), ADR-10, the report and the submission. Those are NOT part of this prompt, do not start them. Do not make decisions that block them (keep a clear slot for a future `dast` job, keep the health endpoint public and exempt from rate limiting, because the cold-start screen will poll it).

Cut order if time runs short: first Task 3's log-flood limiter and the module drift test, then Task 2's cache eviction. Never cut anything from Task 1 or its tests. If you think you need to cut more, tell me, do not decide alone.

## Ground rules

- Read `CLAUDE.md` first and follow it, then all ADRs, every migration in `services/*/migrations/`, `system.yaml`, every OpenAPI file, the three services, the website and staff portal, the test setup, `AI_USAGE`, the existing `docs/evidence/` folders, and every workflow in `.github/workflows/`. Match existing conventions. If something here contradicts the repo, stop and tell me.
- **Don't commit, don't push, don't create branches.** I make the commits. When a logical unit is done, snapshot it: list the changed files, then give me the exact commands in chat, one unit at a time: `git add <explicit paths>` then `git commit -m "<one line message>"`. For a new branch, give me the `git switch -c <name>` command. Run `pre-commit run --files <changed files>`, the linters, the tests and our scanners yourself before handing me the commands.
- After each task, stop and wait until I confirm I committed before starting the next branch, so changes never mix. Hand over Task 1 completely first: I need to deploy it early to collect evidence on the live site.
- Never deploy, never touch the live site, never run against a real database. Only the local and test SQL Server.
- No secrets in code, tests, logs or commits.
- Our SAST must stay green: no `innerHTML =`, no string built SQL, no `eval`. Test canary values must not look like secrets (name them `CANARY_VALUE`, not `password`); any suppression needs a written reason.
- Coverage stays at or above 70% (currently 100%). Keep new code fully covered.
- Tests run against the real test SQL Server, as today. Do not add an in-memory repository.
- **AI_USAGE:** write today's AI_USAGE rows (one per new workflow step, migration or config change, each with a question for me). Fill only the AI columns, never my column. Do this as the last unit of each task.
- English UI as today. There is no i18n system, do not create one. Keep user entered text (names, reasons) safe for Arabic: `dir="auto"` on any text users typed.

---

## Task 1: Ledger corrections, migration 003 (`feat/ledger-reversal`)

The ledger is append-only: a trigger refuses every UPDATE and DELETE. That trigger stays exactly as it is. A correction is a NEW row, never an edit (the compensating action from the saga slide).

### 1a. Migration `services/donations/migrations/003_ledger_reversals.sql`
The engine is SQL Server (T-SQL via pymssql, migrations split on `GO`). Use a filtered unique index for "reversed only once" (a UNIQUE constraint allows one NULL), and enforce "no reversal of a reversal" with constraints (a composite foreign key on `(id, kind)` plus a CHECK), not a trigger. SQL Server has no BEFORE triggers anyway.

- Confirm 003 is really next and read 001 and 002 for style. The runner checksums migrations, so never edit 003 after it has been applied.
- Add to the existing `donations` table, dropping and recreating nothing:
  - `kind` (`gift` or `reversal`) as `NOT NULL` with a DEFAULT of `gift` plus a CHECK. Every existing row becomes `gift` through the default, with NO `UPDATE`, so the append-only trigger never fires. Do not disable or touch the trigger, not even temporarily.
  - `reverses_donation_id`, nullable.
- Constraints, all enforced in the database:
  - Row shape CHECK: a `gift` has NULL `reverses_donation_id`, a `reversal` has NOT NULL.
  - "Reversed only once": a filtered unique index on `reverses_donation_id` WHERE it IS NOT NULL.
  - "Must point at a real gift, never at a reversal": add `UNIQUE (id, kind)` on `donations` as the referenced key, then a composite FK from `(reverses_donation_id, <target kind>)` to `(id, kind)` with a CHECK forcing the target kind to be `gift`. The reversal row needs a column to carry the target kind: prefer a PERSISTED computed column that is `gift` whenever `reverses_donation_id` is not null (verify SQL Server accepts it inside a foreign key), otherwise a real column with a CHECK. Tell me which you used and that it is an extra column. NULL parts skip the FK check, so ordinary gifts are unaffected.
  - Give every constraint, the default and the index an explicit name (SQL Server auto generates ugly ones otherwise).
- `GO` batch traps: a statement cannot use a column added earlier in the same batch, so put the `ALTER TABLE ... ADD` in one batch and the constraints and index in the following ones. Filtered indexes need the right SET options (`QUOTED_IDENTIFIER ON` and friends) on every connection that writes to the table, so verify a normal INSERT through pymssql still works with the index in place.
- The reason must be stored somewhere. Use an existing notes/memo column if one fits, otherwise add a nullable `reversal_reason` column in this same migration and tell me.
- Migration test on the real test SQL Server, starting from a database that already holds gift rows: after 003 every old row is `gift`, UPDATE and DELETE are still refused on old and new rows, and the shape, once-only, must-exist and no-reversal-of-reversal rules each reject a bad INSERT at the database level. Running the migrator twice is a no-op, and the log line is `Applied migration 003_ledger_reversals.sql to snsour-ieu2024-donations-db` (do not change the runner's format).

### 1b. `POST /api/donations/<id>/reversal` (staff only)
- Required `reason` (trimmed, non empty, bounded length, Arabic allowed, unknown fields rejected if that is the convention). Existing staff auth, nothing new.
- A reversal row copies amount, currency and earmark from the original, read from the database in the same transaction, never from the request. Amounts stay positive and the counters apply the sign from `kind`. Full reversals only. Check existing amount constraints first.
- Check and insert in one transaction. The filtered unique index is the final arbiter: a double click must give one 201 and one clean 409, never a 500. Map pymssql error numbers (unique index and constraint violations, FK and CHECK violations) to the right responses, and verify the actual numbers against the real server rather than assuming them.
- Responses with the project's error shape: 201 new row, 404 unknown id, 409 already reversed, 409 or 422 (follow the existing taxonomy) when the target is itself a reversal, 400 or 422 bad reason, 401 non staff.
- Out of scope, but state it in the docs: a reversal is a ledger entry only, it does not refund a card payment at the provider.

### 1c. Counters
Net = gifts minus reversals. Audit every query that sums or counts donations (homepage impact counters, per animal totals, gift and donor counts). A reversed gift must not count, a reversal row must never count as a gift. If anything is cached, make sure it is correct after a reversal. One place computes net totals.

### 1d. Staff portal
- "Reverse" button per reversible donation, with a confirm step and a required reason field. Disable it while the request runs, show the server message on 409, refresh the list and counters on success.
- Reversed gifts are shown as reversed (badge or strikethrough, not colour alone), reversal rows are labelled and linked to the original, neither shows a Reverse button.
- No `innerHTML`: use `textContent` or equivalent. `dir="auto"` on the reason text. Keyboard accessible, focus managed in the confirm step.

### 1e. Pipeline (`cd.yml`)
- After the deploy, add a step that prints each app's start-up log, so the migration log line stays in the Actions log permanently (no Log Analytics, so it vanishes when the app scales to zero).
- The app may be scaled to zero: wake it first with a health request (retries and a timeout), wait for startup, then fetch console logs with the Azure CLI (confirm which command and flags work without Log Analytics, and tell me if none do). `if: always()`.
- It must not mask a failed deploy and must not fail a good deploy because logs are empty. If the migration line is missing, emit `::warning::`.
- Same hardening as the other workflows: SHA pinned actions with version comments, least privilege `permissions`, nothing untrusted interpolated into `run:`, no secrets printed.

### 1f. Tests and docs
Cover: reverse once, twice (409), reverse a reversal, unknown id, missing reason, non staff, concurrent double reversal, counters before and after, reversed gift excluded from counts. OpenAPI (endpoint plus new response fields), `system.yaml`, contract tests green.

### 1g. Evidence checklist (about 10% of the grade, section 4.6)
I collect the evidence by hand on the live site, you must not. Create `docs/evidence/2026-11-27-migration-003/README.md` (match the format of the existing evidence folders): the log line to find (`Applied migration 003_ledger_reversals.sql to snsour-ieu2024-donations-db`), the "after" screenshots needed (donation list showing a reversed gift and its reversal, counters), and the exact steps for the live reversal. Do not fabricate evidence.

---

## Task 2: Batched animal names with a cache (`feat/cross-seam-names`)

### 2a. Animals service
- `GET /api/animals/names?ids=1,3,5`, returns only ids and names, documented in its OpenAPI file.
- Make sure the route cannot be captured by `/api/animals/<id>`.
- Validate: positive integers only, deduplicate, cap the count (document it), reject empty or malformed input with the project's error shape. Unknown ids are simply absent. Do not expose animals that the public endpoints already hide. Same auth and conventions as the existing server-to-server call.

### 2b. Donations service
- When staff list donations, collect the page's DISTINCT animal ids and call the animals service ONCE, with the existing client and timeout.
- In-memory cache, TTL of a few minutes (env var, default in code, listed in `system.yaml`), injectable clock, a lock (the container will run several threads, see the workers decision in Task 3), only fetch ids that miss, never cache failures. Add a maximum size with eviction (cut candidate).
- Outage: if the animals service is down, slow, or returns an error or malformed body, the list still loads. The API returns the name as `null`, the portal shows `#1 (name unavailable)`. An id absent from a successful response also falls back to `#id`.
- The earmark check NEVER uses the cache and always asks fresh, because a wrong answer would put money against the wrong animal. Make that structural: separate the cached list lookup from the earmark client so the cache is unreachable from the earmark path. Test that it stays live after the cache is warm and fails closed when the animals service is down.

### 2c. Portal
Show names escaped (no `innerHTML`), `dir="auto"`, the fallback text above.

### 2d. Tests
Cache with a fake clock (fresh, expired, miss, and eviction if built); outage fallback (timeout, connection error, 5xx, malformed); one call for many ids (a page with many donations and a few distinct animals makes exactly one deduplicated call, a second load inside the TTL makes none); animals endpoint (valid, duplicates, too many, malformed, unknown, route not shadowed); one integration test across the seam. Use compose if the repo and CI already support it, otherwise a stub of the animals service. Tell me which, ADR-9 will record it. This is the second server-to-server flow `CLAUDE.md` requires and the "app level cache" from the backend slides.

---

## Task 3: API hardening (`feat/api-hardening`)

All three services. Check how they share code. If there is no shared mechanism, do not invent one: keep one small identical module per service, add a test that fails if the copies drift (cut candidate), and list the duplication in the report.

### 3a. Workers decision (do this first, it changes the rest)
Each container runs 2 gunicorn worker processes (`WEB_WORKERS:-2`), each with its own memory, so a limit of 5 per minute is really up to 10 and the name cache exists twice. `max_replicas = 1` is true but not enough. Default to 1 worker with threads (`--workers 1 --threads 4`), driven by env vars, so the limiter and cache are truly shared. If you find a blocker (for example a DB connection that is not thread safe), keep 2 workers and document the doubled limit instead. Either way, tell me the cost (one worker means a slow or CPU heavy request can delay others, more reliance on thread safe code). Change the Dockerfiles or entrypoints, keep the base image digest pin, the non root `USER` and the Conftest policies passing. Record the choice in `system.yaml`.

### 3b. Rate limiting
- Limited: the public forms (adoption and foster requests, contact and volunteer messages, starting a card payment) and failed staff authentication (401s on staff routes, in each service). There is no login endpoint: every staff request carries the shared password and each service checks it itself (the comparison already uses `hmac.compare_digest`, leave it).
- For staff auth: check the failed-auth bucket BEFORE verifying the password so a locked out client cannot keep guessing, count only requests that presented a wrong credential (a missing credential is not a guess, tell me if you decide otherwise), do not count successes. Each service keeps its own counts, note that the effective budget is per service.
- Separate named buckets, so a flood on a public form never locks staff out. Do not limit the health endpoint. Do not limit the payment provider's webhook like a public form (own policy or none, explain).
- Over the limit: 429 with the project's error shape and `Retry-After` (integer seconds, at least 1, correct).
- Counts in memory. Document the limitation: counts reset when the app scales to zero.
- Injected clock, thread safe, bounded memory (evict idle keys, cap tracked keys). Declarative policy (decorator or middleware), not `if` blocks in handlers.
- Client identity: behind the Container Apps ingress the socket peer is the proxy and clients can send their own `X-Forwarded-For`. Never trust the leftmost value. Make the number of trusted hops configurable, read the address accordingly, and test that a spoofed header cannot bypass a limit.
- Limits and trusted hop count come from environment variables, validated once at startup (fail fast on nonsense), listed with defaults in `system.yaml`. If `infra/` declares the apps' env vars, add them there too, run `terraform fmt`, `validate` and Conftest, and apply nothing.

### 3c. Security headers on every response (including 404, 429, 500)
`X-Content-Type-Options: nosniff`; a strict `Content-Security-Policy` for the JSON APIs (for example `default-src 'none'; frame-ancestors 'none'`, with a separate policy for any HTML docs page); `Referrer-Policy: no-referrer`; `Strict-Transport-Security` (long max-age, `includeSubDomains`, no `preload`); `Cache-Control: no-store` on staff responses (define it precisely: every route behind staff auth including its 401 and 403, and test that public responses do not get it by accident). CORS behaviour must not change.

### 3d. Website CSP meta tag
The website cannot send headers from Azure Storage, so it gets a `<meta http-equiv="Content-Security-Policy">` as the first element in `<head>` of every HTML page it ships.
- The API origins are only known at deploy time: CD writes them into `config.js` from Terraform's output. So `connect-src` and `img-src` (and any other directive that depends on a deploy time address) must be completed in `cd.yml`'s website step, in the same step that writes `config.js`, not hard coded. Use a clear placeholder in the source and substitute it safely (values through `env:`, no shell injection).
- The meta tag goes into the PRODUCTION build only. Vite's dev server injects inline scripts, so it must not get the tag.
- Check the built `dist` HTML for inline scripts and styles and fit the policy to what is really there. `script-src 'self'`, no `unsafe-inline` for scripts. Do not put `frame-ancestors`, `report-uri` or `sandbox` in a meta tag (ignored by browsers).
- Add a CD check that fails if a placeholder is left unsubstituted or if any origin in `config.js` is not allowed by the final policy.

### 3e. Security events as JSON log lines
- Events (constants): staff authentication failed, request rate limited, webhook signature invalid, earmark not verified.
- Fixed schema with a WHITELIST of fields (timestamp, level, service, event, request id, route template, status, short reason code, non personal ids such as donation or animal id). Never passwords, tokens, names, emails, bodies, query strings, Authorization or Cookie headers, or exception messages.
- IP addresses: decision C is to leave them out of the logs entirely. The limiter may hold them in memory as keys, they are never logged.
- Do not let an attacker flood the logs: for repeated rate limit events log the first per key per window plus a counter (cut candidate, the first one to go).
- Tests for each limit, each header and each event. Event tests send canary strings (email, name, password, token) and assert none appear in the log line.
- OpenAPI: the 429 response and `Retry-After` header on every affected operation. `system.yaml` updated. Contract tests green.

---

## Task 4: ADR-9, pipeline and testing (`docs/adr-9`)

Last, and written from what was actually built, not from this brief.
- Check whether the Part B and C pipeline work (`security.yml`, `scanners.yml`, `policy/`, `security/`) is on `main`. If not, tell me which base you used so I know the PR depends on it.
- Existing ADR template (context, decision, consequences, alternatives).
- Content: what CI and CD block on and why, verified against the real workflow files (tests, 70% coverage, lint, contracts, Terraform checks, Trivy, gitleaks, Conftest, our own SAST and SCA). If something is not actually enforced, say so. How the cross seam test works (compose or stub, what it proves and cannot). What is deliberately not tested and why (real payment provider calls, scale to zero behaviour, refunds, and anything you found). Accepted limitations: rate limit counts reset on scale to zero, per service budgets, reversal is ledger only, name cache can be minutes stale. The workers decision, tests running against the real SQL Server, and the CSP completed at deploy time.
- Read ADR-4. If ADR-9 replaces it, mark it "Superseded by [9]" (status line and ADR index). If it still holds, leave it and tell me.

---

## Quality bar

Avoid: business logic in routes, SQL in services, a god module, duplicated sum or count queries, magic strings (event names, kinds, header names are constants), boolean flag arguments, swallowed exceptions, global mutable state (limiter, cache and logger are built once at the composition root and injected), sleeps and network in unit tests (fake clocks), over mocking, string built SQL.
Apply: parse don't validate at the boundary, typed errors mapped centrally, constraints in the database as the source of truth with the service mapping their errors, fail closed on anything touching money, small pure functions for net totals and TTL and window logic.

## Verification before reporting each task
1. Tests with coverage per service (show the numbers), ruff, `pre-commit run --files`, `security/sast.py`, `security/sca.py`.
2. Prove the database rules by attempting the forbidden operations in tests and showing they fail.
3. `actionlint` (and `zizmor` if available) on changed workflows, and confirm no new `uses:` lacks a full SHA.
4. If `infra/` changed: `terraform fmt -check`, `validate`, Conftest. Build the images if Docker is available.
5. For Task 3: show a real response with its headers, and the final CSP meta from a production build with sample origins.

## Report per task
What was built, decisions I should double check (the target kind column, where the reason is stored, error number mapping, workers choice and its cost, limiter numbers, trusted hop count, CSP placeholders, log fields), anything you could not verify locally (the live `cd.yml` step, Azure CLI log behaviour, the real ingress `X-Forwarded-For`), the commit commands, and anything left out. No TODOs without a note in the report.
```

---

## Prompt for 2026-11-28 (verbatim)

# Task: cold-start screen, DAST, deployment docs, ADR-10, Dependabot cleanup

Five tasks. Branches, all from `main` (it is protected now):
1. `feat/cold-start-ui` (required by brief section 7.5)
2. `feat/dast`
3. `docs/deployment-docs`
4. `docs/adr-10`
5. no branch (Dependabot cleanup, commands only)

Budget: the deadline is tomorrow, the 29th, and the report and submission still follow. Order: 1, 3, 2, 4, 5.
Cut order if time runs short: first the DAST job in CI (keep the script, its tests, the manual run and the write-up), then the font fix, then task 5. Never cut the cold-start screen, the deployment docs, ADR-10, or the manual DAST write-up. If you think more must go, tell me instead of deciding alone.

## Ground rules
- Read `CLAUDE.md` first and follow it, then `AI_USAGE`, the ADRs, `system.yaml`, `infra/`, every workflow, the three services, the website, and the existing `docs/evidence/` folders.
- **Don't commit, push, or create branches.** I make the commits. When a unit is done, list the changed files and give me the exact commands in chat: `git add <explicit paths>` then `git commit -m "<one line>"`, and `git switch -c <name>` for a new branch. Run `pre-commit run --files <changed files>`, linters, tests and our scanners yourself first.
- After each task, stop and wait until I confirm I committed before starting the next branch.
- Never deploy, never change the live site or Azure, never run anything against a real database. Local and test SQL Server only. No secrets in code, tests, logs or commits.
- Our SAST must stay green (no `innerHTML =`, no `eval`, no string built SQL, every network call has a timeout). Test canary values must not look like secrets. Any suppression needs a written reason. Coverage stays at 70% or more.
- English UI as today, no i18n system. `dir="auto"` on user typed text.
- Write today's `AI_USAGE` rows as the last unit of each task: one per new workflow step, config or script, each with a question for me. AI columns only, never mine.

---

## Task 1: Cold-start screen (`feat/cold-start-ui`)

Problem: the services scale to zero. The first request after idle fails and the site says "Could not reach the server". Instead, when a failure means "the system is waking", the site shows a waiting message, retries by itself, then carries on normally.

Decisions (already made):
- Keep retrying for up to **90 seconds** in total (worst case I measured was 47). One constant in one config module.
- The app's own "try again in a minute" earmark answer (503) is also retried automatically, up to **3 tries**.
- Include the font fix.

### 1a. Classify failures, do not retry everything
- "Waking": a network error, an attempt timeout, or a platform level 502, 503 or 504. Tell the platform 503 apart from the app's own earmark 503 by the app's error shape (check the exact body and code in the donations service).
- Earmark 503: retry up to 3 times, honouring `Retry-After` if present (cap it, tell me the default spacing you chose). Before relying on this, VERIFY in the donations code that this 503 is returned before anything is written, so a retry can never double record. After 3 tries show the server's message plus a manual "Try again".
- Never auto retried: other 4xx, including a 401 (wrong staff password, shown exactly as today) and a 429 (show a clear "too many requests, try again in N seconds" using `Retry-After`, no automatic retry), and 500.

### 1b. TRAP: non idempotent requests (forms, payment start, staff recording, reversal)
A timeout does not prove the first request failed. Auto retrying a POST could create a duplicate donation or message. So:
- Before sending a non idempotent request to a service that has not answered recently (track a last success time per origin, for example 5 minutes), wake it first by polling its public health endpoint (GET, retries with backoff, same 90 second deadline), then send the real request ONCE.
- If that single send fails ambiguously (timeout or network error after it may have reached the server), do NOT retry. Show: "We could not confirm that went through. Please check before sending again." (for staff recording, point them to the donations list).
- GET requests may be retried freely inside the deadline.
- Find each service's health endpoint. It must be public and exempt from rate limiting. If one is missing, tell me.

### 1c. Behaviour and UI
- All requests go through one API client module. If fetch calls are scattered, route them through it (minimal refactor, tell me).
- Single flight per service origin: when the homepage counters and the animal list fail together, they share ONE wake loop and ONE banner, not several.
- Per attempt timeout via `AbortController`, exponential backoff with jitter, capped around 5 seconds. Cancel loops on navigation.
- Banner text: "The site is waking up, this can take up to a minute…" with `role="status"` and `aria-live="polite"`, no layout jump, any spinner respects `prefers-reduced-motion`. It disappears on success and the page then continues normally. After the 90 seconds, show the old "Could not reach the server" message with a "Try again" button that restarts the loop.
- Covers: homepage counters, animal list and detail pages, all public forms and payment start, staff sign in and staff recording.
- CSP safe (no inline handlers), no `innerHTML`. There is no website test runner yet (see 1e).

### 1d. Font fix
Nunito never loads in production. Diagnose first: how is it requested, does the production CSP (`font-src` or `style-src`) block it, is the file missing from `dist`? Preferred fix: self host Nunito (woff2, latin subset, `font-display: swap`) with its OFL licence file, so the CSP stays `font-src 'self'` with no third party origin. Do not loosen the CSP to allow an external font host. Verify with a production build and preview that the font file is referenced, present and served with the right type. Keep a sensible fallback stack. Do not expand into Arabic font work.

### 1e. Tests
There is no website test runner yet. Add Vitest as a single devDependency, pinned to an exact version that matches the installed Vite major (check the peer range), and an `npm test` script in `ui/package.json`. It reuses the existing Vite config. Update `package-lock.json`, run `npm ci` to prove the lock is consistent, and run `security/sca.py` on it, because Vitest brings transitive packages that SCA will check like the others. Say so in the report.

Keep the retry, classification and single flight logic in plain modules that run in Vitest's default node environment with fake timers and a fake fetch. If the banner needs a real DOM to test, do NOT silently add jsdom or happy-dom: test the banner through a thin view model in node, and tell me if you think a DOM library is worth a second dependency. Do not add coverage tooling for the website unless CLAUDE.md requires it, and tell me if it does. If the CI has a website job, add an `npm test` step to it (pinned actions as usual), otherwise tell me where it should go. Make sure test files are not included in the production `dist`.

Cover: classification of each failure type, retry then success, giving up at the deadline, single flight across concurrent calls, banner shows and hides, a POST is woken first and sent once and never retried after an ambiguous failure, earmark 503 retried at most 3 times, 401 and 429 not retried, navigation cancels the loop.

---

## Task 2: DAST (`feat/dast`)

A hand written `security/dast.py`, standard library only, in the same style as `sast.py` and `sca.py`. It sends real HTTP requests to running services and checks their behaviour from outside.

Decisions (already made): the manual run against Azure MAY briefly trip the live public form rate limit for the address it runs from. The CI job BLOCKS deploys like the other scanners.

### 2a. Checks (each is a small registered check with a stable id)
1. **Security headers** on 200, 404, 405 and the staff 401 responses of every service: `X-Content-Type-Options: nosniff`, the strict API `Content-Security-Policy`, `Referrer-Policy`, `Strict-Transport-Security`, and `Cache-Control: no-store` on staff responses. Keep the expected values in a small table inside the scanner on purpose: it is a black box test and must not import them from the app, so an app regression is caught.
2. **CORS**: an allowed origin (the website origin, passed as an argument) is accepted including the preflight, a refused origin (`https://evil.example`) is not echoed back, no wildcard with credentials, `Vary: Origin` present.
3. **Staff routes** refuse anyone without a password. Derive the route list from the OpenAPI files so new routes are covered automatically (if OpenAPI does not mark staff routes, use a small explicit list plus a test that compares it with OpenAPI). Each wrong password counts against the failed auth lockout (5 per 15 minutes, per service), and the animals service alone has 11 staff routes, so:
   - Sweep EVERY staff route with NO password (a missing credential does not count towards the lockout). Expect 401, never 200, never a 5xx.
   - Send a wrong password to only ONE staff route per service (1 of the 5 allowed). Expect 401.
   - Enforce this centrally, not by convention: a single constant for the wrong credential budget per service (1), checked in the one place that sends credentials, with a test proving a full run sends exactly one wrong credential per service. No other check (odd input, methods, headers, CORS) may ever send a wrong password to a staff route, they use no password.
   - If any staff request returns 429 where 401 was expected, the address is already locked out. Report that ONCE per service as a clear "already rate limited from this address, rerun later" notice and skip that service's remaining staff checks, instead of producing a cascade of false findings.
4. **Rate limits**: send requests to a public form bucket with invalid bodies until a 429 appears (hard cap on the number of requests), assert `Retry-After` is an integer of at least 1, and assert the staff routes still answer 401 (probe with NO password, never a wrong one) and the health endpoint is unaffected. The limit is not known on live, so probe up to a cap. Optional `--check-recovery` waits for the window.
5. **Error pages do not leak**: 404, 405, malformed JSON and other 4xx responses contain no stack traces or internals (`Traceback`, `File "`, `.py`, `pymssql`, `SQL Server`, `Werkzeug`, framework debug pages) and the `Server` header exposes no version.
6. **Unexpected methods** are refused (405 or 404): PUT, DELETE, PATCH and TRACE where OpenAPI does not define them, never a 2xx and never a 5xx.
7. **Odd input never causes a 500**: negative, zero, huge (beyond 32 bit and 64 bit) and non numeric ids, very long strings, Unicode and RTL text, null bytes, SQL metacharacters, path traversal, duplicate parameters, a very long `ids=` list for the names endpoint, wrong content type, empty body, a JSON array instead of an object, deeply nested JSON.
8. **Website** (cheap, include): the served `index.html` has the CSP meta as the first element in `<head>`, no unsubstituted placeholder, and every origin in the served `config.js` is allowed by it.

### 2b. Safety on live (TRAP)
- Two modes. Default is read only and safe for live: GET requests, requests that are rejected before any write (invalid bodies, no credentials), and no real forms, payments or reversals. A `--allow-state-changing` flag is required for anything that could create data, and only CI passes it.
- Unexpected method checks on live send only unauthenticated requests.
- The scanner never trips the staff auth bucket by design (see check 3). The only limit it deliberately trips on live is the public form bucket, briefly, for the address it runs from. Tell me that bucket's window before the live run. Provide `--skip-rate-limits`.
- `--wait-ready SECONDS` polls each health endpoint first, so a cold start is never reported as a finding.
- Optional staff password only through an environment variable, never an argument, never printed.

### 2c. Behaviour and quality
- Output one line per finding: `target check-id message`, sorted. Exit 0 clean, 1 findings, 2 tool error. A transport error is a clear tool error or a finding, never a silent pass.
- Registry of checks, a frozen `Finding` dataclass, an injected HTTP transport, every request with a timeout, one pass over the target list. No magic strings for ids.
- Do not follow redirects blindly (see the raw response). Use `http.client` or handle `urllib` raising on 4xx.
- Tests: an in-process fake HTTP server on an ephemeral localhost port with a "good" and a "bad" behaviour for EVERY check, so each check is proven able to fail. Also tests for exit codes, the read only default, the wrong credential budget, and the missing placeholder case. No real network.

### 2d. CI (cut candidate)
- A `dast` job in `scanners.yml` where the earlier comment marks its slot, so `cd.yml` already gates on it. Start the three services from their real Dockerfile images inside the job (reuse however the repo's integration tests start SQL Server), with a random staff password masked in the log, small rate limit values and a short window so it runs fast, and a fixed CORS origin. Wait for readiness with a timeout, always dump service logs on failure and always tear down.
- Pinned action SHAs with version comments, least privilege `permissions`, nothing untrusted interpolated in `run:`, no `continue-on-error`. Tell me the job's name so I can add it to the required status checks.

### 2e. Manual run and write-up
- I run the scanner by hand against Azure, you do not. Create `docs/evidence/<today>-dast-manual/README.md` (match the existing evidence folders) with the exact command, the order (wake, run, save output), what to screenshot, and a note on the public form bucket window.
- Create `docs/security/dast.md`: scope, method, how to run it, a results table (check, expected, observed, status), findings and fixes, limitations (what DAST here does not cover), and how it relates to our SAST and SCA. Fill the CI or local results from a REAL local run against the services started locally. Leave the Azure results section as a clearly marked block for me to complete from my real output. Do not fabricate results.
- If the scanner finds a real problem in a service, fix it if the fix is small, otherwise report it. Never weaken a check to make it pass.

---

## Task 3: Deployment docs (`docs/deployment-docs`)

- **`system.yaml`**: replace `<STUDENT>` and `<PREFIX>` with the real values, derived from `infra/`, the workflows and the existing resource names (for example the IE username already used in the Azure resource names). Do not guess. If a value cannot be found in the repo, leave it marked and list it for me. No secrets, passwords, keys or connection strings with credentials, ever. Keep it consistent with the env vars and the workers decision already documented there.
- **`infra/bootstrap/`**: the one time Azure bootstrap commands (CLAUDE.md requires them), reconstructed from what the repo actually uses: the Terraform backend and state storage, the identity and OIDC federation GitHub Actions logs in with, role assignments, provider registration, and the GitHub secrets and variables `cd.yml` expects. Do not add resources the repo does not reference. Never run them. Mark steps that need a human in the portal or GitHub settings.
  - Bash is right for the new scripts (the Azure Cloud Shell from the guide is bash): `set -euo pipefail`, variables at the top, check before create so re running is safe, no secrets inside, passing `shellcheck`.
  - The existing `create-db-users.ps1` is PowerShell and stays exactly as it is: do not convert, edit or reformat it, and `shellcheck` does not apply to it. Reference it in the README walkthrough at the right step.
  - CLAUDE.md requires Reader access for the professors: add the role assignment commands (read the scope CLAUDE.md asks for, and use the narrowest one that satisfies it), but use PLACEHOLDERS for the professors' email addresses (for example variables `PROFESSOR_EMAIL_1`, `PROFESSOR_EMAIL_2` that must be supplied at run time, with the script failing clearly if they are unset). Never write other people's addresses into the public repo, in scripts, README, `system.yaml`, comments or tests. Also grep the repo for any real addresses already committed and tell me, do not remove them yourself.
- **README**: a walkthrough of the bootstrap in order (what each step does, how to verify it, how to tear it down), the live website address (find it from the Terraform output or CD, and if it is not in the repo, leave a marked placeholder and tell me), and the real test numbers: run each service's and the website's test suite now and write the actual counts and coverage with today's date and the command to reproduce. Do not round up.

---

## Task 4: ADR-10 and the ADR-9 line (`docs/adr-10`)

- **ADR-10, "one thing deliberately not built": per-staff accounts.** Planned in CLAUDE.md, cut for time. Write it from the code as it really is (read how staff auth works in each service). Use the existing ADR template. Cover: what exists today (one shared password, checked by each service with a constant time comparison, failed auth rate limited, security events logged without identity, `no-store` on staff responses), the consequences (no per person accountability in the ledger so a reversal records a reason but not who, rotating the password means redeploying and telling everyone, no per person revocation, one leaked password is full staff access), when individual accounts would be worth it (concrete triggers: more staff, real donor money, an audit requirement, staff turnover), what building them would take (an identity provider or app level accounts with hashed passwords, roles, an actor column on the ledger, an audit log, MFA), and the alternatives considered but not chosen as the thing to build instead (a CDN or WAF, Redis for shared rate limits) with one line each on why not.
- **ADR-9, one line** noting that `main` is now protected. Verify the real rule with `gh api` if you are authenticated. If you cannot read it, ask me for the exact rule in one short question. Do not state a rule you could not verify. Update the ADR index if it lists statuses.

---

## Task 5: Dependabot's 19 pull requests (no branch)
- Do NOT close anything yourself. List the open Dependabot PRs (`gh pr list`), then check whether any of them fixes a HIGH or CRITICAL finding that our `security/sca.py` or Trivy currently reports. Tell me which to keep open.
- For the rest, give me ONE command (a loop) that I run to close them with this one line reason: "Closed until after submission, will be reviewed afterwards." Do not put a bare `@dependabot` command word in the comment.

---

## Quality bar
Avoid: logic in `main()`, giant if chains, duplicated checks, magic strings, swallowed exceptions, global mutable state, sleeps in unit tests, scripts of more than a few lines inline in YAML, unpinned actions, `continue-on-error`, `|| true`. Apply: registered small checks, injected IO, fail closed, one source of truth for constants, deterministic output.

## Verification before reporting each task
Tests with coverage (show numbers), ruff, `pre-commit run --files`, `security/sast.py`, `security/sca.py`, `actionlint` on changed workflows with no new `uses:` lacking a full SHA, `shellcheck` on the new bash scripts, and for the website a production build and `npm test`.

## Report per task
What was built, decisions I should double check (retry spacing, health endpoints, DAST expected header values, the public form bucket window, the Vitest version and whether a DOM library is needed, any value you could not find in the repo), anything you could not verify locally, and the commit commands. No TODOs without a note.

---

## Prompt for 2026-11-29 (verbatim)

# Task: the Assignment 2 report, final numbers and clean-clone check, UI polish

Today is the 29th, the submission day. Deadline: today, 23:59. Three tasks:
1. The Assignment 2 report (Claude Code drafts, I review). Branch `docs/report`.
2. README final numbers and the clean-clone check. Branch `docs/readme-final`.
3. UI polish, time boxed to 1.5 hours, ONLY if 1 and 2 are done. Branch `feat/ui-polish`.

Facts from me:
- The brief is `C:\Users\ASUS\Downloads\Assignment_2.pdf` (CLAUDE.md names it). **Read it before writing anything.**
- Page limit and file format of the report: find them in the brief (I have not read that part yet). If the brief gives no page limit, keep the report to 4 to 5 pages.
- Deadline: today, 23:59.

## Ground rules
- I am on Windows. Use paths and commands that work there, and tell me which shell you used.
- Read `CLAUDE.md`, `AI_USAGE`, all ADRs, `docs/`, `docs/evidence/`, `docs/security/dast.md`, the README, `system.yaml`, every workflow, and the brief.
- **Don't commit, push or create branches.** When a unit is done, list the changed files and give me the exact commands in chat: `git add <explicit paths>`, `git commit -m "<one line>"`, `git switch -c <name>` for a new branch. Run `pre-commit run --files <changed files>` and gitleaks on everything you touch first.
- After each task, stop and wait until I confirm I committed.
- `gh` is READ ONLY for you here (read runs, logs, PRs, check status). Never deploy, never touch Azure or the live site, never use live Stripe keys, never query the live database or ledger.
- No secrets, keys, tokens, card data, professors' email addresses, or full IP addresses in any file or output.
- `AI_USAGE`: add today's rows (one per major section drafted, each with a question for me), AI columns only, never mine. Two rows are still open with TODO from earlier work (the DAST Azure run and Stripe). Ask me their questions in chat EARLY, in one message, so I can answer them, and do not mark them done without my answers. Today's final AI_USAGE commit includes them. Check what the brief says about AI use and declaring it in the report, follow it, and tell me.
- If something needs a fact that is not in the repo, ask me one short question. Do not guess, and do not fabricate evidence, numbers, run results or screenshots.

## Order and time
It is about 16:40 now.
1. Task 1 (report) first, about 2 hours. It does not depend on code. Leave every number that comes from a test run as a visible marker `TODO-EVIDENCE: <what>`.
2. Task 2 next, about 45 minutes. It produces the final numbers. Then fill the markers in the report.
3. Task 3 only if there is time, about 1.5 hours. If any code changes after Task 2, repeat the affected test runs and the clean-clone check at the end, and update the numbers in the README and the report. Count that re-check inside the 1.5 hours.

If time is short, cut Task 3 entirely, then diagrams down to the minimum the brief needs. Never cut a requirement the brief lists for the report.

## Finish line (hard)
- Do NOT start Task 3 after 21:00.
- Stop ALL work by 22:30, so I can do the final AI_USAGE commit, the final deploy and the `submission` tag. After 22:30, no code changes.
- By 22:30 hand me: the commit commands for everything, what is still open (`TODO-EVIDENCE` markers, "not yet verified" parts), and my last steps in order: the final AI_USAGE commit (with the two open rows), the final deploy, and the `submission` tag.
- The tag must land on a green, deployed `main`. Check the status of `main` with read only `gh` and tell me if it is red. If a change would turn `main` red, say so and do not hand it over as ready.

---

## Task 1: The Assignment 2 report (`docs/report`)

### 1a. Read before writing
- The existing `docs/report.md` is the **Assignment 1** report (its header says "Individual Assignment 1", deadline 2026-10-04), and `docs/report.pdf` on `main` is its PDF. It is NOT a partial Assignment 2 draft to finish. The Assignment 2 report is mostly new writing, reusing only the parts that still hold (the problem, the domains, the SDLC). Do not edit or overwrite the Assignment 1 files (`docs/report.md`, `docs/report-print.html`, `docs/report.pdf`). Write the new report in new files (name it as the brief says, otherwise `docs/report-assignment-2.md` and a matching print HTML).
- Copy the Assignment 1 draft outside the repo before reading it closely. When you reuse a passage, keep my wording unless there is a reason to change it. Do not delete my wording without a reason.
- Extract EVERYTHING the brief requires of the report and of the submission (sections, page limit, format, required evidence, diagrams, mappings, rubric weights, the AI use declaration, file naming). Post a checklist table in chat: requirement, brief section, where the new report covers it, status (covered, partial, missing). Then continue without waiting.
- Tell me which parts of the Assignment 1 report you reuse and which you drop.

### 1b. What must be in it (verify every item against the repo, the evidence folders and CI, never against this list)
1. **Three service architecture, with diagrams.** Services and their responsibilities, how they talk (the two server to server flows: the earmark check, always fresh, and the batched animal names with a cache), the static website with `config.js` written from Terraform output, scale to zero, ingress, the worker and thread setup as actually built. Diagrams: at least the system architecture and the CI/CD plus security pipeline, and one request flow if the page limit allows.
2. **Database per service and migrations.** SQL Server, each service owns its database, the migration runner (checksums, lock, `GO` splitting). **Migration 003 with a real before and after:** the schema before and after, the append only trigger left untouched, how existing rows became `gift` without an UPDATE, the filtered unique index and the composite key constraint, the log line from the pipeline, and the reversal as a compensating action (the saga idea). Use the real material in `docs/evidence/` (the `2026-11-27-migration-003` folder). If a screenshot is not there, mark it, do not describe one that does not exist.
3. **CI/CD and the security pipeline.** What each workflow does and what blocks a merge or a deploy: tests, coverage gate, lint, contracts, Terraform checks, Trivy, gitleaks, Conftest, our own SAST, SCA and DAST, pinned action SHAs, least privilege permissions, Dependabot, pre-commit, branch protection. It must agree with ADR-9. Link, do not contradict.
4. **Alpine, with the failed run `46170175232` and its fix `46180109289`.** Read the facts yourself: `gh run view <id> --log-failed`, `gh run view <id> --json ...`, and the commit and diff of the fix. Say what was changed to Alpine and why, what failed (build, scan or runtime), the real root cause, what the fix changed, and what we learned. Include both run URLs. If `gh` cannot reach them, ask me for the cause in one question.
5. **The three DAST runs.** Take them from `docs/security/dast.md` and the evidence folders. Which three, what each found, what was fixed, and a before and after. Do not invent findings. If the Azure results block is still empty, tell me, do not fill it.
6. **The cold-start screen.** The problem (scale to zero, measured worst case 47 s), the 90 second deadline, how failures are classified, why POSTs are woken first and sent once (a timeout does not prove the request failed, so no duplicate donations), the earmark 503 retried up to 3 times, one shared wake loop, the font fix, and the website tests (write the real count from Task 2).
7. **Stripe test mode on the deployed site.** What is integrated (starting a card payment, the webhook with signature verification, how secrets stay out of the repo), and what is NOT covered (a reversal is a ledger entry and does not refund at the provider). Never describe it as live: no live keys were used and none may be. The test payment already made through the deployed site is in the ledger (99.997 JOD): use that real row as the worked example, taken from the evidence folders or from me, not by querying the live ledger, and redact anything personal. Evidence I still owe: the Stripe event destination screenshot showing the webhook delivery answered 200. Mark it `TODO-EVIDENCE` and list it as mine to provide, you cannot get it. Never print keys, webhook secrets or card details.
8. **The backend components mapping.** Take the exact list of components from the brief or the backend slides it references. Produce a table: component, how this system implements it (with file or config), or "deliberately not built" with the ADR that says why (for example Redis and a CDN or WAF in ADR-10). Include the ones already named in our work: the app level cache, the compensating action, the server to server flows, rate limiting, security headers, and health checks.
9. **Known follow ups, honest and not fixed.** (a) The Node 20 warning in GitHub Actions: list the actions that trigger it from the run annotations and say what the fix is. Give dates only if the annotation text states them. (b) A database failure returns 500 instead of 503: verify in the code, say how it affects the cold-start classification, and do not fix it unless I ask. (c) Staff accounts: point to ADR-10.
10. **Everything else the brief asks for the report** from the checklist in 1a.

### 1c. Writing rules (this is my report, in my voice)
- Match the voice of my Assignment 1 writing. Plain, direct sentences, no filler or marketing words. **No em dashes** (use commas, colons or parentheses). Not formal for the sake of it.
- Every claim traceable to a file, a run, an ADR or an evidence folder. Cite them inline in a short form (path or run id).
- Numbers from test runs stay as `TODO-EVIDENCE` markers until Task 2 fills them.
- Respect the page limit by cutting words and figures, never by shrinking the font below readable.

### 1d. Build
- The Assignment 1 toolchain was HTML printed to PDF (`docs/report-print.html`), and it loads Google Fonts. Use the same approach for the new report. Do not add dependencies to the repo's package files. Record the exact build command at the top of the new markdown as an HTML comment.
- Diagrams: keep the source in `docs/diagrams/` (Mermaid or plain SVG), render to images that stay legible in the PDF, numbered captions, alt text.
- Build the PDF and check: the page count (`pdfinfo` or an equivalent), that **fonts are embedded in the PDF** (`pdffonts` or an equivalent, every font must show as embedded, tell me how you checked and show the output), and that links work. The Google Fonts loading needs network at print time: say if it failed and fell back to another font.
- Do NOT delete the Assignment 1 PDF. Check what the brief says about the filename and what links to it, and give me the `git mv` commands if something should be renamed.
- Refuse to deliver the final PDF while any `TODO-EVIDENCE` remains. Give me the list of remaining markers in chat.

### 1e. Claims audit
At the end, give me in chat (not in the report) a table: each factual claim, the source that supports it, and any claim you could not support. Remove or mark the unsupported ones.

---

## Task 2: README final numbers and the clean-clone check (`docs/readme-final`)

### 2a. Final numbers
Re-run EVERY suite now, because the numbers changed since Nov 28: the three services, the scanners (`sast`, `sca`, `dast` tests), and the website (Vitest). Write into the README (and into the report markers) a table: suite, tests passed out of total, coverage where it exists, the command, the date, and the short commit SHA. State if the working tree was dirty. `sca` queries the OSV online vulnerability database, so note the run date of that result. Copy real output, do not round up.

### 2b. Clean clone, as a newcomer
- **Port 8080:** a Java process on my machine uses it, and `docker compose up` fails until it is closed. I will close that program before Task 2. Check that 8080 is free first (for example `netstat -ano` and look for `:8080`). If it is still taken, stop and tell me. Only if I say so, use a temporary port override, and then the README entry must say so explicitly, because it is then not a literal run of the README.
- `git clone` into a NEW empty directory outside the repo, using the remote URL. Clone `main` if everything is merged. If not, clone the branch and say so in the README entry, never claim `main`.
- Then follow ONLY the README, literally. Any step that needs knowledge that is not in the README is a README bug: fix the README.
- There is no `.env.example`, by design: compose reads the passwords from the shell (CLAUDE.md: "never require a .env file"). Use local dummy values, set in the shell the way the README says. Compose must not need live keys, and do not create a `.env` file.
- `docker compose up --build`, wait for readiness with a timeout, request every `/health` (find the list in the compose file and `system.yaml`), run the tests the way the README says, then `docker compose down -v` and remove the clone.
- Write the result into the README: "Verified from a fresh clone of commit `<sha>` on `<date>`", the exact commands, and what you saw.
- If Docker is not available where you run, say so and do not fake it. Give me the exact commands to run, mark the README section "not yet verified", and fill it from my pasted output.

---

## Task 3: UI polish (`feat/ui-polish`), time box 1.5 hours

Only if Tasks 1 and 2 are done, and never started after 21:00. Stop at the time box. Do not start a unit unless there is time to finish and test it. Every unit must be shippable on its own. Order: staff portal, overall look, gift shop.

Constraints for all of it:
- Website and staff portal only. No changes to services, API contracts or OpenAPI.
- No new dependencies. English UI. `dir="auto"` on user typed text. No `innerHTML` (our SAST). CSP safe: no inline scripts or handlers, no external origins (fonts stay self hosted). The site is one React app with one `index.html`, so the CSP meta setup does not change.
- Keep every behaviour from the cold-start work (wake first, banner, retries) and the reversal flow.
- Accessible: contrast of at least WCAG AA, visible focus, keyboard use, labelled inputs, works at 360 px width.
- New logic gets Vitest tests (no new test dependencies). Update the website test count in the README and report if it changes.
- You probably cannot see the result in a browser. Verify with a production build, and give me a short checklist of what to eyeball.

1. **Friendlier staff portal**: clearer layout and wording, helpful empty, loading and error states, a clear confirm step on Reverse that shows what will be reversed, reversed gifts and reversal rows easy to tell apart, readable names with the `#1 (name unavailable)` fallback kept. Behaviour unchanged.
2. **Overall look**: spacing, typography (Nunito stays self hosted), colour contrast, responsive layout, consistent buttons and forms. CSS first, minimal markup changes.
3. **Gift shop and shop orders on the staff side.**
   - Check the existing shop page `ui/src/pages/shop.jsx` (the rescue's 16 products with real prices, do not change the catalogue or prices). Its "Order" links go to `/contact?topic=shop_order&product=<slug>`. Confirm the contact form only looks the slug up in the fixed catalogue, ignores unknown slugs, and sets the field with `.value`, never HTML. If there is no test for this prefill, add one.
   - Shop orders currently arrive as ordinary enquiries and the staff portal does not show them as orders. Make them easy to find: label enquiries with topic `shop_order` (for example a "Shop order" badge) and add a filter (All, Shop orders). Client side only, no API change.
   - Check how enquiries are loaded. If the list is paginated server side, a client side filter only sees the loaded page: say so in the UI text and in the report to me, do not change the API.
   - If an enquiry carries the product slug, show the product name by looking it up in the catalogue (escaped, with a safe fallback for unknown slugs). If the API does not return it, use the topic label only. Add a friendly empty state when the filter has no results, and tests for the label and filter logic.
   - The contact form is rate limited and uses the cold-start flow already. Do not bypass either.

---

## Quality bar
Avoid: claims without a source, numbers typed from memory, duplicated content between report and README, scripts with hard coded paths, anything that makes the clean clone depend on my machine. Apply: one source of truth for numbers, small reviewable units, fail loudly on missing evidence.

## Verification before reporting each task
Tests and coverage output pasted as run, `pre-commit run --files`, gitleaks, `security/sast.py`, `security/sca.py`, `actionlint` if a workflow changed, a production build of the website, `pdfinfo` and the font embedding check on the report.

## Report per task
What was built, anything marked `TODO-EVIDENCE` or "not yet verified", questions that need my answer, what you could not verify, and the commit commands. No TODOs without a note.
