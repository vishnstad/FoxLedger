# FoxLedger — AI-Powered Vendor Invoice Intake

An intelligent, multi-agent Accounts Payable automation pod built on [Lemma](https://lemma.work).

## What it does

FoxLedger automates the entire invoice intake pipeline for small businesses — from email ingestion to structured data extraction, fraud detection, GSTIN compliance verification, and human-in-the-loop approval workflows.

## Architecture: 4 Agents, 2 Trigger Types, 1 External API

| Agent | Trigger | Job |
|---|---|---|
| `extractor` | New document / Gmail email | Parses invoice text/PDF → structured row |
| `validator` | New invoice row | Flags duplicates, math errors, new vendors, fraud |
| `compliance_checker` | After validator, GSTIN present | Calls gstincheck.co.in API, flags invalid GSTINs |
| `reminder` | Daily schedule (8 AM) | Drafts payment reminder notes for invoices due in 3 days |

## Key Features

- **Live Email Ingress**: Send an invoice to a Gmail account → auto-extracted in ~30 seconds
- **Fraud Detection**: Catches `payment_details_changed` — the real-world dominant fraud pattern
- **GSTIN Verification**: Live external API call to verify vendor tax registration status
- **Human Checkpoint**: Approval workflow with full audit trail (`decided_by`, `decided_at`)
- **Hallucination-Resistant Extractor**: Never fabricates fields — prefers null over guesses
- **Invoice Ledger App**: Premium dark-mode dashboard with real-time stats and filter-by-status

## Live Links

- **Pod**: [https://lemma.work/pod/019f1f9d-4da3-70e8-9235-225be62a7434](https://lemma.work/pod/019f1f9d-4da3-70e8-9235-225be62a7434)
- **Invoice Ledger App**: [https://invoices-view.apps.lemma.work](https://invoices-view.apps.lemma.work)

## Tech Stack

- **Platform**: [Lemma](https://lemma.work) — AI agent pods
- **Agents**: Gemini 3.1 Pro (extractor), Claude Sonnet (validator, compliance_checker, reminder)
- **External API**: [gstincheck.co.in](https://gstincheck.co.in) — GSTIN verification
- **Gmail Surface**: Live email-to-agent ingestion channel
- **Frontend**: Vanilla HTML/CSS/JS deployed as a Lemma App

## Project Structure

```
invoice-intake/
├── agents/
│   ├── extractor/          # Invoice parsing agent
│   ├── validator/          # Fraud & anomaly detection
│   ├── compliance_checker/ # GSTIN verification agent
│   └── reminder/           # Scheduled payment reminders
├── tables/
│   ├── invoices/           # Main invoice ledger
│   ├── vendors/            # Vendor registry with GSTIN cache
│   └── settings/           # Threshold configuration
├── workflows/
│   └── approval/           # Human-in-the-loop checkpoint
├── schedules/
│   ├── daily-reminder/     # 8 AM daily trigger
│   └── check-gstin/        # GSTIN check trigger
├── surfaces/
│   └── gmail/              # Gmail email ingestion surface
├── functions/
│   └── set_invoice_status/ # Shared status update helper
└── invoices-view/          # Premium ledger dashboard app
```

## Test Cases

### Clean Invoice (auto-files)
```
INVOICE
Vendor: Meridian Office Supplies
Invoice Number: INV-1001
Invoice Date: 2026-06-25
Due Date: 2026-07-10
Line Items:
- Printer paper (10 reams) - Qty 10 - Unit ₹25 - Total ₹250
- Pens (2 boxes) - Qty 2 - Unit ₹25 - Total ₹50
Total Amount: ₹300
Currency: USD
```

### Fraud Detection (payment details changed)
```
INVOICE
Vendor: Meridian Office Supplies
Invoice Number: INV-1002
Invoice Date: 2026-06-30
Due Date: 2026-07-14
Payment Details: XXXX-9932
Line Items:
- Office chairs (2 units) - Qty 2 - Unit ₹150 - Total ₹300
Total Amount: ₹300
Currency: USD
```

### Invalid GSTIN (compliance check)
```
INVOICE
Vendor: TechCorp India
Invoice Number: INV-999
Invoice Date: 2026-07-02
Due Date: 2026-07-16
GSTIN: 99FAKE0000A1Z5
Line Items:
- Software License - Qty 1 - Unit ₹500 - Total ₹500
Total Amount: ₹500
Currency: INR
```

## Demo Script

1. **Email → auto-extract**: Send invoice email → watch row appear in 30 seconds
2. **Fraud catch**: Payment details changed → `payment_details_changed` flag, forced to review
3. **GSTIN check**: Invalid GSTIN → live API call → `gstin_invalid` flag
4. **Human approval**: Approve/Reject in workflow, audit trail stamped
5. **Ledger view**: Show `decided_by` + `decided_at` on the Invoice Ledger app

---
Built for the Lemma AI Hackathon 2026.
