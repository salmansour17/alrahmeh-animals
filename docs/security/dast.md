# Dynamic security testing (DAST)

`security/dast.py` is our own dynamic scanner. It sends real HTTP requests to
the running services and the website, and checks from the outside what the
static scanner (`security/sast.py`) and the dependency scanner
(`security/sca.py`) can only infer from files. It is hand-written, uses the
Python standard library only, and follows the same conventions as the other
two: one line per finding, `target check-id message`, sorted, and exit codes
0 (clean), 1 (findings), 2 (the scanner could not run).

## Scope

- The three services (animals, donations, enquiries), every path in their
  OpenAPI files.
- The website: the Content-Security-Policy meta tag in the served
  `index.html` and the addresses in the served `config.js`.
- Not in scope: the Azure platform itself (ingress, storage), Stripe, the
  database server, and anything behind a correct staff password beyond one
  read-only request (see Limitations).

## Method

Each check is a small class in a registry (`SERVICE_CHECKS`), with a stable
id. The scanner makes one pass over the targets and runs every enabled check
on each. Staff routes and paths are read from each service's `openapi.yaml`
(an operation with `security: [{staff: []}]` is a staff route), so a new
route is covered without editing the scanner. The animals service has 11.

The expected header values are written in the scanner, not imported from the
services: it is a black box test, so a regression in a service's own table is
caught rather than copied.

| Check id | What it sends | Expected |
|---|---|---|
| `dast-security-headers` | `GET /health`, `GET` of a missing page, `DELETE /health`, a staff `GET` with no password | `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `Referrer-Policy: no-referrer`, `Strict-Transport-Security: max-age=31536000; includeSubDomains` on all four (200, 404, 405, 401); `Cache-Control: no-store` on the staff answer |
| `dast-cors` | `GET` and a preflight `OPTIONS`, from the website origin and from `https://evil.example` | the website origin echoed back (preflight 2xx); the other origin not echoed; never `*` with credentials; `Vary: Origin` on every answer |
| `dast-staff-no-password` | every staff route, no `Authorization` header | 401 (never 2xx, never 5xx) |
| `dast-staff-wrong-password` | one staff `GET` per service with a wrong password | 401 |
| `dast-staff-right-password` | only with `DAST_STAFF_PASSWORD` set: one staff `GET` with it | 200 and `Cache-Control: no-store` |
| `dast-unexpected-method` | `PUT`, `DELETE`, `PATCH`, `TRACE` on every path that does not define them, no credentials | 404 or 405 |
| `dast-odd-input` | ids that are negative, zero, beyond 32 and 64 bit, not numbers, percent-encoded null, traversal, SQL quotes, Arabic, 3000 characters; odd and duplicate query parameters; 500 ids for the names endpoint; wrong content type, empty body, JSON array, `null`, broken JSON, JSON nested 5000 deep, a 400-digit number; long, Unicode, right-to-left, null-character, SQL and format strings in a public form | never a 500 (a 503 with the services' JSON error shape is a designed refusal, not a crash) |
| `dast-rate-limit` | invalid bodies to the public form until a 429 (at most 60) | 429 with `Retry-After` in whole seconds >= 1; meanwhile a staff `GET` still answers 401 and `/health` 200; with `--check-recovery`, accepted again after waiting |
| `dast-error-leak` | a missing page, `DELETE /health`, broken JSON; then every error answer of the run | no `Traceback`, `File "`, `.py`, `pymssql`, `SQL Server`, `Werkzeug` or debugger text; no version in `Server` |
| `dast-website-csp` | `GET /` and `GET /config.js` on the website | the CSP meta is the first element in `<head>`, no `__CSP_API_ORIGINS__` left, every address in `config.js` allowed by `connect-src` |
| `dast-already-rate-limited` | (notice) | reported once per service if a staff route answers 429: this address is already locked out, so that service's other staff checks are skipped instead of producing false findings |
| `dast-unreachable` | (any) | a target that stops answering mid-check is a finding, never a silent pass |

### Safe for the live site

- **Read only by default.** Every request is a `GET`, or a write the service
  rejects before writing anything (an invalid body, no credentials). Complete
  public forms, which store a record, are sent only with
  `--allow-state-changing`, and only CI passes it. A checkout is never
  complete, so no payment is ever started. The one function that sends
  requests refuses a state-changing request without the flag (tested).
- **Staff passwords.** The services lock an address out after 5 wrong
  passwords in 15 minutes, per service; a missing password does not count.
  So every staff route is swept with no password, and exactly one wrong
  password is sent per service. The budget (`WRONG_CREDENTIAL_BUDGET = 1`) is
  enforced in the one class that can send a credential (`StaffCredentials`);
  no other check can, and a test proves a full run sends exactly one per
  service.
- **The public form limit** (5 per 60 s per address on Azure, the services'
  default) is the only limit tripped on purpose, for the address the scan runs
  from, until its window passes. `--skip-rate-limits` leaves that check out.
- **Cold starts.** `--wait-ready SECONDS` polls each `/health` first, and
  again just before each service's own checks, so a service waking from zero
  is not reported as a finding. Waiting only at the start was not enough: on
  the first Azure run, enquiries scaled to zero while the scanner spent ten
  minutes on the other two services (see the Azure results).
- **The staff password**, if wanted, comes only from the environment variable
  `DAST_STAFF_PASSWORD`. There is no option for it, and it is never printed.

## How to run it

Against the local stack (Docker Compose, the same images as Azure), from the
repository root, with the passwords compose needs set in the shell (README,
"Running locally"):

```bash
docker compose -f docker-compose.yml -f security/dast.compose.yml up --build --detach --wait
python security/dast.py --origin http://localhost:8080 --website http://localhost:8080 \
    --service animals=http://127.0.0.1:8001 --service donations=http://127.0.0.1:8002 \
    --service enquiries=http://127.0.0.1:8003 --wait-ready 120
```

`security/dast.compose.yml` only shrinks the public form limit (3 per 5 s) so
the run is quick. `python security/dast.py --list-checks` lists the checks.
Against Azure, see `docs/evidence/2026-11-28-dast-manual/README.md`.

In CI it is the `dast (security/dast.py)` job in `scanners.yml`. It builds
the three images from their Dockerfiles, starts them with compose, makes up
random passwords for the run (masked in the log), scans with
`--allow-state-changing --check-recovery` and the right staff password,
prints the services' logs if anything failed, and deletes the stack. `cd.yml`
deploys only if it passes.

The scanner's own tests (`security/tests/test_dast.py`) run every check
against an in-process fake service, once behaving well and once badly, so
each check is proven able to fail; also the exit codes, the read-only
default, the wrong-password budget and the website's placeholder case. No
real network, no sleeps.

## Results

### Local, 2026-11-28

Services built from commit `9812933` plus this branch's changes, started with
compose and `security/dast.compose.yml`, scanned from the same machine.

| Run | Mode | Requests | Findings | Time |
|---|---|---|---|---|
| 18:26 UTC | CI mode: `--allow-state-changing --check-recovery`, right staff password | 442 | **2** (below) | 99 s |
| 18:33 UTC | the same, after the fix | 442 | 0 | 97 s |
| 18:35 UTC | read only, no staff password (as on Azure) | 412 | 0 | 70 s |

| Check | Expected | Observed (18:33 and 18:35 runs) | Status |
|---|---|---|---|
| `dast-security-headers` | four headers on 200, 404, 405, 401; `no-store` on staff | all present with the exact values on every sample; `no-store` on staff | pass |
| `dast-cors` | website origin echoed, `evil.example` not, `Vary: Origin` | preflight 204 with the origin echoed; `evil.example` preflight 403 and no `Access-Control-Allow-Origin`; `Vary: Origin` everywhere | pass |
| `dast-staff-no-password` | 401 on every staff route | 401 on all 19 (animals 11, donations 5, enquiries 3) | pass |
| `dast-staff-wrong-password` | 401, one per service | 401; exactly one wrong password per service per run | pass |
| `dast-staff-right-password` | 200, `no-store` | 200 with `no-store` on each service (CI mode only) | pass |
| `dast-unexpected-method` | 404 or 405 | 405 on every undefined method, `TRACE` included | pass |
| `dast-odd-input` | never a 500 | before the fix: 500 for a null character in a stored name (animals, enquiries); after: every odd id 404, odd queries 200 or 400, odd bodies 400 or 415, JSON nested 5000 deep 400 | pass after fix |
| `dast-rate-limit` | 429 with integer `Retry-After`; staff 401, health 200 | 429 after 3, `Retry-After` whole seconds; staff 401; health 200; accepted again after the wait | pass |
| `dast-error-leak` | no internals, no version | JSON errors only; `Server: gunicorn` with no version; no traceback in any service log | pass |
| `dast-website-csp` | meta first, filled in, origins allowed | meta first in `<head>`, no placeholder, `localhost:8001` to `8003` allowed by `connect-src` | pass |

### Azure

Three runs by hand from my own machine, read only, no staff password, with
`--wait-ready 180`. The command and steps are in
`docs/evidence/2026-11-28-dast-manual/README.md`; each run's output and a
screenshot are saved there. Times are when each run finished.

| Run | Finished (UTC) | Deployed (`/health` version) | Targets | Requests | Findings | Exit |
|---|---|---|---|---|---|---|
| 1 | 2026-11-28 23:12 | `0d35d3b` | all three and the website | 397 | 2 | 1 |
| 2 | 2026-11-28 23:37 | `0077ebb` | all three and the website | 398 | 3 | 1 |
| 3 | 2026-11-28 23:58 | `0077ebb` | animals and donations | 332 | **0** | 0 |

The services' code was the same in all three runs (`0077ebb` only changed
the scanner). Between them, every check ran clean on every target at least
once on Azure: run 2 covered enquiries and the website, run 3 animals and
donations. Nothing answered differently from the local runs: the ingress
answered every unexpected method, `TRACE` included, with 404 or 405, sent
the services' own security headers through unchanged, and added no version
to `Server`.

**Run 1, 2 findings: the scanner, not the site.**

```
enquiries dast-unreachable dast-cors: GET /health: TimeoutError: The read operation timed out
enquiries dast-unreachable dast-security-headers: GET /health: TimeoutError: The read operation timed out
```

The scanner waited for the services only at the start, then spent about ten
minutes on animals and donations. Enquiries had no traffic in that time and
scaled to zero (the Container Apps default, five idle minutes), so its first
two checks met a cold start and gave up after 15 seconds; its later checks
ran and passed. Fixed in the scanner: it now waits for each service just
before that service's own checks (pull request #69, with tests). Local runs
could never show this: containers in compose do not scale to zero.

**Run 2, 3 findings: transient, not reproduced.**

```
animals dast-unreachable dast-odd-input: POST /api/animals/1/requests: TimeoutError: The read operation timed out
animals dast-unreachable dast-rate-limit: POST /api/animals/1/requests: TimeoutError: The read operation timed out
donations dast-odd-input GET /api/donations/impact with status=%00 answered 500
```

Enquiries came through this time, so run 1's fix worked. Re-tested by hand
within minutes (`retest-after-run2.txt`): the same impact request answered
200 in 0.7 s, and every kind of odd body to the animals form answered 400 or
415 in under 0.2 s. Run 3, twenty minutes later, found nothing on either
service. The most likely cause is a brief stall of the database or the
platform during run 2: two requests in a row to the same service timing out,
and a 500 from a request that only reads the database, fit that, and nothing
in the input does. It could not be confirmed, because Container Apps keeps a
container's log only while it runs and there is no log store (ADR-8); by the
time of the re-test, those replicas had scaled to zero.

## Findings and fixes

**A null character in a public form gave a 500** (`dast-odd-input`, found
2026-11-28 18:26 UTC, local, CI mode). Output of that run:

```
animals dast-odd-input POST /api/animals/{animal_id}/requests with name='a\x00b' (may create data) answered 500
enquiries dast-odd-input POST /api/enquiries with name='a\x00b' (may create data) answered 500
dast: 2 finding(s), 442 request(s), state-changing allowed
```

Cause, from the service log: the database driver, pymssql, writes the
parameters into the SQL text itself, and the null character ends that text
early, so SQL Server saw `Unclosed quotation mark after the character string
'a'` (error 105). The quote escaping still held, so nothing was injected, but
a public form answered 500 and logged a database error. Only the complete
form found it: the read-only run cannot reach the insert, which is why CI
runs with `--allow-state-changing`.

Fix: each service's text validation (`_text` in animals and enquiries,
`_optional_text` in donations) refuses a null character with a 400 (`name
must not contain a null character`), with a test in each service. Re-run at
18:33 UTC: 0 findings.

## Limitations

- **A database error after connecting is a 500, not a 503.** The services
  retry while connecting to a database that is waking (error 40613 and the
  like), but a query that fails on a connection already open is not retried
  and reaches the visitor as a 500. Run 2 on Azure most likely met one. A
  retry around the query, or a 503 asking to try again, would be the fix; not
  built before submission.

- **Behind the staff password**, only one read-only request per service is
  made. The staff write endpoints are not fuzzed with valid credentials, so a
  crash that needs a logged-in staff member is not found here (the services'
  own tests cover their validation).
- **Each run spends one of the five wrong passwords** each service allows an
  address in 15 minutes. A sixth run inside 15 minutes from one address finds
  it locked out and reports `dast-already-rate-limited` instead of checking.
  This happened while the scanner was being written.
- **Payments** are never completed, so the Stripe redirect and the webhook
  with a valid signature are not exercised. In CI a made-up test key lets the
  payment endpoints validate their input; Stripe is never called.
- **The rate limit is per container and in memory.** The scan proves the
  limit works on the replica it reached; a restart or scale to zero resets it
  (accepted in ADR-9).
- **Not a general scanner.** No crawling, no authentication flows, no TLS
  configuration checks (the ingress terminates TLS), no attack payload
  library. It checks the specific promises this system makes.
- **One address.** All requests come from one client, so per-address limits
  are tested, not distributed abuse.

## How it relates to SAST and SCA

| | SAST (`sast.py`) | SCA (`sca.py`) | DAST (`dast.py`) |
|---|---|---|---|
| Looks at | the source | the dependency lists and lock file | the running system |
| Finds | risky code patterns (SQL from strings, `eval`, secrets in code, requests without a timeout) | known vulnerabilities in pinned versions | what the system actually does: headers, CORS, auth, limits, crashes, leaks |
| Misses | anything that only shows at run time, like the null character | our own code | code paths it cannot reach without credentials |

The null character is the example: SAST passed (the SQL is parameterised),
SCA passed (no known vulnerability in pymssql's version), and only a real
request through the real driver to a real SQL Server showed the 500.
