# Evidence: DAST against Azure, run by hand (2026-11-28)

`security/dast.py` run once against the live system, read only, from my own
machine. What it checks and the local results are in
[`docs/security/dast.md`](../../security/dast.md); the Azure results go in
its "Azure" section, from the output saved here.

## Before running: what it will do to the live site

- **Nothing is written.** Without `--allow-state-changing` (never used
  against Azure) every request is a read, or a write the service rejects
  before writing anything. No form is stored, no payment started.
- **Staff lockout.** One wrong password per service, which is 1 of the 5 each
  service allows an address in 15 minutes. Run it at most once in any
  15 minutes, and do not use the staff portal from the same network with a
  mistyped password just before.
- **The public form limit will trip for your address**, on purpose: 5
  submissions per 60 seconds per address and per service (the services'
  default; Terraform does not change it). For up to about a minute after the
  scan, the donate, contact and adopt forms answer "too many requests" to
  anyone on the same network. Nobody else is affected.
- It wakes the three services and their databases (normal cost, a few cents).

## Steps, in order

From the repository root in PowerShell, on `main` after the DAST pull request
is merged.

1. **Wake the system.** Open https://snsourieu2024ui.z1.web.core.windows.net
   and wait until the homepage counters show numbers. (`--wait-ready` below
   also waits, up to 3 minutes, so a slow wake is not reported as a finding.)

2. **Run the scan and save its output**, one command:

   ```powershell
   python security/dast.py --origin https://snsourieu2024ui.z1.web.core.windows.net --website https://snsourieu2024ui.z1.web.core.windows.net --service animals=https://snsour-ieu2024-animals.politewater-5e265943.germanywestcentral.azurecontainerapps.io --service donations=https://snsour-ieu2024-donations.politewater-5e265943.germanywestcentral.azurecontainerapps.io --service enquiries=https://snsour-ieu2024-enquiries.politewater-5e265943.germanywestcentral.azurecontainerapps.io --wait-ready 180 | Tee-Object -Variable dast; $code = $LASTEXITCODE; $dast | Out-File -Encoding utf8 docs/evidence/2026-11-28-dast-manual/dast-azure-output.txt; "exit code: $code"
   ```

   It shows the output and saves it as UTF-8 (Windows PowerShell's own
   `Tee-Object -FilePath` would save UTF-16, which GitHub shows badly). Exit
   code 0 means no findings, 1 findings, 2 the scanner could not run (its
   reason is printed in red and is not in the saved file: copy it by hand).

   Expect several minutes: the odd-input check waits out the 60-second form
   limit a few times. Do not set `DAST_STAFF_PASSWORD` for this run.

3. **Note the deployed commit**: open
   https://snsour-ieu2024-animals.politewater-5e265943.germanywestcentral.azurecontainerapps.io/health
   and copy `version`.

## What to screenshot

- `dast-azure-terminal.png`: the terminal showing the command, any finding
  lines, the summary line (`dast: N finding(s), N request(s), read only`) and
  the `exit code` line.
- `dast-azure-form-limited.png` (optional, within a minute of the scan): the
  contact form on the website answering "Too many requests", which shows the
  limit the scan tripped is real and goes away by itself.

## Files

| File | What it is |
|---|---|
| `dast-azure-output.txt` | the scanner's full output, saved by the command above |
| `dast-azure-terminal.png` | the screenshot above |

Then fill in the "Azure" block of `docs/security/dast.md` from these: date and
time, commit, command, exit code, every finding and what was done about it,
and anything that answered differently from the local run.
