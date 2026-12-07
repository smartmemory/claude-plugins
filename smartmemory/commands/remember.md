---
description: Save something to your SmartMemory. A decision is recorded as a decision.
argument-hint: <what to remember>
---

Remember this for the user in SmartMemory, following the smartmemory skill: $ARGUMENTS

- If nothing was given after the command, ask in one line what to remember. Do not save a summary of the conversation unless the user asks for that.
- If it states or changes a decision, use the decision steps (`decision_search`, then `decision_create` or `decision_supersede`). Otherwise one `memory_save`.
- If it contains a password, key or token, do not save it. Offer to save where it is kept instead.
- Reply in one line: what was saved, as a decision or a memory, and its status.
