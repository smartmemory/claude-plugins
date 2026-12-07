---
description: Delete something from your SmartMemory, after showing you exactly what will go.
argument-hint: <what to forget>
---

The user wants SmartMemory to forget: $ARGUMENTS

1. Find it with `memory_search` (a short query from the request).
2. Show the matching item or items, each with its text and id. If more than one could be meant, ask which.
3. Call `memory_delete` with the `item_id` only after the user says yes, then confirm in one line. The request itself is not a yes. An explicit confirmation already given in the request ("yes, delete it", "no need to ask") counts when exactly one item matches.
4. If it is a decision, it is not deleted: offer to replace it with `decision_supersede`, or point the user to the SmartMemory app.
5. If nothing matches, say so. Delete nothing on a guess.
