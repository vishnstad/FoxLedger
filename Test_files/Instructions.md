All 9 files are ready. A few notes on how to use them:

- **Drop them into `invoice-intake/files/inbox/` one at a time**, not all at once — check the resulting `invoices` row after each before adding the next, so if something's wrong you know exactly which file caused it.
- **`payment_changed_invoice.txt` and `invalid_gstin_invoice.txt`** only make sense if you've built Phase 1 (`payment_details` field) and Phase 2 (`gstin` field) respectively. Skip them until those fields exist — dropping them in early will just extract with those fields null, which isn't a real test.
- **`clean_invoice.txt` needs to go in before `duplicate_invoice.txt`** — the duplicate check only fires if INV-2001 already exists in the table.
- **`math_mismatch_invoice.txt`** has line items summing to 170 against a stated total of 240 — I deliberately didn't flag this in the file itself, so it's a genuine blind test of your validator's math check rather than something the extractor could just read off.
- **`low_confidence_invoice.txt`** is intentionally garbled with unclear fields — this tests whether your extractor correctly lowers its confidence score rather than guessing plausible values to fill the gaps. Worth watching closely, since this is the exact failure mode ("invents placeholder identifiers") the whole design is meant to prevent.

Expected outcomes reference:

| File | Expected status | Expected flag(s) |
|---|---|---|
| clean_invoice.txt | auto_filed | none |
| duplicate_invoice.txt | needs_approval | duplicate |
| new_vendor_invoice.txt | needs_approval | new_vendor |
| math_mismatch_invoice.txt | needs_approval | math_mismatch |
| over_threshold_invoice.txt | needs_approval | over_threshold |
| low_confidence_invoice.txt | needs_approval | low_confidence |
| payment_changed_invoice.txt | needs_approval | payment_details_changed (high severity) |
| invalid_gstin_invoice.txt | needs_approval | gstin_invalid |
| non_invoice.txt | no row created | — |