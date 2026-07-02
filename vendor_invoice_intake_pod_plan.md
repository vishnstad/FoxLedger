# Vendor Invoice Intake Pod — MVP Build Plan

## 1. Positioning (say this in your pitch)
"Enterprise AP automation (Ramp, Hypatos, HighRadius) is built for finance departments with dedicated AP staff and ERP integrations. Small businesses don't have that — invoices arrive scattered across email and WhatsApp, and someone eyeballs them before paying. This is a Lemma Pod that gives a small business a single intake point, automatic extraction, anomaly flagging, and a one-tap approval queue — no ERP, no AP team required."

---

## 2. MVP Scope — be ruthless about this

**In scope (build this):**
- One intake channel working reliably: **email** (Gmail via Lemma's native ingress). This is far more demo-reliable than WhatsApp Business API, which needs its own account setup/verification that will eat hours you don't have.
- One document type: **invoices** (PDF or image attachment).
- Extraction → structured table row.
- Validation against a small persistent vendor/budget table (duplicate check, new-vendor check, over-threshold check, math check).
- A human approval queue app (approve / reject / edit-and-approve).
- Clean invoices route to an "auto-filed" state without human touch; flagged invoices sit in the queue.

**Explicitly out of scope (say this out loud in your demo — it shows product judgment, not weakness):**
- WhatsApp ingress (mention as "designed for, not wired up yet" — Lemma supports it natively, which is a good line to say even if unused)
- Real payment execution / bank integration
- Multi-currency handling beyond a stored label
- OCR fine-tuning per vendor — rely on the LLM's native document understanding, don't build custom parsers
- Multi-user roles/permissions beyond "owner approves"

This scoping is your strongest lever for the 25% execution-quality score. A tight loop that works beats a broad one that half-works.

---

## 3. Data Model (Lemma Tables)

### `vendors`
| field | type | notes |
|---|---|---|
| id | string (pk) | |
| name | string | normalized, e.g. "Acme Supplies" not "ACME SUPPLIES LLC" |
| email | string | sender identity match |
| first_seen_date | date | used for "new vendor" flag |
| total_invoices_received | number | incremented by agent |
| avg_invoice_amount | number | optional, for anomaly detection |
| status | enum | `active`, `flagged`, `blocked` |

### `invoices`
| field | type | notes |
|---|---|---|
| id | string (pk) | |
| vendor_id | string (fk → vendors) | |
| document_id | string (fk → Lemma document store) | link to raw file |
| invoice_number | string | vendor's own invoice #, used for dup detection |
| invoice_date | date | |
| due_date | date | |
| amount | number | |
| currency | string | just store the label, no conversion |
| line_items | json | array of {description, qty, unit_price, total} |
| extraction_confidence | number (0-1) | agent self-reported |
| status | enum | `pending_extraction`, `auto_filed`, `needs_approval`, `approved`, `rejected` |
| flags | array of strings | e.g. `["duplicate", "over_threshold", "new_vendor", "math_mismatch"]` |
| received_channel | string | `email` (or `whatsapp` later) |
| received_at | datetime | |
| decided_by | string | who approved/rejected (for audit trail) |
| decided_at | datetime | |

### `settings` (small config table, not hardcoded — makes the demo look intentional)
| field | value example |
|---|---|
| approval_threshold_amount | 500 |
| currency_default | INR or USD |

---

## 4. Agents

### Agent 1 — **Extractor**
- **Trigger:** new document lands in the pod's document store (from email ingress).
- **Input:** the raw invoice file (PDF/image).
- **Job:** read the document, extract vendor name, invoice number, dates, amount, currency, line items. Self-report a confidence score. Write a new row to `invoices` with `status = pending_extraction`.
- **Key instruction to give it explicitly:** "If a field cannot be read with confidence, leave it null and lower `extraction_confidence` — never guess a plausible-looking value." (This single instruction is what prevents the classic silent-failure demo embarrassment.)

### Agent 2 — **Validator / Matcher**
- **Trigger:** new row in `invoices` with `status = pending_extraction`.
- **Job:** run these checks in order, writing results to `flags`:
  1. Does `vendor_id` exist in `vendors`? If not, create it and add flag `new_vendor`.
  2. Does an existing invoice from this vendor already have the same `invoice_number`? → flag `duplicate`.
  3. Do `line_items` sum to `amount` (within rounding tolerance)? If not → flag `math_mismatch`.
  4. Is `amount` greater than `settings.approval_threshold_amount`? → flag `over_threshold`.
  5. Is `extraction_confidence` below e.g. 0.7? → flag `low_confidence`.
- **Decision:** if `flags` is empty → `status = auto_filed`. Else → `status = needs_approval`.

### (Optional, if time allows) Agent 3 — **Reminder**
- **Trigger:** scheduled/daily check on `invoices` where `status = approved` and `due_date` is within 3 days.
- **Job:** draft a payment reminder note (not send anything real — just write it to a `reminders` field or log). This is a cheap way to demonstrate a second workflow without much build cost.

Keep agents to two if time is tight. Agent 3 is a "nice to have if the first two work early."

---

## 5. Workflow (the end-to-end chain)

```
Email arrives with invoice attachment
        ↓
Lemma channel ingress → document stored in Pod
        ↓
Extractor agent fires → writes invoices row (pending_extraction)
        ↓
Validator agent fires → checks vendor, dup, math, threshold, confidence
        ↓
   ┌────┴────┐
clean invoice   flagged invoice
   ↓                 ↓
status: auto_filed   status: needs_approval → appears in approval queue app
   ↓                 ↓
(done, visible      human clicks Approve/Reject/Edit
 in table view)      ↓
                 status updates, decided_by/decided_at stamped
```

---

## 6. UI (Lemma app / approval queue)

Two views are enough:
1. **Approval Queue** — list of `invoices` where `status = needs_approval`, showing vendor, amount, flags (as colored tags), and Approve/Reject buttons. Clicking a row shows the extracted fields next to the original document (side-by-side is a strong visual for judges — "here's what the agent read vs. the source").
2. **Invoice Ledger** — full table view of all invoices with filters by status. This is basically the raw table, styled — proves the "output lands as rows, not chat transcripts" design principle out loud.

Don't build more UI than this. A polished two-screen app beats a sprawling half-built dashboard.

---

## 7. Test Files to Prepare (synthetic invoices)

Build 8–10 fake invoices covering these cases. Use fictional company/vendor names — never real businesses. A simple Google Docs invoice template exported to PDF works fine for most; a couple should be photos (simulate phone-camera intake) to test robustness.

| # | Scenario | Expected system behavior |
|---|---|---|
| 1 | Clean invoice, known vendor (seed this vendor in `vendors` beforehand), amount under threshold, math correct | `auto_filed`, no flags |
| 2 | Same as #1 but amount above `approval_threshold_amount` | `needs_approval`, flag `over_threshold` |
| 3 | Exact duplicate of invoice #1 (same invoice_number, same vendor) sent again | `needs_approval`, flag `duplicate` |
| 4 | Invoice from a vendor never seen before | `needs_approval`, flag `new_vendor` |
| 5 | Invoice where line items don't sum to the stated total (deliberately wrong) | `needs_approval`, flag `math_mismatch` |
| 6 | Invoice missing the due date field entirely | low `extraction_confidence`, flag `low_confidence` |
| 7 | Blurry/low-quality photo of a printed invoice (simulate phone capture) | tests extraction robustness — should either extract correctly or self-flag low confidence, never fabricate |
| 8 | Invoice in a different currency (e.g., EUR when default is INR/USD) | extracted correctly with currency label, no false flags |
| 9 | Complex invoice with 8+ line items in a dense table layout | tests extraction doesn't drop/merge rows |
| 10 | A non-invoice PDF sent by mistake (e.g., a delivery receipt or random document) | system should NOT force it into an invoice record — this is your best "it doesn't hallucinate" demo moment |

Building these takes maybe 30–45 minutes if you template one invoice design and vary the fields. I can generate a batch of these synthetic invoice PDFs for you right now if that would save you time — just say the word and I'll produce all 10 as files.

---

## 8. Hour-by-Hour Build Plan (assume ~10–12 hour hackathon)

| Time | Task |
|---|---|
| Hr 0–1 | `lemma skills install`, create pod, confirm CLI works, design/confirm schema on paper |
| Hr 1–2 | Build tables (`vendors`, `invoices`, `settings`) with coding agent via Lemma CLI |
| Hr 2–3.5 | Build Extractor agent, test against 2–3 sample invoices manually |
| Hr 3.5–5 | Build Validator agent, test all 5 flag conditions individually |
| Hr 5–6 | Wire up email ingress channel, confirm document → table pipeline fires automatically |
| Hr 6–7.5 | Build Approval Queue UI + Invoice Ledger view |
| Hr 7.5–9 | Run all 10 test invoices through end-to-end, fix breakage |
| Hr 9–10 | Polish UI, write demo script, record screen capture |
| Hr 10–12 | Buffer / stretch goal (Reminder agent, WhatsApp ingress if time allows) |

---

## 9. Step-by-Step Prompting Script for Claude Code (or Cursor/Codex)

Do these prompts **in order**, in a fresh project folder, after running `lemma skills install` and `lemma auth login`. Check the output after each step before moving to the next — don't chain them blind.

**Prompt 1 — setup**
> "Create a new Lemma pod called `invoice-intake` with the starter template. Confirm the pod is created and show me what's in it."

**Prompt 2 — schema**
> "In this pod, create three tables: `vendors`, `invoices`, and `settings`. Use this schema: [paste the table specs from Section 3 above]. Seed `settings` with `approval_threshold_amount = 500` and `currency_default = USD`. Seed `vendors` with one test vendor named 'Meridian Office Supplies' so I can test duplicate/known-vendor logic."

**Prompt 3 — extractor agent**
> "Create an agent called `extractor` in this pod. Its job: when a new document is added to the pod's document store, read it as an invoice, extract vendor name, invoice number, invoice date, due date, amount, currency, and line items (as a JSON array), and write a new row to the `invoices` table with status `pending_extraction`. Critical instruction: if a field can't be confidently read, leave it null and set `extraction_confidence` low — never guess a plausible value. Show me the agent's instructions/prompt before finalizing so I can review it."

**Prompt 4 — test extractor manually**
> "I'm going to upload a test invoice document to the pod now. Run the extractor agent on it and show me the resulting row in the `invoices` table."
(Do this 2–3 times with different test files before moving on.)

**Prompt 5 — validator agent**
> "Create a second agent called `validator`. Trigger: new rows in `invoices` with status `pending_extraction`. It should: (1) check if the vendor exists in `vendors` by name/email match — if not, create it and add flag `new_vendor`; (2) check for an existing invoice from the same vendor with the same `invoice_number` — if found, add flag `duplicate`; (3) sum the line_items and compare to `amount` — if mismatched, add flag `math_mismatch`; (4) compare `amount` to `settings.approval_threshold_amount` — if over, add flag `over_threshold`; (5) if `extraction_confidence` is below 0.7, add flag `low_confidence`. If no flags were added, set status to `auto_filed`. If any flags exist, set status to `needs_approval`. Show me the agent logic before finalizing."

**Prompt 6 — test validator against all scenarios**
> "I'm going to run all 10 of my test invoices through the pipeline one at a time. After each one, show me the resulting `invoices` row including status and flags so I can confirm the logic is correct."
(Go through your prepared test set here — this is where you'll catch most bugs.)

**Prompt 7 — email ingress**
> "Connect Gmail as an intake channel for this pod. When an email arrives with a PDF or image attachment, save the attachment to the pod's document store and trigger the extractor agent on it automatically. Walk me through any auth/webhook steps I need to complete."

**Prompt 8 — approval queue UI**
> "Build a simple app view for this pod called 'Approval Queue' that lists all rows in `invoices` where status is `needs_approval`, showing vendor name, amount, and flags as tags. Each row should have Approve and Reject buttons. Approve should set status to `approved`, stamp `decided_by` and `decided_at`, and clear flags for display purposes (keep them in an audit log if the schema supports it). Reject should set status to `rejected`."

**Prompt 9 — ledger view**
> "Add a second view called 'Invoice Ledger' showing all invoices regardless of status, filterable by status, sorted by received date descending."

**Prompt 10 — polish/demo prep**
> "Walk through the full pipeline with me end to end using [pick your cleanest + most dramatic test invoice, e.g. #3 duplicate and #10 non-invoice] so I can screen-record a demo. Point out anywhere the UI or agent output looks rough so I can clean it up before recording."

---

## 10. Demo Script (what to show judges, in order)

1. **State the problem in one sentence:** "Small businesses get invoices scattered across email and WhatsApp with no one checking for duplicates or errors before paying."
2. **Show the clean path:** send/upload a normal invoice → it auto-files, appears in the ledger, no human touch.
3. **Show the catch:** send the duplicate invoice → it lands in the approval queue with the `duplicate` flag visible, not silently paid twice.
4. **Show the hallucination-resistance moment:** send the non-invoice document (#10) → show it does NOT get force-fit into a fake invoice record — this is your strongest technical credibility beat.
5. **Approve one, reject one** in the queue UI, show the ledger updating live.
6. **Close on positioning:** "Built entirely on Lemma's pod model — the agents write rows, not chat replies, and every decision has an owner and a timestamp."

---

## 11. If you're running out of time — cut list, in order

1. Drop the Reminder agent (Agent 3) first.
2. Drop the Invoice Ledger view — keep only the Approval Queue.
3. Drop currency handling — assume single currency.
4. Drop email ingress automation — manually upload documents to the pod for the demo instead of wiring live Gmail webhooks (still counts as using Lemma's document store + agents, just skip the channel-integration step).
5. Never cut: the duplicate-detection flag and the non-invoice rejection test. Those are your two strongest demo moments and cost almost nothing to keep.
