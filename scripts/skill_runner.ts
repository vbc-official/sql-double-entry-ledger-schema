import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
