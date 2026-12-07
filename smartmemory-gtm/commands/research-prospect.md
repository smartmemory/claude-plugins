---
description: Add a researched prospect to Ensemble as QUEUE or DRAFT_READY
argument-hint: <name or profile link> [notes]
---

Use the smartmemory-gtm skill and the SmartMemory CRM connector tools (they read and write Ensemble). Input: $ARGUMENTS

1. Search Ensemble for this person and their company first (`person_find`, `person_find_by_email` if a published address is known, `company_find`). If they exist with another owner or lane, stop and say who owns them. If they exist under you, offer `draft-message` instead of creating a duplicate. If a create is refused because someone keeps the contact private, stop and tell the user to ask the team lead.
2. Collect from the user (ask only for what is missing): their words (verbatim quote of the pain), where found and when (`foundOn`), the source link, the channel (EMAIL, X_DM, REDDIT, OTHER) and `route`, and `subreddit` if Reddit. Apply the qualify rules: if they should be SKIPPED or PARKED, set that status with a `statusReason`.
3. Create the person with `lane` set to the user's lane (ask if unknown), `ownerId` set to the user's member id (from `members_list`), `outreachStatus` QUEUE (or DRAFT_READY if the user already has `messageText`), `theirWords`, `foundOn`, `sourceLink`, `route`, `channel`. Set links at create time.
4. Add a dated note on the person saying who researched them (the user's name) and why.
5. Read the record back and confirm in a line. Do not print contact data.
