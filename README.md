# FoxLedger — AI-Powered Vendor Invoice Intake

An intelligent, multi-agent Accounts Payable automation pod built on [Lemma](https://lemma.work), submitted for the **Lemma AI Hackathon 2026**.

## 🚀 Live Links

- **Live Invoice Dashboard**: [https://invoices-view.apps.lemma.work](https://invoices-view.apps.lemma.work)
- **Pod Workspace**: [https://lemma.work/pod/019f1f9d-4da3-70e8-9235-225be62a7434](https://lemma.work/pod/019f1f9d-4da3-70e8-9235-225be62a7434)

> **Try it live!** Send an invoice PDF to **vishalprojects2027@gmail.com** and refresh the dashboard to watch the AI agents process it in real-time.

---

## What it does

FoxLedger automates the entire AP invoice intake pipeline — from email ingestion to structured data extraction, multi-layer fraud detection, GSTIN compliance verification, and human-in-the-loop approval workflows with full audit trails.

---

## Architecture: 4 Agents, 2 Trigger Types, 1 External API

```
Gmail Email → Extractor → (DB write) → Validator → (DB update) → Compliance Checker
                                                                        ↓
                                            Dashboard ← Human Approval ← Email Reply
```

| Agent | Trigger | Job |
|---|---|---|
| `extractor` | Gmail email (new invoice or reply) | Parses invoice text/PDF → structured row. Handles approval/rejection replies. |
| `validator` | New invoice row (`pending_extraction`) | Flags duplicates, math errors, new vendors, over-threshold amounts, and fraud |
| `compliance_checker` | After validator, if GSTIN present | Calls gstincheck.co.in live API, caches result on vendor row |
| `reminder` | Daily schedule (8 AM) | Drafts payment reminder notes for approved invoices due within 3 days |

---

## Key Features

- **Live Gmail Ingestion**: Send an invoice PDF → auto-extracted in ~45–90 seconds. Every email triggers a fresh run (no threading issues).
- **Email Reply Approvals**: Reply "approved" or "rejected" to any invoice email → agent updates status with `decided_by` + `decided_at` audit trail automatically.
- **Fraud Detection**: Catches `payment_details_changed` — the dominant real-world invoice fraud pattern.
- **GSTIN Verification**: Live external API call to verify vendor tax registration status in India.
- **Human Checkpoint**: Approve/Reject/Review dropdown in the live dashboard with full timestamped audit trail (received time + decision time).
- **Hallucination-Resistant Extractor**: Never fabricates fields — prefers `null` over guesses. Confidence-scored.
- **Premium Invoice Ledger App**: Dark-mode dashboard with real-time live data (public read), status filters, risk flag badges, and role-based action dropdowns.
- **Fast Runtime**: Both agents run on `system:fast` (Gemini 2.0 Flash) for minimal latency.

---

## Agent Architecture Details

### Extractor Agent
- Reads PDF/text from Gmail attachment or body
- Fuzzy-matches vendor against `vendors` table; creates new vendor record if not found
- Writes structured row to `invoices` table with `status: pending_extraction`
- **Handles reply emails**: if reply contains "approved/rejected/waitlist", updates existing invoice status immediately
- Replies to sender with a structured Markdown extraction summary table

### Validator Agent
Runs 6 checks in sequence on every new `pending_extraction` invoice:

| Check | Flag | Risk |
|---|---|---|
| Payment details differ from vendor's stored account | `payment_details_changed` | 🔴 HIGH |
| Vendor never seen before | `new_vendor` | 🟡 MEDIUM |
| Same invoice number from same vendor already exists | `duplicate` | 🟡 MEDIUM |
| Line item sum ≠ invoice total | `math_mismatch` | 🟡 MEDIUM |
| Amount > approval threshold (from `settings` table) | `over_threshold` | 🟡 MEDIUM |
| Extraction confidence < 0.7 | `low_confidence` | 🟡 MEDIUM |

- **Any flag** → `status: needs_approval` (human review required)
- **No flags** → `status: approved` (clean pass)

### Compliance Checker Agent
- Calls [gstincheck.co.in](https://gstincheck.co.in) API to verify GSTIN
- Caches `gstin_status` on the `vendors` table
- Adds `gstin_invalid` flag to invoice if GSTIN fails verification

### Reminder Agent
- Runs daily at 8 AM
- Finds all `approved` invoices with `due_date` within 3 days
- Writes a human-readable payment reminder to `reminder_note` field

---

## Project Structure

```
invoice-intake/
├── agents/
│   ├── extractor/          # Invoice parsing + email reply routing agent
│   ├── validator/          # Fraud & anomaly detection agent
│   ├── compliance_checker/ # Live GSTIN verification agent
│   └── reminder/           # Scheduled payment reminder agent
├── tables/
│   ├── invoices/           # Main invoice ledger (all fields)
│   ├── vendors/            # Vendor registry with GSTIN cache
│   └── settings/           # Configurable thresholds (approval_threshold_amount)
├── workflows/
│   └── approval/           # Human-in-the-loop approval workflow definition
├── schedules/
│   └── daily-reminder/     # 8 AM daily trigger for reminder agent
├── surfaces/
│   └── gmail/              # Gmail email ingestion surface config
├── functions/
│   └── set_invoice_status/ # Shared status update helper function
└── invoices-view/          # Premium dark-mode Invoice Ledger dashboard app
```

---

## Test Invoices

Four scenario PDFs are available in `Test_files/` for demo purposes:

| File | Vendor | Amount | Expected Outcome |
|---|---|---|---|
| `clean_invoice.pdf` | Tata Consultancy Services | ₹45,000 INR | `approved` (no flags) |
| `payment_changed_invoice.pdf` | Tata Consultancy Services | ₹45,000 INR | 🔴 `payment_details_changed` — fraud flag |
| `over_threshold_invoice.pdf` | Reliance Retail | $8,500 USD | 🟡 `over_threshold` — needs review |
| `invalid_gstin_invoice.pdf` | Wipro Technologies | ₹12,000 INR | 🟡 `gstin_invalid` — compliance fail |

### Demo Flow

1. **Email → extract**: Send `clean_invoice.pdf` → row appears in dashboard in ~60s
2. **Fraud catch**: Send `payment_changed_invoice.pdf` from same vendor → `payment_details_changed` flag fires
3. **Threshold**: Send `over_threshold_invoice.pdf` → flagged for review
4. **Reply approval**: Reply to any invoice email with "approved" → status updates instantly with audit trail
5. **Live dashboard**: Show `Received` + `Decided` timestamps, risk flag badges, and filter by status

---

## Tech Stack

| Layer | Technology |
|---|---|
| Platform | [Lemma](https://lemma.work) — AI agent pods |
| Agent Runtime | `system:fast` — Gemini 2.0 Flash (speed-optimized) |
| External API | [gstincheck.co.in](https://gstincheck.co.in) — GSTIN verification |
| Email Surface | Gmail (custom account, `dm_conversation_reset: 0`) |
| Frontend | Vanilla HTML/CSS/JS — deployed as a public Lemma App |
| Database | Lemma Datastore (PostgreSQL-backed, PUBLIC read access for dashboard) |

---

Built for the **Lemma AI Hackathon 2026**.
