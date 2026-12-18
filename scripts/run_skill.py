#!/usr/bin/env python3
"""Python runner and input validator for sql-double-entry-ledger-schema."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "061",
  "slug": "sql-double-entry-ledger-schema",
  "title": "Immutable Double-Entry Accounting and Wallet Ledger Schema Design",
  "description": "Designs an append-only, balanced double-entry ledger schema in SQL with integer minor-unit amounts, concurrency-safe balance checks, and idempotency keys.",
  "category": "Database & SQL Engineering",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Ledger Use Case",
      "detail": "Wallet transfers, escrow holds, fee splits, or multi-currency accounting."
    },
    {
      "field": "Currency & Precision",
      "detail": "Supported currencies and smallest units (e.g., USD cents, JPY yen, crypto satoshis)."
    },
    {
      "field": "Concurrency & Overdraft Rules",
      "detail": "Which accounts cannot go negative (liability/user wallets) vs system accounts."
    },
    {
      "field": "Throughput Target",
      "detail": "Peak transfers per second and hot-account contention (e.g., platform fee account)."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Model Accounts, Journals, and Entries Tables",
      "actions": [
        "Create accounts (id, account_type [asset/liability/equity/revenue/expense], currency, allow_negative, balance_cached BIGINT).",
        "Create journal_entries (id, idempotency_key UNIQUE, description, created_at) and ledger_lines (id, journal_id, account_id, amount BIGINT CHECK (amount <> 0), currency)."
      ]
    },
    {
      "stepTitle": "Enforce Zero-Sum and Immutability at the Database Layer",
      "actions": [
        "Add a DEFERRABLE INITIALLY DEFERRED constraint trigger on ledger_lines verifying SUM(amount) = 0 per (journal_id, currency).",
        "Attach BEFORE UPDATE OR DELETE triggers on ledger_lines and journal_entries that raise an exception to enforce append-only immutability."
      ]
    },
    {
      "stepTitle": "Implement Concurrency-Safe Balance Updates",
      "actions": [
        "Lock involved accounts in deterministic ascending account_id order using SELECT ... FOR UPDATE.",
        "Update accounts.balance_cached atomically and enforce CHECK (allow_negative OR balance_cached >= 0)."
      ]
    },
    {
      "stepTitle": "Prevent Hot-Account Contention",
      "actions": [
        "Avoid locking a single global platform-revenue account on every checkout; shard hot system accounts (e.g., revenue_bucket_0..15) or aggregate asynchronously.",
        "Keep ledger transactions free of external payment-gateway HTTP calls."
      ]
    },
    {
      "stepTitle": "Add Idempotency and Reconciliation Checks",
      "actions": [
        "Require an idempotency_key UNIQUE constraint on journal_entries so retried webhooks or API calls never double-post.",
        "Schedule a periodic reconciliation query verifying accounts.balance_cached = SUM(ledger_lines.amount) for every account."
      ]
    }
  ],
  "rules": [
    "Accounting Equation: For every journal_id and currency, SUM(ledger_lines.amount) = 0.",
    "Precision Rule: Never store money in FLOAT or REAL; use BIGINT minor units (or NUMERIC(20, 8) for high-precision FX/crypto).",
    "Deadlock Rule: Always lock accounts in ascending UUID/ID order before inserting ledger_lines."
  ],
  "pitfalls": [
    "Allowing UPDATE on ledger_lines or accounts.balance directly without a corresponding journal entry, destroying auditability.",
    "Locking a single global house/fee account on every user transaction, serializing the entire system's throughput.",
    "Checking balance >= amount in application code before starting a transaction, leading to race-condition overdrafts."
  ],
  "checklist": [
    "Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts.",
    "DEFERRABLE zero-sum trigger and immutability triggers.",
    "Deadlock-free transfer transaction template with idempotency_key handling.",
    "Daily reconciliation SQL query comparing cached balances against ledger_lines sums."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
