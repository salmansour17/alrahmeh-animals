# Al-Rahmeh Association for Animals

A rebuild of the website of [Al-Rahmeh Association for Animals](https://www.alrahmehforanimals.org/)
(جمعية الرحمة للرفق بالحيوان), a small animal rescue in Jordan: three small
services, one per feature domain, and a static website that calls them.

The live site presents adoption listings that are not backed by any record
system, impact counters whose numbers are written into the HTML by hand, and
"Adopt Now" and "Foster Now" buttons that lead to Google Forms. This rebuild
replaces all three: animals are real records with a tracked placement lifecycle,
the homepage counters are computed from records at request time, and adoption
and foster requests are tied to actual animals and decided by staff. It also
carries over everything else the old site offered except its news: the
rescue's story, volunteering, contact details and the gift shop.

**Live:** https://snsourieu2024ui.z1.web.core.windows.net (Azure, deployed
from `main` by `cd.yml`). The services scale to zero when idle, so the first
visit after a quiet spell can take up to a minute; the site says so while it
waits.

## Feature domains

| Domain | Responsibility |
|---|---|
| **Animal intake & adoption** | Animal profiles (species, breed, intake date, medical history) and the placement lifecycle: available → fostering → pending → adopted. |
| **Donation & impact ledger** | Donations recorded against a purpose (medical fund, food fund, general), and the impact statistics derived from them. |
| **Enquiries** _(small third domain)_ | Contact and volunteer messages from the public, kept for staff. |

Each domain is its own service, in `services/<name>/`, with its own database
and its own dependency manifest (ADR-6). No service imports another's code, and
a test in each service fails if that ever changes. They refer to each other by
id only, and only one call crosses between them on the server: the donations
service asks the animals service whether an earmarked animal exists.

## Layout

| Folder | What it is | Port in Compose |
|---|---|---|
| `services/animals/` | Animal intake, the placement lifecycle, adoption and foster requests, offline adoptions, photos | 8001 |
| `services/donations/` | The donation ledger, Stripe card payments, impact figures | 8002 |
| `services/enquiries/` | Contact and volunteer messages | 8003 |
| `ui/` | The website: React, built by Vite into static files | 8080 |
| `db/init.sql` | Local setup: one database and one login per service | |

Each service has its own `requirements.txt`, `Dockerfile` and database, and
`ui/` has its own `package.json`; there is no manifest at the repository root.
Each service's tables are defined by the numbered files in its `migrations/`
folder (ADR-7).

## Requirements

- Docker Desktop, for the whole system
- Python 3.11 or newer and Node.js 20 or newer, only to run a service or the
  website outside Docker

## Running locally with Docker Compose

The whole system starts with one command. First set five passwords in your
shell; they are never written to a file in the repository, and Compose stops
with a message naming any that is missing. The three service passwords go
inside each service's `DATABASE_URL`, so use **letters and digits only**, 8 or
more characters with upper and lower case and a digit (SQL Server's rule).

PowerShell (each is typed at a prompt, so it is not saved in your history):

```powershell
$env:MSSQL_SA_PASSWORD     = Read-Host "SQL Server admin password"
$env:ANIMALS_DB_PASSWORD   = Read-Host "animals service database password"
$env:DONATIONS_DB_PASSWORD = Read-Host "donations service database password"
$env:ENQUIRIES_DB_PASSWORD = Read-Host "enquiries service database password"
$env:ADMIN_PASSWORD        = Read-Host "staff portal password"
docker compose up --build
```

Then open <http://localhost:8080>. What starts, in order:

1. `sqlserver`, one SQL Server for the three databases (its data is kept in a
   Docker volume between runs);
2. `db-init`, which runs `db/init.sql` once and exits: three databases and
   three logins, each login allowed into its own database only;
3. the three services, each built from its own Dockerfile. Each container runs
   its migrations (`python migrate.py`), then for animals the sample animals,
   then gunicorn; if the migrations fail, the web server never starts;
4. `ui-build`, which builds the website with the service addresses in
   `config.js` and exits, and `web`, a stock nginx serving that build.

Every `docker compose` command, even `ps` or `logs`, needs the five variables
set in that shell. `docker compose down` stops everything and keeps the data;
`docker compose down -v` also deletes it. Card donations stay off unless
`STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` are set too.

To see partial failure, stop one service: `docker compose stop animals`. The
website treats a service that does not answer as one that may be waking up: a
banner says "The site is waking up, this can take up to a minute…" while it
keeps trying, and after 90 seconds it says "Could not reach the server. Please
try again." with a **Try again** button. Meanwhile the adoption counter shows a
dash, and the donation figures, the donate page and the contact form keep
working. `docker compose start animals` brings it back (about 10 seconds).
Screenshots are in `docs/evidence/` (taken before the banner existed).

## Running a single service without Docker

A service needs a SQL Server database. With the Compose stack running, the
databases are there but not published to your machine; the simplest way is a
separate SQL Server for development:

```powershell
docker run -d --name alrahmeh-sql -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD=$env:MSSQL_SA_PASSWORD -p 1434:1433 mcr.microsoft.com/mssql/server:2022-latest
```

Create a database in it (any name), then, from the service's folder:

```powershell
pip install -r requirements.txt
$env:DATABASE_URL = "mssql://sa:$([uri]::EscapeDataString($env:MSSQL_SA_PASSWORD))@localhost:1434/animals_dev"
$env:PORT = 8001
python app.py
```

`python app.py` applies the migrations, adds the sample animals (animals only)
and serves with Flask's development server. For the website on its own,
`cd ui && npm ci && npm run dev` serves it on <http://localhost:5173> and
forwards each `/api/...` call to the service on 8001, 8002 or 8003
(`ui/vite.config.js`).

The donations service keeps working with the animals service stopped; only a
staff donation earmarked for an animal is refused, with a 503 asking to retry
(ADR-6).

## Configuration

Every setting is read from the environment at startup. No `.env` file is
required. `PORT`, `DATABASE_URL`, `CORS_ORIGINS`, `FLASK_DEBUG`, `WEB_WORKERS`,
`WEB_THREADS`, `ADMIN_PASSWORD`, the `RATE_LIMIT_*` settings and
`TRUSTED_PROXY_HOPS` are read by every service; the rest by the one named.

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8000` | TCP port to listen on. Values that are not valid port numbers are ignored with a warning. |
| `DATABASE_URL` | _(none; required)_ | The service's own database: `mssql://USER:PASSWORD@HOST:PORT/DATABASE`, with `?encrypt=true` on Azure. A secret, so it has no default; a service will not start without it. |
| `CORS_ORIGINS` | _(none)_ | Website origins allowed to call the service from a browser, comma separated, e.g. `http://localhost:8080`. No wildcard; unset allows none. |
| `WEB_WORKERS` | `1` | gunicorn worker processes in the container. One, so the in-memory rate limits and name cache are shared by every request. |
| `WEB_THREADS` | `4` | Threads in that worker, serving requests side by side. |
| `RATE_LIMIT_PUBLIC_FORM_MAX`, `RATE_LIMIT_PUBLIC_FORM_WINDOW_S` | `5`, `60` | Public form submissions allowed per client per window (the request, contact and checkout forms); over it, `429` with `Retry-After`. |
| `RATE_LIMIT_STAFF_AUTH_MAX`, `RATE_LIMIT_STAFF_AUTH_WINDOW_S` | `5`, `900` | Wrong staff passwords allowed per client per window, in each service on its own; then even the right one gets `429` until the window passes. |
| `TRUSTED_PROXY_HOPS` | `1` | Proxies in front of the service that append to `X-Forwarded-For` (on Azure, the Container Apps ingress). `0` ignores the header. The limits are counted in memory, so they reset when the app scales to zero; a nonsense value in any of these settings stops the start. |
| `SAMPLE_ANIMALS` | `1` | _(animals)_ When the database has no animals, add six sample animals at startup (via the same service as a staff intake) so the animal pages have something to show. `0` starts empty. Never adds to a database that already has animals. |
| `FLASK_DEBUG` | `0` | Set to `1` for the Flask reloader and tracebacks in development. |
| `ADMIN_PASSWORD` | _(unset)_ | Shared password for the staff-only endpoints. **Unset disables them**, returning 503 rather than allowing access. |
| `STRIPE_SECRET_KEY` | _(unset)_ | _(donations)_ Stripe **test-mode** secret key (`sk_test_…`). Unset, or a live `sk_live_…` key, disables card donations (503); the rest of the site keeps working. |
| `STRIPE_WEBHOOK_SECRET` | _(unset)_ | _(donations)_ Signing secret (`whsec_…`) used to verify that webhook calls really come from Stripe. Unset disables card donations. |
| `CLIQ_ALIAS` | _(unset)_ | _(donations)_ The rescue's CliQ alias, shown on the donate page as a way to give without a card. Unset hides it. |
| `BANK_NAME`, `BANK_IBAN`, `BANK_ACCOUNT_NAME` | _(unset)_ | _(donations)_ Bank-transfer details for the donate page. Shown only when at least the IBAN and account name are set. |
| `ANIMALS_URL` | `http://animals:8000` | _(donations)_ Where the animals service answers. The default is its Docker Compose name; outside Compose, e.g. `http://127.0.0.1:8001` (not `localhost`: on Windows, Python tries IPv6 first and waits about 2 s before falling back, past the 2-second earmark check). |
| `ANIMALS_TIMEOUT_S` | `2` | _(donations)_ Seconds before a call to the animals service is given up. Values outside (0, 60] fall back to the default. |
| `ANIMAL_NAMES_TTL_S` | `300` | _(donations)_ Seconds the staff list keeps an earmarked animal's name before asking the animals service again. Names only: the earmark check always asks live. Values outside 1-3600 fall back to the default. |
| `ANIMAL_NAMES_CACHE_SIZE` | `1000` | _(donations)_ Most animal names kept in memory; the oldest go first. Values outside 1-100000 fall back to the default. |
| `PUBLIC_BASE_URL` | `http://localhost:5173` | _(donations)_ The website's origin. Donors return here after paying. Must be a bare `http(s)://host[:port]`; anything else disables card donations. |

## Card donations (Stripe test mode)

**Without keys, card donations are switched off on purpose.** A plain
start of the donations service sets no Stripe keys, so the two payment
endpoints answer 503 and the donate page offers CliQ and bank
transfer instead. Everything else works. A site must never take payments with
keys it was not given; see ADR-5.

The card flow itself is tested without keys or network: `pytest` signs
Stripe-format webhooks locally with a dummy secret and runs the real Stripe
adapter against them. It was also verified by hand against Stripe's sandbox: a
USD 35.97 test payment recorded once as 25.503 JOD, a resent webhook answered
200 with no second row, and a forged signature was refused with 400.

**To try it yourself** (about ten minutes, with a free Stripe account in test mode):

1. Create an account at `dashboard.stripe.com/register`, switch to **test mode**
   (or a sandbox), and copy the secret key from **Developers → API keys**. It
   starts `sk_test_`. A live `sk_live_` key is refused.
2. Install the [Stripe CLI](https://github.com/stripe/stripe-cli/releases) and,
   in one window, forward Stripe's confirmations to the app:

   ```powershell
   $env:STRIPE_SECRET_KEY = Read-Host "Paste sk_test key"
   stripe listen --events checkout.session.completed --forward-to localhost:8002/api/donations/stripe/webhook --api-key $env:STRIPE_SECRET_KEY
   ```

   It prints a signing secret starting `whsec_`.
3. In a second window, start the donations service with both values (and the
   other services and the website as in "Running locally"):

   ```powershell
   $env:STRIPE_SECRET_KEY     = Read-Host "Paste sk_test key"
   $env:STRIPE_WEBHOOK_SECRET = Read-Host "Paste the whsec secret"
   docker compose up --build
   ```

   With both set, Compose passes them to the donations service. The CLI's
   `--forward-to` port 8002 is the donations service's port in Compose.

4. Open `http://localhost:8080/donate`, choose an amount and continue. Stripe's
   sandbox checkout opens; pay with card `4242 4242 4242 4242`, any future
   expiry date and any CVC. You return to the thank-you page, the CLI shows the
   confirmation with a 200, and the homepage total rises.

Card payments are charged in US dollars at the Central Bank of Jordan's fixed
rate, because a Stripe test account cannot charge Jordanian dinars; the ledger
records the dinar amount (ADR-5). On a real deployment the two keys go into the
host's environment and the webhook address is registered once in the Stripe
dashboard instead of using `stripe listen`.

## Staff access

Admitting an animal, moving it through the placement lifecycle and recording a
donation are staff actions, protected by one shared password supplied as
`ADMIN_PASSWORD`, set to the same value for every service. Send it as the password half of an HTTP Basic credential; the
username is ignored, because there is one shared secret rather than a set of
accounts.

```powershell
$env:ADMIN_PASSWORD = Read-Host "Choose a staff password"   # typed at a prompt, so not saved in shell history
# then start each service from this window, as in "Running locally"
```

Staff then sign in at **`/staff`**, the staff portal, with that password. It is
kept only in the page's memory while the tab is open, never in the browser's
storage or a cookie. The portal covers adoption and foster requests, contact and
volunteer messages, recording donations received offline and adoptions arranged
offline, and managing animals (admitting, status, medical records, photos and
the public profile).

There is deliberately no default password and no fallback. With `ADMIN_PASSWORD`
unset, the staff endpoints answer 503 and the public site continues to work, so
a deployment that forgets to configure the secret is locked rather than exposed.

This is not a user-account system, and it is not meant to be: two members of
staff share one credential. The limitations are real and worth stating — no
per-person audit trail, no way to revoke one person's access without changing the
password for everyone, and the secret travels in a header, so it depends on HTTPS
in front of the app. For an organisation this size those were acceptable trades
against maintaining a users table that serves neither feature domain.

### Staff tasks without the portal

Every portal action is an ordinary staff-only API call, so each can also be done
from PowerShell. Run this once in the window where `ADMIN_PASSWORD` is set; it
reads the password from the environment, so it never appears in a command:

```powershell
$auth = @{ Authorization = "Basic " + [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("staff:$env:ADMIN_PASSWORD")) }
$api = "http://localhost:5173/api"   # with `npm run dev`, which forwards each call to its service; under Compose, use each service's own port (8001 animals and requests, 8002 donations, 8003 enquiries)
function Send($method, $path, $body) { Invoke-RestMethod -Method $method "$api$path" -Headers $auth -ContentType "application/json" -Body ($body | ConvertTo-Json) }
```

| Task | Command |
|---|---|
| Admit an animal | `Send Post /animals @{ name = "Zaytoon"; species = "Dog"; breed = "Canaan Dog"; intake_date = "2026-09-01" }` |
| Move it through the lifecycle | `Send Post /animals/1/transitions @{ to = "fostering" }` |
| Add a vaccination | `Send Post /animals/1/medical-records @{ record_type = "vaccination"; description = "Rabies"; occurred_on = "2026-09-05" }` |
| Set its public profile | `Send Put /animals/1/profile @{ born_on = "2025-04-10"; colour = "Sandy gold"; personality = "Gentle"; weight_kg = "18.5"; about = "Loves long walks." }` |
| Upload a photo | `Invoke-RestMethod -Method Put "$api/animals/1/photo" -Headers $auth -ContentType "image/jpeg" -InFile .\zaytoon.jpg` |
| See open adoption and foster requests | `(Invoke-RestMethod "$api/requests?status=open" -Headers $auth).requests` |
| Approve or decline one | `Send Post /requests/3/decision @{ outcome = "approved" }` |
| Read new messages | `(Invoke-RestMethod "$api/enquiries?handled=false" -Headers $auth).enquiries` |
| Mark a message handled | `Send Post /enquiries/2/handled @{}` |
| Record a cash, CliQ or bank donation | `Send Post /donations @{ amount_jod = "25.500"; purpose = "food_fund"; received_on = "2026-10-01" }` |
| Record adoptions arranged offline | `Send Post /animals/offline-adoptions @{ animal_count = 300; adopted_on = "2025-12-31"; note = "January 2018 to December 2025" }` |
| List recent donations | `(Invoke-RestMethod "$api/donations?limit=20" -Headers $auth).donations` |

## Website

The React app lives in `ui/` and is built by Vite into `ui/dist`, plain static
files. The build is not committed. Where each service lives is configuration:
`ui/public/config.js` is loaded before the app, and the deployment replaces it
with the real addresses. Locally its addresses are empty, so calls stay on the
dev server and are forwarded.

```bash
cd ui
npm ci            # once, installs the exact versions in package-lock.json
npm run dev       # live-reloading site on http://localhost:5173, with the three services running
npm run build     # static files in ui/dist
```

The visual design follows three reference designs the project owner supplied:
a peach-to-sage hero with tilted tags, a paw-shaped hero whose toes show
adoptable animals and link to their profiles, and an arch-shaped profile with
PREV and NEXT. The logo is the rescue's own, recoloured blue.

## Deploying to Azure

Every push to `main` deploys through `.github/workflows/cd.yml`, and only after
the five check workflows pass on the same commit. What the workflow expects
(secrets, variables, Terraform state) is listed in
[`docs/deployment.md`](docs/deployment.md). The rest of this section is the
one-time setup that has to exist before its first run.

### Live system

| What | Where |
|---|---|
| Website | https://snsourieu2024ui.z1.web.core.windows.net |
| animals | https://snsour-ieu2024-animals.politewater-5e265943.germanywestcentral.azurecontainerapps.io |
| donations | https://snsour-ieu2024-donations.politewater-5e265943.germanywestcentral.azurecontainerapps.io |
| enquiries | https://snsour-ieu2024-enquiries.politewater-5e265943.germanywestcentral.azurecontainerapps.io |
| Resource group | `rg-snsour-ieu2024` (Container Apps and storage in `germanywestcentral`, SQL server in `spaincentral`) |

Each service answers `GET /health`. These addresses come from Terraform's
outputs (`website_url`, `service_urls`), recorded in
`docs/evidence/2026-11-25-first-deploy/`.

### Bootstrap (once, by hand)

The pipeline's identity is Contributor on one resource group. Contributor
cannot assign roles, and nothing can create the group it lives in or the
identity it signs in as, so these few things are created once by the
subscription's owner. After that, nothing in Azure is changed by hand; only
the pipeline changes it.

The scripts are in [`infra/bootstrap/`](infra/bootstrap/). Every name in them
comes from `infra/bootstrap/common.sh` (the values in `system.yaml`), and each
can be overridden from the environment. They contain no secrets, check before
they create anything, and can be run again safely. Run them in **Azure Cloud
Shell (Bash)**, which already has `az` and `gh`.

Steps marked **(by hand)** need a person in the Azure portal or in GitHub's
settings.

**0. Sign in (by hand).** Open Cloud Shell as the subscription's owner, clone
the repository, and run `gh auth login` as someone who can change the
repository's settings.

**1. Providers and resource group:** `infra/bootstrap/01-providers-and-group.sh`.
- *What it does:* registers `Microsoft.App`, `Microsoft.OperationalInsights`,
  `Microsoft.Sql`, `Microsoft.Storage` and `Microsoft.ManagedIdentity`, then
  creates `rg-snsour-ieu2024`. Terraform registers nothing itself
  (`resource_provider_registrations = "none"`), because registering needs
  rights over the whole subscription.
- *Verify:* `az provider show --namespace Microsoft.App --query registrationState`
  says `Registered`, and `az group show --name rg-snsour-ieu2024` finds the group.
- *Tear down:* `az group delete --name rg-snsour-ieu2024` deletes the group
  and **everything in it**: the services, the databases with their data, the
  website and Terraform's state. It cannot be undone. Providers can stay
  registered; they cost nothing.

**2. Storage:** `infra/bootstrap/02-storage.sh`.
- *What it does:* creates the storage account `snsourieu2024ui` (HTTPS only,
  TLS 1.2, no anonymous blob access), turns on the static website with
  `index.html` as the 404 page too, so a link such as `/animals/3` loads the
  React app instead of an error, and creates the private `tfstate` container
  for Terraform's state.
- *Verify:* `az storage blob service-properties show --account-name snsourieu2024ui --auth-mode key --query staticWebsite`
  shows `enabled: true` with both documents set to `index.html`, and
  `az storage container list --account-name snsourieu2024ui --auth-mode key --output table`
  lists `tfstate`.
- *Tear down:* `az storage account delete --name snsourieu2024ui --resource-group rg-snsour-ieu2024`.
  This also deletes Terraform's state, so do it only after everything
  Terraform created is gone.

**3. The pipeline's identity:** `infra/bootstrap/03-pipeline-identity.sh`.
- *What it does:* creates the managed identity `snsour-ieu2024-github`, gives
  it Contributor on the resource group only, and trusts GitHub's sign-in
  tokens (OIDC) for it, but only from the `main` branch of this repository,
  so a branch or a fork cannot deploy. There is no password.
- *Verify:* `az identity federated-credential list --identity-name snsour-ieu2024-github --resource-group rg-snsour-ieu2024 --query "[].subject"`
  shows the two `...:ref:refs/heads/main` subjects, and
  `az role assignment list --assignee <its principalId> --all --output table`
  shows exactly one role, Contributor, on `rg-snsour-ieu2024`.
- *Tear down:* `az role assignment delete --assignee <its principalId> --role Contributor --resource-group rg-snsour-ieu2024`,
  then `az identity delete --name snsour-ieu2024-github --resource-group rg-snsour-ieu2024`
  (its trust entries go with it).

**4. GitHub settings:** `infra/bootstrap/04-github-settings.sh`.
- *What it does:* sets the variables `PREFIX`, `LOCATION`, `SQL_LOCATION`,
  `RESOURCE_GROUP` and `UI_STORAGE`; stores the identity's client ID and the
  tenant and subscription IDs as secrets; and asks, at a hidden prompt, for
  each password secret that is not set yet (`SQL_ADMIN_PASSWORD`, the three
  `*_DB_PASSWORD`, `ADMIN_PASSWORD`). The database passwords go into a
  connection string, so use letters and digits only.
- **(by hand, optional)** Stripe: create the test-mode key and webhook in the
  Stripe dashboard and set `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`
  with `gh secret set` (see "Card donations"). Without them, card donations
  stay off and everything else works.
- *Verify:* `gh secret list` and `gh variable list` show every name in the
  header of `cd.yml`. Values are never shown.
- *Tear down:* `gh secret delete <NAME>` and `gh variable delete <NAME>` for
  each.

**5. Reader for the professors:** `infra/bootstrap/05-professor-reader.sh`.
- *What it does:* gives each professor Reader on the resource group, the
  narrowest scope that shows the whole project: they can see every resource,
  its settings and logs, and change nothing. Their addresses are supplied
  when it runs and are never stored in this repository:
  `PROFESSOR_EMAIL_1=... PROFESSOR_EMAIL_2=... ./05-professor-reader.sh`.
  Without both, it stops before calling Azure.
- **(by hand, if needed)** If Azure says a user does not exist, invite them
  first as a guest (portal: Microsoft Entra ID > Users > Invite external user).
- *Verify:* `az role assignment list --resource-group rg-snsour-ieu2024 --role Reader --output table`.
- *Tear down:* `az role assignment delete --assignee <address> --role Reader --resource-group rg-snsour-ieu2024`.

**6. First deploy.** Push to `main` (through a pull request: `main` is
protected). The first run is expected to fail until steps 7 and 8 are done:
- **(by hand)** the Container Apps cannot pull the images until each GHCR
  package (`alrahmeh-animals`, `alrahmeh-donations`, `alrahmeh-enquiries`) is
  made public in its GitHub package settings;
- the services cannot sign in to their databases until their users exist
  (step 7), so the health check times out.
- *Verify:* the run's Terraform step shows the Container Apps and the SQL
  server, and its database step prints three `... created`.

**7. The database users:** `infra/bootstrap/create-db-users.ps1`, run in
PowerShell on your own machine (it uses Docker for `az` and `sqlcmd`, signed in
through the `alrahmeh-azure-cli` volume), after step 6 has created the
databases.
- *What it does:* opens the SQL firewall to your own IP only, creates each
  service's own user inside its own database (`animals_app`,
  `donations_app`, `enquiries_app`) with only the roles its migrations and
  queries need, and removes the firewall rule again whatever happens. It asks
  for the passwords at hidden prompts; they are the same values as the GitHub
  secrets.
- *Verify:* it prints `ok: <user> in <database>` three times and
  `Removing the temporary firewall rule`.
- *Tear down:* the users are deleted with their databases.

**8. Re-run the failed deploy.** The health step must show every service
answering `{"status": "ok", "db": "ok"}`.
- *Verify:* `curl https://snsour-ieu2024-animals.politewater-5e265943.germanywestcentral.azurecontainerapps.io/health`
  (and the same for the other two); the first call after a quiet spell can
  take up to a minute while the service and its database wake up.

**Tearing everything down.** `az group delete --name rg-snsour-ieu2024`
removes every Azure resource of the project at once (step 1). Then remove the
GitHub secrets and variables (step 4) and make the three GHCR packages
private or delete them. The identity's role and the professors' Reader role
were scoped to the group and go with it.

## Tests

Each service is tested on its own, from its own folder, against a real SQL
Server. Each run creates its own database with a random name, applies the
service's migrations to it, empties the tables before every test, and drops
the database at the end, so no test touches a real database. Point the tests
at a SQL Server with `MSSQL_SA_PASSWORD` (for one on `localhost:1433`) or
`TEST_SQLSERVER_URL` (any host and port):

First start the development SQL Server from "Running a single service
without Docker" (the `docker run` on port 1434), and install the services'
requirements, which include pytest, in a virtual environment. From the
repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r services/animals/requirements.txt -r services/donations/requirements.txt -r services/enquiries/requirements.txt
```

Then:

```powershell
$env:TEST_SQLSERVER_URL = "mssql://sa:$([uri]::EscapeDataString($env:MSSQL_SA_PASSWORD))@localhost:1434/master"
cd services/animals;   pytest --cov --cov-report=term-missing
cd ../donations;       pytest --cov --cov-report=term-missing
cd ../enquiries;       pytest --cov --cov-report=term-missing
```

Coverage is measured on each service's domain package and excludes Flask
blueprints (`routes.py`), which are routing glue rather than business logic.
Besides the domain rules, each service tests its migration runner (a second
run applies nothing, an edited migration stops the start, a failed migration
leaves no trace, no migration drops anything), the connection retry, and CORS.
The donations tests check the call to the animals service over real HTTP,
against a stand-in served on a random local port (`tests/animals_stub.py`).

The website's tests (Vitest) cover the code that waits for a sleeping service
(`ui/src/net/`), with a scripted stand-in for the network and a fake clock, and
the staff Messages tab's rules and the gift shop's order prefill
(`ui/src/staff/`, `ui/src/shop/`):

```powershell
cd ui; npm ci; npm test
```

Measured 2026-11-29 at 15:59 UTC at commit `5c235bb`, the services against
SQL Server 2022 in a local container, with the commands above. The working
tree was not clean, but only in documentation (`AI_USAGE.md`, `CLAUDE.md` and
report drafts); no code differed from the commit.

| Suite | Passed | Coverage | Command |
|---|---|---|---|
| animals | 339 of 339 | 100% of the domain package (628 statements) | `pytest --cov --cov-report=term-missing` in `services/animals` |
| donations | 413 of 413 | 100% of the domain package (604 statements) | the same, in `services/donations` |
| enquiries | 157 of 157 | 100% of the domain package (142 statements) | the same, in `services/enquiries` |
| scanners (`security/`) | 312 of 312: DAST 81, SAST 158, SCA 73 | 99% (`dast.py` 99%, `sast.py` and `sca.py` 100%) | `pip install -r requirements-test.txt`, then `python -m pytest --cov` in `security` |
| website | 42 of 42 (33 on `5c235bb`, 9 added with the UI changes, measured on `abd9aa4`) | not measured | `npm ci`, then `npm test` in `ui` |

The scans the same afternoon: `security/sast.py` found 0 issues in the
services and the website; `security/sca.py`, which asks the OSV vulnerability
database online (queried 2026-11-29 at 16:03 UTC), found 6 known
vulnerabilities in each service's dependencies, none at HIGH or above (flask
and pytest, LOW and MEDIUM), and none in the website's.

CI fails a service below 70%. The figure counts each service's domain package
only, not its shared modules such as `db.py` or `migrate.py`, which are tested
but not measured (ADR-9).

### Clean-clone check (2026-11-29)

Verified from a fresh clone of `main` at commit `5e99647` on 2026-11-29, in a
new empty folder, following this README and nothing else (Git Bash on
Windows, Docker Desktop):

1. `git clone https://github.com/salmansour17/alrahmeh-animals.git`: no
   `.env` file in it, as designed.
2. The five passwords set in the shell (made-up local values, letters and
   digits), then `docker compose up --build` (run with `--detach --wait` to
   test it while it ran). Ready in 47 s, with image layers already cached on
   this machine; a first build takes longer. `db-init` and `ui-build` exited
   with 0; the three services and nginx were healthy.
3. Each `GET /health` on ports 8001, 8002 and 8003 answered 200
   `{"db":"ok","status":"ok","version":"dev"}`, and the website on 8080
   answered 200. The logs showed every migration applied once (animals 001 to
   003, donations 001 to 003, enquiries 001 and 002) and 6 sample animals.
4. `docker compose stop animals`: the banner, then "Could not reach the
   server", the adoption counter a dash and the donation figures still shown,
   as described above; `docker compose start animals` and it answered again
   within about 10 s.
5. The tests as in "Tests", against the development SQL Server on port 1434:
   animals 339, donations 413, enquiries 157 passed, each 100%; the website
   33 passed. The same numbers as the table above.
6. `docker compose down -v`, and the clone removed.

Rechecked after the website changed, from a fresh clone of the branch
`feat/ui-polish` at `abd9aa4` (not yet merged into `main` at the time), on
2026-11-29: `docker compose up --build` healthy in 33 s, every `/health` 200
with `db: ok`, the website 200 with the new staff filter in its build, and 42
website tests passed. No service code changed, so the service numbers above
stand.

Two README gaps found this way and fixed here: the Tests section did not say
to install the requirements or where its SQL Server on port 1434 comes from,
and the partial-failure paragraph described the site before the cold-start
banner. One difference specific to this machine: an old container already
used the name `alrahmeh-sql`, so the development SQL Server was started with
the same command under another name.

### Clean-clone check of the Assignment 1 monolith (2026-10-04)

A fresh `git clone` from GitHub into an empty folder, a new virtual
environment, `pip install -r requirements.txt` and `python app.py`, with no
configuration except `PORT=8765`, so it could not clash with a copy on 8000:

- Ready in 1.8 s, listening on `0.0.0.0`. The schema created itself and
  `data/alrahmeh.db` appeared; there was no prompt and no manual step.
- No Node, no `node_modules` and no `.env` file: the committed `static/dist`
  served the homepage, `/animals`, `/donate` and `/staff` (all 200).
- `GET /api/donations/impact` answered 200 with zeroed totals, computed from
  the empty ledger.
- `POST /api/donations/checkout` answered 503 and the log said why: without
  Stripe keys, card donations stay off and the rest of the site works.
- `pytest --cov=domains` in the clone: every test passed, 100%.

100% line coverage says every line ran, not that every case is covered; ADR-4
records what the tests deliberately leave thin.

## Pre-commit hooks

Two checks run on your machine before each commit (`.pre-commit-config.yaml`):
ruff lints and formats the Python, and gitleaks refuses a commit that contains
something that looks like a secret. CI runs the same checks again, so the hooks
only save a round trip; they are not the safety net.

```bash
pip install pre-commit
pre-commit install            # once per clone: runs the hooks on every commit
pre-commit run --all-files    # run them on everything, e.g. after changing the config
```

## API

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /api/animals` | public | List animals (`?status=` to filter) |
| `GET /api/animals/<id>` | public | One animal, with vaccinations only |
| `GET /api/animals/stats` | public | Animals per placement status (homepage "found homes") |
| `GET /api/animals/<id>/staff` | staff | Full record: notes, medical history, status history |
| `POST /api/animals` | staff | Admit an animal |
| `POST /api/animals/<id>/transitions` | staff | Move through the placement lifecycle |
| `POST /api/animals/<id>/medical-records` | staff | Add a medical record |
| `PUT /api/animals/<id>/profile` | staff | Set the public profile: age, colour, personality, weight, about |
| `GET /api/animals/<id>/photo` | public | The animal's photo (WebP, metadata stripped) |
| `PUT /api/animals/<id>/photo` | staff | Upload a photo (JPEG, PNG or WebP, up to 10 MB) |
| `POST /api/animals/<id>/requests` | public | Ask to adopt or foster this animal |
| `GET /api/requests` | staff | Adoption and foster requests (`?status=open`) |
| `POST /api/requests/<id>/decision` | staff | Approve or decline a request |
| `GET /api/animals/offline-adoptions` | staff | Adoptions recorded from outside the site |
| `POST /api/animals/offline-adoptions` | staff | Record adoptions arranged offline |
| `GET /api/donations/impact` | public | Homepage totals, aggregates only |
| `GET /api/donations` | staff | Donations, newest first (`?limit=`, max 200, `?offset=`) |
| `GET /api/donations/<id>` | staff | One donation |
| `POST /api/donations` | staff | Record a cash or bank-transfer donation |
| `POST /api/donations/checkout` | public | Start a card donation (Stripe Checkout) |
| `POST /api/donations/stripe/webhook` | Stripe-signed | Stripe confirms a payment |
| `GET /api/donations/offline-methods` | public | CliQ and bank details, if configured |
| `POST /api/enquiries` | public | Send a contact or volunteer message |
| `GET /api/enquiries` | staff | Messages (`?handled=false`) |
| `POST /api/enquiries/<id>/handled` | staff | Mark a message handled |
| `GET /health` | public | Every service. 200 `{"status": "ok", "db": "ok", "version": "<git sha>"}` when the service can read and write its own database, 503 with `"status": "error"` otherwise |
| `GET /api/meta/schema` | staff | Tables present, to confirm the schema applied itself |

Amounts are sent as a string of Jordanian dinars, `"amount_jod": "25.500"`,
never as a JSON number, and come back both as `amount_fils` (an integer) and as
that string. Donations cannot be edited or deleted: those requests answer 405,
and the database refuses them too.

**Frontend rule:** donor names, animal names and notes are user-supplied text.
They are rendered only through React's normal escaping; `dangerouslySetInnerHTML`
is banned in this codebase.

## Project documents

- [`ADR.md`](ADR.md) — architecture decision record
- [`AI_USAGE.md`](AI_USAGE.md) — log of AI assistance
- [`docs/report-assignment-2.pdf`](docs/report-assignment-2.pdf) — the Assignment 2 report: the split, migrations on Azure, the pipeline, operating it
- [`docs/report.pdf`](docs/report.pdf) — the Assignment 1 report: SDLC discussion, architecture and schema diagrams of the monolith

## Contact

Al-Rahmeh Association for Animals — admin@alrahmeh.org ·
[Facebook](https://facebook.com/Rahmehforanimals) ·
[Instagram](https://instagram.com/rahmehforanimals)
