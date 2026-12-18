# Immutable Double-Entry Accounting and Wallet Ledger Schema Design (Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử)

> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-double-entry-ledger-schema` | **License:** MIT

- **EN:** Designs an append-only, balanced double-entry ledger schema in SQL with integer minor-unit amounts, concurrency-safe balance checks, and idempotency keys.
- **VI:** **Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử** - Thiết kế schema sổ cái kế toán kép chỉ thêm mới và luôn cân bằng trong SQL với đơn vị tiền tệ số nguyên, kiểm tra số dư an toàn đồng thời và idempotency keys.

---

## 1. Overview & Core Capabilities / Tổng quan & Chức năng

This bilingual SEO skill equips AI agents and practitioners with a complete, repeatable execution workflow for **Immutable Double-Entry Accounting and Wallet Ledger Schema Design** (**Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử**):
1. **Input Schema Enforcement / Kiểm tra đầu vào:** Validates 4 required input fields before execution begins.
2. **Structured 5-Step Workflow / Quy trình 5 bước chuẩn:** Guides execution from discovery and standards checks through final deliverable generation.
3. **Guardrails & Quality Gate / Kiểm soát chất lượng:** Enforces domain rules, highlights common failure modes, and provides a 4-item verification checklist.

## 2. When to Use & Sample Prompts / Khi nào sử dụng & Câu lệnh mẫu

- Building fintech wallets, marketplace payouts, billing credits, or internal accounting ledgers.
- Replacing mutable balance columns that suffer from race conditions and lack auditability.
- Ensuring every financial movement balances to zero and leaves an immutable audit trail.

**Sample Prompts (EN / VI):**
- *"Use `sql-double-entry-ledger-schema` to execute Immutable Double-Entry Accounting and Wallet Ledger Schema Design for my current project."*
- *"Áp dụng skill `sql-double-entry-ledger-schema` (Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử) cho dự án hiện tại và xuất checklist nghiệm thu."*
- *"Generate the required input template and verification checklist for Immutable Double-Entry Accounting and Wallet Ledger Schema Design."*

## 3. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn

- Store all monetary amounts as signed or unsigned BIGINT in minor units (e.g., cents) paired with an explicit ISO 4217 currency code; never use FLOAT/DOUBLE.
- Every journal transaction must have at least two ledger entries whose signed amounts sum to exactly zero per currency.
- Ledger entries are strictly append-only; corrections are recorded as reversing entries, never via UPDATE or DELETE.

## 4. Required Inputs / Dữ liệu đầu vào

| Input Field | Requirement & Format |
| :--- | :--- |
| **Ledger Use Case** | Wallet transfers, escrow holds, fee splits, or multi-currency accounting. |
| **Currency & Precision** | Supported currencies and smallest units (e.g., USD cents, JPY yen, crypto satoshis). |
| **Concurrency & Overdraft Rules** | Which accounts cannot go negative (liability/user wallets) vs system accounts. |
| **Throughput Target** | Peak transfers per second and hot-account contention (e.g., platform fee account). |

**Sample JSON Payload (`input.json`):**
```json
{
  "Ledger Use Case": "<Wallet transfers, escrow holds, fee splits, or m>",
  "Currency & Precision": "<Supported currencies and smallest units (e.g., U>",
  "Concurrency & Overdraft Rules": "<Which accounts cannot go negative (liability/use>",
  "Throughput Target": "<Peak transfers per second and hot-account conten>"
}
```

## 5. Step-by-Step Workflow / Quy trình thực hiện từng bước

### Step 1: Model Accounts, Journals, and Entries Tables
  - Create accounts (id, account_type [asset/liability/equity/revenue/expense], currency, allow_negative, balance_cached BIGINT).
  - Create journal_entries (id, idempotency_key UNIQUE, description, created_at) and ledger_lines (id, journal_id, account_id, amount BIGINT CHECK (amount <> 0), currency).

### Step 2: Enforce Zero-Sum and Immutability at the Database Layer
  - Add a DEFERRABLE INITIALLY DEFERRED constraint trigger on ledger_lines verifying SUM(amount) = 0 per (journal_id, currency).
  - Attach BEFORE UPDATE OR DELETE triggers on ledger_lines and journal_entries that raise an exception to enforce append-only immutability.

### Step 3: Implement Concurrency-Safe Balance Updates
  - Lock involved accounts in deterministic ascending account_id order using SELECT ... FOR UPDATE.
  - Update accounts.balance_cached atomically and enforce CHECK (allow_negative OR balance_cached >= 0).

### Step 4: Prevent Hot-Account Contention
  - Avoid locking a single global platform-revenue account on every checkout; shard hot system accounts (e.g., revenue_bucket_0..15) or aggregate asynchronously.
  - Keep ledger transactions free of external payment-gateway HTTP calls.

### Step 5: Add Idempotency and Reconciliation Checks
  - Require an idempotency_key UNIQUE constraint on journal_entries so retried webhooks or API calls never double-post.
  - Schedule a periodic reconciliation query verifying accounts.balance_cached = SUM(ledger_lines.amount) for every account.

## 6. Rules, Formulas & Guardrails / Quy tắc & Định mức kiểm soát

- Accounting Equation: For every journal_id and currency, SUM(ledger_lines.amount) = 0.
- Precision Rule: Never store money in FLOAT or REAL; use BIGINT minor units (or NUMERIC(20, 8) for high-precision FX/crypto).
- Deadlock Rule: Always lock accounts in ascending UUID/ID order before inserting ledger_lines.

## 7. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu

### Common Pitfalls to Avoid
- [!] Allowing UPDATE on ledger_lines or accounts.balance directly without a corresponding journal entry, destroying auditability.
- [!] Locking a single global house/fee account on every user transaction, serializing the entire system's throughput.
- [!] Checking balance >= amount in application code before starting a transaction, leading to race-condition overdrafts.

### Verification Checklist
- [ ] Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts.
- [ ] DEFERRABLE zero-sum trigger and immutability triggers.
- [ ] Deadlock-free transfer transaction template with idempotency_key handling.
- [ ] Daily reconciliation SQL query comparing cached balances against ledger_lines sums.

## 8. Installation & Repository Layout / Hướng dẫn Cài đặt & Cấu trúc Kho

### Quick Install / Cài đặt nhanh
```bash
git clone https://github.com/vbc-official/sql-double-entry-ledger-schema.git
```

- **Antigravity Plugin:** Copy this repository into `%USERPROFILE%\.gemini\config\plugins\sql-double-entry-ledger-schema` (Windows) or `~/.gemini/config/plugins/sql-double-entry-ledger-schema` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** Copy `skills/sql-double-entry-ledger-schema/` into `.agents/skills/sql-double-entry-ledger-schema` or `.claude/skills/sql-double-entry-ledger-schema`.

### Repository Layout / Cấu trúc tệp
```text
sql-double-entry-ledger-schema/
├── SKILL.md                              # Bilingual EN/VI agent instruction specification
├── skills/sql-double-entry-ledger-schema/SKILL.md         # Plugin-compatible skill path
├── plugin.json                           # Antigravity plugin manifest
├── README.md                             # Bilingual EN/VI user & SEO guide
└── assets/icon.svg
```

## License / Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
