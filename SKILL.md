---
name: sql-double-entry-ledger-schema
description: >-
  Use when: Building fintech wallets, marketplace payouts, billing credits, or internal accounting ledgers. Designs an append-only, balanced double-entry ledger schema in SQL with integer minor-unit amounts, concurrency-safe balance checks, and idempotency keys. Produces: Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts. | Kích hoạt khi cần: Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử - Thiết kế schema sổ cái kế toán kép chỉ thêm mới và luôn cân bằng trong SQL với đơn vị tiền tệ số nguyên, kiểm tra số dư an toàn đồng thời và idempotency keys..
---

# Immutable Double-Entry Accounting and Wallet Ledger Schema Design (Thiết kế Schema Sổ cái Kế toán Kép Bất biến và Ví Điện tử)

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-double-entry-ledger-schema`
> **VI Summary:** Thiết kế schema sổ cái kế toán kép chỉ thêm mới và luôn cân bằng trong SQL với đơn vị tiền tệ số nguyên, kiểm tra số dư an toàn đồng thời và idempotency keys.

## 1. When to Use / Khi nào kích hoạt
- Building fintech wallets, marketplace payouts, billing credits, or internal accounting ledgers.
- Replacing mutable balance columns that suffer from race conditions and lack auditability.
- Ensuring every financial movement balances to zero and leaves an immutable audit trail.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- Store all monetary amounts as signed or unsigned BIGINT in minor units (e.g., cents) paired with an explicit ISO 4217 currency code; never use FLOAT/DOUBLE.
- Every journal transaction must have at least two ledger entries whose signed amounts sum to exactly zero per currency.
- Ledger entries are strictly append-only; corrections are recorded as reversing entries, never via UPDATE or DELETE.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **Ledger Use Case** | Wallet transfers, escrow holds, fee splits, or multi-currency accounting. |
| **Currency & Precision** | Supported currencies and smallest units (e.g., USD cents, JPY yen, crypto satoshis). |
| **Concurrency & Overdraft Rules** | Which accounts cannot go negative (liability/user wallets) vs system accounts. |
| **Throughput Target** | Peak transfers per second and hot-account contention (e.g., platform fee account). |

## 4. Step-by-Step Workflow / Quy trình thực hiện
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

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- Accounting Equation: For every journal_id and currency, SUM(ledger_lines.amount) = 0.
- Precision Rule: Never store money in FLOAT or REAL; use BIGINT minor units (or NUMERIC(20, 8) for high-precision FX/crypto).
- Deadlock Rule: Always lock accounts in ascending UUID/ID order before inserting ledger_lines.

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Allowing UPDATE on ledger_lines or accounts.balance directly without a corresponding journal entry, destroying auditability.
- [!] Locking a single global house/fee account on every user transaction, serializing the entire system's throughput.
- [!] Checking balance >= amount in application code before starting a transaction, leading to race-condition overdrafts.

### Verification Checklist
- [ ] Append-only DDL for accounts, journal_entries, and ledger_lines with integer minor-unit amounts.
- [ ] DEFERRABLE zero-sum trigger and immutability triggers.
- [ ] Deadlock-free transfer transaction template with idempotency_key handling.
- [ ] Daily reconciliation SQL query comparing cached balances against ledger_lines sums.
