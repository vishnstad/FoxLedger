That's the runtime flow. Underneath it, three Lemma tables (`vendors`, `invoices`, `settings`) hold the state every box above reads from and writes to — the agents don't talk to each other directly, they talk through the tables, which is the core Lemma design pattern.

## Model assignment per build task

Given your quota screenshot — Gemini partly used, Claude/GPT fresh — here's how I'd split the work:

| Task | Model | Why |
|---|---|---|
| Pod + table creation (mechanical CLI scaffolding) | **Gemini 3.5 Flash (Medium)** | Low-reasoning, repetitive setup work. Don't spend premium quota here. |
| Schema design decisions (field types, flag enums) | **Gemini 3.1 Pro (High)** | Needs some judgment but not deep reasoning — a good mid-tier spend. |
| Extractor agent instructions | **Claude Opus 4.6 (Thinking)** | This is your highest-stakes prompt — the "never guess a plausible value" instruction has to be airtight, since it's your core hallucination-resistance demo moment. Worth the best model you have. |
| Validator agent logic (5 conditional flag rules) | **Claude Sonnet 4.6 (Thinking)** | Structured conditional logic with real correctness requirements, but less open-ended than the extractor's judgment calls — Sonnet is the right cost/quality balance. |
| Email ingress wiring | **Gemini 3.5 Flash (Medium)**, escalate to **3.1 Pro (High)** if it stalls | Config-heavy, not reasoning-heavy — try cheap first. |
| Approval Queue + Ledger UI | **Gemini 3.1 Pro (High)** | Frontend generation is a good place to diversify off Claude quota; only fall back to Sonnet if the UI output looks rough. |
| End-to-end test debugging | **Claude Sonnet 4.6 (Thinking)** for routine fixes, **Claude Opus 4.6 (Thinking)** if something's genuinely broken and you can't tell why | Save Opus for the moments where you're actually stuck, not routine iteration. |
| Demo script / polish copy | **GPT-OSS 120B (Medium)** | Cheap, fine for prose, keeps it off both quota pools entirely. |

**General rule for the day:** anything that's "type the obvious next command" → Gemini Flash. Anything that's "write the instruction that determines whether this system hallucinates or not" → Claude, Opus specifically for the extractor since that's your single highest-leverage prompt in the whole build. Since GPT-OSS shares a pool with Claude per your screenshot, route pure writing tasks there instead of eating into Claude's budget with them.