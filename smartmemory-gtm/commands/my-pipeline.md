---
description: Show your prospects by status, follow-ups due, and what is waiting on the team lead
argument-hint: [member name]
---

Use the smartmemory-gtm skill and the SmartMemory CRM connector tools (they read Ensemble). Optional member: $ARGUMENTS

1. Determine the member (the argument, else the user, asking once if unclear) and get their member id with `members_list`. Read their people with `list_by_owner`.
2. Mirror Ensemble's Outreach lists (Replies, Drafts, Nudges, Calls). Report counts per `outreachStatus` in a small table.
3. List: follow-ups due (`list_due` with `owner` set to the member id: `nextStepDue` today or earlier, not REPLIED or SKIPPED), DRAFT_READY items (flag Reddit and forum ones as waiting on the team lead to post), and the QUEUE items that still need a draft.
4. For each listed person show name, status, `nextStep`, `nextStepDue`, and the channel (list rows leave the channel out, so open a person with `person_get` only when the channel matters). Never show contact data.
5. End with the one or two most useful next actions.
6. Read only. Change nothing.
