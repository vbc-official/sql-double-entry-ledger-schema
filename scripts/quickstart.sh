#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="061"
SKILL_SLUG="sql-double-entry-ledger-schema"
REPO_URL="https://github.com/vbc-official/sql-double-entry-ledger-schema.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Ledger Use Case" "Wallet transfers, escrow holds, fee splits, or multi-currency accounting."
  printf '  - %s: %s\n' "Currency & Precision" "Supported currencies and smallest units (e.g., USD cents, JPY yen, crypto satoshis)."
  printf '  - %s: %s\n' "Concurrency & Overdraft Rules" "Which accounts cannot go negative (liability/user wallets) vs system accounts."
  printf '  - %s: %s\n' "Throughput Target" "Peak transfers per second and hot-account contention (e.g., platform fee account)."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts."
  printf '%s\n' "2. [ ] DEFERRABLE zero-sum trigger and immutability triggers."
  printf '%s\n' "3. [ ] Deadlock-free transfer transaction template with idempotency_key handling."
  printf '%s\n' "4. [ ] Daily reconciliation SQL query comparing cached balances against ledger_lines sums."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
