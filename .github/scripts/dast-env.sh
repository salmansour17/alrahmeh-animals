#!/usr/bin/env bash
# Makes up the passwords and keys for the DAST job's throwaway stack
# (scanners.yml, job dast) and hands them to the later steps.
#
#   bash .github/scripts/dast-env.sh
#
# Each value is new and random on every run, exists only inside this job, and
# is masked before it is used, so the log shows *** wherever it appears. None
# is a real secret: the stack is built, scanned and deleted in the same job.
#
# - the SQL Server sa password and the three database users' passwords:
#   letters and digits only, because they go inside connection strings, and
#   starting "Aa1" so SQL Server's complexity rule (three of upper case, lower
#   case, digits, symbols) always holds;
# - the staff password, given to the services as ADMIN_PASSWORD and to the
#   scanner as DAST_STAFF_PASSWORD, so it can check a right password is let in;
# - a made-up Stripe test key and webhook secret, so the payment endpoints
#   check their input instead of answering 503 (Stripe is never called: the
#   scanner never sends a complete checkout).
set -euo pipefail

: "${GITHUB_ENV:?run inside GitHub Actions}"

random_hex() { openssl rand -hex 16; }

export_masked() {
  local name="$1" value="$2"
  echo "::add-mask::$value"
  printf '%s=%s\n' "$name" "$value" >>"$GITHUB_ENV"
}

for name in MSSQL_SA_PASSWORD ANIMALS_DB_PASSWORD DONATIONS_DB_PASSWORD ENQUIRIES_DB_PASSWORD; do
  export_masked "$name" "Aa1$(random_hex)"
done

staff="Aa1$(random_hex)"
export_masked ADMIN_PASSWORD "$staff"
export_masked DAST_STAFF_PASSWORD "$staff"

export_masked STRIPE_SECRET_KEY "sk_test_dast$(random_hex)"
export_masked STRIPE_WEBHOOK_SECRET "whsec_dast$(random_hex)"

echo "made up 8 values for this job, all masked"
