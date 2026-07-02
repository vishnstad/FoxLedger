# Vendor Invoice Intake Pod — Master Build Plan (Standout Version)

**Design principle:** phases are ordered by score-per-hour, not by build convenience. Stop after any phase and you have a complete, demoable product — nothing left half-wired. This ordering itself is worth saying out loud to judges: it shows you scoped deliberately under time pressure rather than building broad and shallow.

---

## Phase 0 — Core loop (foundation, non-negotiable)

This is what you already have prompts for. Summary:
- Tables: `vendors`, `invoices`, `settings` — RLS false on all three
- `extractor` agent: reads invoice text/document, writes structured `invoices` row, never fabricates missing fields, correctly refuses non-invoice documents
- `validator` agent: flags `new_vendor`, `duplicate`, `math_mismatch`, `over_threshold`, `low_confidence`; routes to `auto_filed` or `needs_approval`
- Approval workflow: FORM node checkpoint, Approve/Reject actions, stamps `decided_by`/`decided_at`

Use the exact Prompts 1–5 from your 2-hour sprint plan file for this phase, same models (Gemini 3.1 Pro High for schema/workflow, Claude Opus 4.6 Thinking for the extractor, Claude Sonnet 4.6 Thinking for validator and testing). Don't re-derive these — they're already correct.

**Checkpoint after Phase 0:** you can demo capture → structured extraction → anomaly detection → human approval, end to end. This alone is a complete, coherent product.

---

## Phase 1 — Real fraud detection: payment-details-changed (highest score-per-hour)

This is your single best differentiator. Almost every hackathon AP-automation project does duplicate/math checks. Almost none catch the actual dominant real-world fraud pattern: **vendor impersonation via changed bank details** — a known vendor's email gets spoofed or compromised, an invoice looks completely normal, except the payment details quietly changed.

**Schema change — Prompt 1a:**
**Model: Gemini 3.1 Pro (High)**
> "Add a `payment_details` field (string — bank account last 4 digits or UPI ID) to both the `vendors` and `invoices` tables in this pod. Backfill the seeded Meridian Office Supplies vendor row with payment_details 'XXXX-4471'."

**Extractor update — Prompt 1b:**
**Model: Claude Opus 4.6 (Thinking)**
> "Update the `extractor` agent's instructions: also extract `payment_details` (bank account or UPI reference) from the invoice text if present, and write it to the new invoices row. Same rule applies — if not confidently present, leave null, don't guess."

**Validator update — Prompt 1c:**
**Model: Claude Sonnet 4.6 (Thinking)**
> "Update the `validator` agent: add a new check, run first before all others — if this invoice is from a known (non-new) vendor AND its `payment_details` differs from that vendor's stored `payment_details` AND both are non-null, add flag `payment_details_changed`. This flag should force status to `needs_approval` regardless of any other checks, and should be visually distinguished as high-severity in the FORM checkpoint (e.g. prefix with '⚠ HIGH RISK: ')."

**New test case:**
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
Run this after Meridian's payment details are seeded as XXXX-4471 — expect `payment_details_changed` flagged even though everything else about the invoice looks completely normal. **This is your strongest demo beat.** Lead your Q&A answer to "what makes this different from a chatbot" with this test.

---

## Phase 2 — Legitimacy verification: GSTIN check (external tool-use + India PMF)

This demonstrates your agent actually calling a real external verification service, not just reasoning over documents you already have — a genuine "meaningful SDK/tool utilization" beat, and ties your product to a concrete Indian small-business compliance need.

**Setup (do this yourself, not via the agent):** sign up for a free-tier key at gstincheck.co.in (20 free lookups) or appyflow.in (50 free lookups). Takes 2 minutes.

**Schema + agent — Prompt 2a:**
**Model: Gemini 3.1 Pro (High)**
> "Add a `gstin` field to `vendors` and `invoices`. Create a third agent called `compliance_checker`, granted read on `invoices` and read/write on `vendors`. Trigger: fires after the validator agent runs, only on invoices where a `gstin` value was extracted and the vendor's GSTIN hasn't been verified yet. It should call [gstincheck.co.in or appyflow.in]'s GSTIN verification API with the extracted GSTIN, and if the response shows the registration as inactive/cancelled/not found, add flag `gstin_invalid` to the invoice and force `needs_approval`. Store the verification result on the vendor row so repeat invoices from the same vendor don't re-call the API unnecessarily."

**New test case:** an invoice using a genuinely invalid/malformed GSTIN string — expect `gstin_invalid` flagged, giving you a live external-API-call demo moment.

**Checkpoint after Phase 2:** you now have three collaborating agents (extractor, validator, compliance_checker) plus one real external integration — a meaningfully deeper "agent collaboration" story than most entries will have.

---

## Phase 3 — Second workflow type: scheduled reminder agent

Everything so far is event-triggered (a new document, a new row). Adding one *schedule*-triggered workflow shows you're using more of Lemma's automation surface, not just one pattern repeated three times.

**Prompt 3:**
**Model: Gemini 3.1 Pro (High)** for the schedule wiring, **Claude Sonnet 4.6 (Thinking)** for the agent's drafting logic
> "Create a fourth agent called `reminder`, granted read on `invoices`. Set up a daily schedule trigger. Its job: find all `invoices` rows with status `approved` and `due_date` within the next 3 days, and draft a short payment reminder note for each (write it to a new `reminder_note` field on the invoice — don't actually send anything). Show me the schedule configuration and one example drafted note."

**Checkpoint after Phase 3:** you can now say "four agents, two trigger types (event-driven and scheduled), one external API call, one human checkpoint" — that's a genuinely rich Lemma-utilization story for the 15% criterion.

---

## Phase 4 — Live channel ingress (only if everything above is solid)

Only attempt this once Phases 0–3 are working and tested. A broken live-email demo is worse than a working manual-paste demo.

**Prompt 4:**
**Model: Gemini 3.5 Flash (Medium)**, escalate to 3.1 Pro (High) if it stalls
> "Connect Gmail as an intake channel for this pod using the test Gmail account. When an email arrives with a PDF or image attachment, save it to the pod's document store and trigger the extractor agent on it automatically. Walk me through any auth/webhook steps."

Test by actually sending one of your test invoices as a real email attachment from another account. If this works, it's your single best opening demo beat — "watch this: I just emailed an invoice, and thirty seconds later it's already validated." If it's flaky under time pressure, fall back to manual paste and don't apologize for it — most judges won't penalize a clearly-labeled manual-trigger fallback if everything downstream works flawlessly.

---

## Phase 5 — Ledger view + audit trail display

**Prompt 5:**
**Model: Gemini 3.5 Flash (High)**
> "Add a table view called 'Invoice Ledger' showing all invoices with status, flags, vendor, amount, and — for approved/rejected ones — decided_by and decided_at, filterable by status. This is the audit trail view."

Narrate this as: "every decision has an owner and a timestamp — this isn't a black box."

---

## Demo Script (updated for the full build)

1. **Problem, one sentence:** "Small businesses get invoices scattered across channels with no dedicated AP team to catch errors or fraud before paying."
2. **Live email → auto-filed** (Phase 4, or manual paste fallback): clean invoice sails through untouched.
3. **The fraud catch** (Phase 1): same known vendor, changed bank details — flagged high-risk, *not* auto-approved despite looking completely normal. Say explicitly: "this is the actual pattern behind most real invoice fraud — not fake companies, compromised familiar ones."
4. **The legitimacy check** (Phase 2): show a live external GSTIN API call catching an invalid registration.
5. **The hallucination-resistance moment** (Phase 0): non-invoice document correctly rejected, not force-fit into a fake record.
6. **Approve one, reject one** in the FORM checkpoint, ledger updates live with the audit trail visible.
7. **Close:** "Four agents, two trigger types, one external verification call, every decision owned and timestamped — built entirely on Lemma's pod primitives, not a wrapper around a chatbot."

---

## If time runs out — this build order already handles it

Because phases are score-ordered and each ends in a complete state, your cut strategy is simply: **stop wherever you are.** No separate cut-list needed. Phase 0 alone is a real product. Phase 0+1 is a standout one. Everything past that is bonus differentiation, not required scaffolding.
