---
description: Ask what SmartMemory knows. With no question, load what is relevant to this project and your last session.
argument-hint: [question]
---

Answer from the user's SmartMemory, following the smartmemory skill: $ARGUMENTS

- No question given: call `memory_recall_pack` with `budget_tokens` 1500 and the current folder's name as `query`, then give a short summary: the latest session summary first, then preferences and current decisions that apply here.
- A question about what was decided or which rule applies: `decision_search` first, then `decision_provenance` for what it replaced and why.
- Any other question: `memory_ask` with the question.
- Say plainly when nothing relevant is saved. Never guess.
