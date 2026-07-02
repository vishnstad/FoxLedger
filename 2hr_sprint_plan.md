# Vendor Invoice Intake Pod — 2-Hour Sprint Plan

You have ~2 hours, hard deadline. This supersedes the full plan — everything below is the minimum that still tells a complete, honest story. Don't improvise additions. Don't go back to the fuller plan for "just one more feature."

---

## CUT LIST — applied now, not negotiable

- ❌ Email/WhatsApp ingress — you'll paste invoice text directly into the agent as input. This is a legitimate hackathon move: it proves the extraction/validation logic works, and you narrate "channel ingress uses Lemma's native Gmail/WhatsApp support — not wired up live today, but the pipeline downstream is channel-agnostic."
- ❌ PDF-designed test invoices — use plain text files instead (see Section 4). An LLM extracting from clean text vs. a clean PDF is not a meaningfully different test of your logic, and PDF design costs you 30+ minutes you don't have.
- ❌ Invoice Ledger view — one FORM-based approval screen only.
- ❌ Reminder agent — cut entirely.
- ❌ Payment-details/GSTIN fraud checks — cut entirely. If asked in Q&A, say "scoped out for time — the schema is designed to extend to this."
- ❌ Polish pass — you're recording whatever state you're in at the 1:55 mark.

**Never cut:** the duplicate-detection test and the non-invoice-rejection test. These are your two strongest demo moments and cost nothing extra.

---

## MINUTE-BY-MINUTE SCHEDULE

| Time | Task | Model |
|---|---|---|
| 0:00–0:15 | Delete starter scaffold, create real tables, seed data | Gemini 3.1 Pro (High) |
| 0:15–0:40 | Build extractor agent + 1 quick sanity test | Claude Opus 4.6 (Thinking) |
| 0:40–1:05 | Build validator agent | Claude Sonnet 4.6 (Thinking) |
| 1:05–1:20 | Build approval FORM workflow + simple table view | Gemini 3.1 Pro (High) |
| 1:20–1:45 | Run all 4 test invoices end to end, fix breakage | Claude Sonnet 4.6 (Thinking), escalate to Opus only if truly stuck |
| 1:45–1:55 | Screen-record the demo | — |
| 1:55–2:00 | Buffer / submit | — |

**Rule:** if any single step is taking more than its allotted time +5 minutes, stop, take the simplest version that runs, and move on. A working simple version beats a broken ambitious one.

---

## CONTEXT — paste this first, only if this is a new Antigravity session

> "Read the files in `.claude/skills/lemma-builder`, `.claude/skills/lemma-user`, and `.claude/skills/lemma-widget` in this project folder and use them as your reference for the Lemma CLI/SDK. Confirm you understand the pod/table/agent/workflow model, then proceed."

Model: **Gemini 3.5 Flash (Medium)**. Skip this entirely if your current session already has this context (you already confirmed this earlier — reuse the same session if possible).

---

## PROMPT 1 — Cleanup + schema (0:00–0:15)
**Model: Gemini 3.1 Pro (High)**

> "In the invoice-intake pod: delete the starter `items` table and `hello` agent. Create three tables, all with RLS set to false (shared, not per-user):
>
> `vendors`: id, name, email, first_seen_date, total_invoices_received (default 0), status (default 'active')
>
> `invoices`: id, vendor_id, invoice_number, invoice_date, due_date, amount, currency, line_items (json), extraction_confidence, status (default 'pending_extraction'), flags (json array, default empty), received_at, decided_by, decided_at
>
> `settings`: approval_threshold_amount, currency_default
>
> Seed `settings` with approval_threshold_amount=500, currency_default=USD. Seed `vendors` with one row: name 'Meridian Office Supplies', email 'billing@meridianoffice.test', first_seen_date today, status 'active'.
>
> Show me pod.json and confirm RLS is false on all three tables before continuing."

**Check before moving on:** RLS is false on all three. If it's true, say so explicitly and ask it to fix — this is the one silent-failure trap you already know about.

---

## PROMPT 2 — Extractor agent (0:15–0:40)
**Model: Claude Opus 4.6 (Thinking)** — your highest-stakes prompt, don't rush it

> "Create an agent called `extractor` in this pod. Grant it explicit read/write permission on the `invoices` table and read/write on `vendors` (via permissions.grants). For now this agent is manually invoked — I'll paste invoice text directly as input, no live channel ingress in this build.
>
> Job: given raw invoice text, extract vendor name, invoice number, invoice date, due date, amount, currency, and line_items (JSON array of {description, qty, unit_price, total}). Match the vendor by name against the `vendors` table; if not found, create a new vendor row. Write a new row to `invoices` with status `pending_extraction`.
>
> Critical rule: if a field can't be confidently read, leave it null and set a lower `extraction_confidence` — never fabricate a plausible-looking value.
>
> Second critical rule: if the input text is not actually an invoice (e.g. a delivery note, a thank-you note, random text), do NOT create an invoice row at all — instead report back clearly that no invoice was detected.
>
> Show me the full agent instructions before finalizing."

**Then immediately test once** (paste Test File 1 from Section below) to confirm it runs before moving to the validator. Don't skip this — catching an extractor bug now is 5 minutes; catching it during the full test run later is 20.

---

## PROMPT 3 — Validator agent (0:40–1:05)
**Model: Claude Sonnet 4.6 (Thinking)**

> "Create a second agent called `validator` in this pod. Grant it read/write on `invoices`, read on `vendors`, and read on `settings`. Trigger: fires when a new `invoices` row is written with status `pending_extraction`.
>
> Logic, in order:
> 1. If the vendor is new (was just created by the extractor), add flag `new_vendor`.
> 2. If an existing invoice from the same vendor already has the same `invoice_number`, add flag `duplicate`.
> 3. If `line_items` don't sum to `amount` within reasonable rounding tolerance, add flag `math_mismatch`.
> 4. If `amount` exceeds `settings.approval_threshold_amount`, add flag `over_threshold`.
> 5. If `extraction_confidence` is below 0.7, add flag `low_confidence`.
>
> If no flags were added, set status to `auto_filed`. If any flags exist, set status to `needs_approval`.
>
> Show me the agent logic before finalizing."

---

## PROMPT 4 — Approval workflow (1:05–1:20)
**Model: Gemini 3.1 Pro (High)**

> "Create a workflow in this pod that triggers on `invoices` rows with status `needs_approval`, and presents a FORM node checkpoint showing vendor name, amount, and flags, with Approve/Reject actions. Approve sets status to `approved` and stamps `decided_by`/`decided_at`. Reject sets status to `rejected`. Also give me a simple table view listing all `invoices` rows with status and flags visible, so I can see everything at a glance without opening each record."

---

## PROMPT 5 — Full test run (1:20–1:45)
**Model: Claude Sonnet 4.6 (Thinking)**

> "I'm going to paste four test invoices one at a time. After each one, show me the resulting `invoices` row — status and flags — and tell me whether the FORM checkpoint appeared correctly for the flagged ones."

Then paste Test 2, 3, 4 one at a time (Test 1 was already used in Prompt 2's sanity check — no need to repeat unless it produced a row you want to reuse for the duplicate test).

**If something's broken and you can't tell why → switch to Claude Opus 4.6 (Thinking)** for that one debugging turn only, then switch back.

---

## TEST INVOICES — plain text, paste directly, no file prep needed

**Test 1 — clean invoice (expect: auto_filed, no flags)**
```
INVOICE
Vendor: Meridian Office Supplies
Invoice Number: INV-1001
Invoice Date: 2026-06-28
Due Date: 2026-07-12
Line Items:
- Printer paper (10 reams) - Qty 10 - Unit ₹25 - Total ₹250
- Ink cartridges - Qty 2 - Unit ₹25 - Total ₹50
Total Amount: ₹300
Currency: USD
```
*(Use USD or your settings currency label consistently — the amount format doesn't need to match a real currency symbol, just be consistent so math checks work.)*

**Test 2 — exact duplicate of Test 1 (expect: needs_approval, flag duplicate)**
Paste the identical text from Test 1 again, unchanged.

**Test 3 — new vendor (expect: needs_approval, flag new_vendor)**
```
INVOICE
Vendor: Skyline Print Co
Invoice Number: INV-500
Invoice Date: 2026-06-29
Due Date: 2026-07-15
Line Items:
- Business cards (500 units) - Qty 1 - Unit ₹200 - Total ₹200
Total Amount: ₹200
Currency: USD
```

**Test 4 — not an invoice at all (expect: extractor reports no invoice detected, no row created)**
```
Thanks so much for the meeting today! Just following up to confirm
we're on for next Tuesday at 3pm. Let me know if you need anything
else in the meantime.

Best,
Priya
```

If time allows a 5th test, add one with amount 700+ from Meridian (known vendor) to show `over_threshold` triggering independently of `new_vendor` — but only if Prompt 5 finishes early. Don't force it.

---

## DEMO RECORDING (1:45–1:55)

Say this out loud while clicking through, in this order:
1. "Small businesses get invoices scattered across channels with no one checking for duplicates or fraud before paying."
2. Paste Test 1 → show it lands as `auto_filed`, no human touch needed.
3. Paste Test 2 (the duplicate) → show it lands in the approval queue with the `duplicate` flag visible — "caught before it got paid twice."
4. Paste Test 4 (the non-invoice) → show the extractor correctly refuses to fabricate a fake record — "it doesn't hallucinate structure onto content that isn't there."
5. Click Approve on one flagged item in the FORM checkpoint, show the table updating live.
6. Close: "Built on Lemma's pod model — agents write rows with an owner and a timestamp, not chat replies."

Don't re-record for polish. One clean take of the real thing beats a scripted-looking multi-take version.

---

## IF SOMETHING BREAKS AND YOU'RE LOW ON TIME

1. First cut: the table view (Prompt 4's second half) — the FORM checkpoint alone is enough to demo.
2. Second cut: Test 3 (new vendor) — keep only Tests 1, 2, 4.
3. Never cut: Tests 1, 2, and 4, and the extractor's "never fabricate" rule actually working. If only one thing in this entire plan works perfectly, make it that.
