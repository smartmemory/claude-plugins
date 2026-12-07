---
name: smartmemory-gtm
description: How SmartMemory works prospects in Ensemble, the team's record (it replaced the SmartMemory CRM on 2026-12-07). Use when researching a prospect, drafting or logging outreach, checking a pipeline or follow-ups, or when anyone asks how SmartMemory outreach works (routes, message variants, who owns a prospect, who can see a record, what to say about missing features). Requires the "SmartMemory CRM" connector, signed in under your own SmartMemory account.
---

# SmartMemory go-to-market process

Ensemble (https://ensemble.smartmemory.ai) is the single record. The old CRM address now forwards there. Use the "SmartMemory CRM" connector tools to read and write it: the connector keeps its name and address, and every call now goes to Ensemble acting as YOU, the person signed in to the connector. If the tools are missing, or they answer "forbidden", stop and tell the user to add or sign in to the connector (see the README).

Credit every record to its member:
- When you create a person, set `ownerId` to the user's member id (get it with `members_list`).
- Start every note you add with the user's name, for example "Added by <name>".
- TODO(ENSEMBLE-WRITES-AS-MEMBER-1): records written through the connector do not yet show their member as creator in Ensemble. Until that ships, the owner field and the name in the note are the record of who did it.

Status: this process is a draft. Ownership and lanes are set by the team lead, stages may change.

## Ownership
- Whoever first contacts a prospect owns them. Their member id goes in the person's `ownerId` and the company's `accountOwnerId`, and their name on the person's notes.
- Lanes: each teammate has a lane value. Read the options on the `lane` field. In general one lane covers the general market and social (individual developers, small teams, X, GitHub, communities), one covers enterprise (companies buying for a team or org), and one is for prospects the team lead handles personally.
- Before contacting anyone, search Ensemble. If the person or their company already has an owner or a lane that is not yours, hand it to that person instead of contacting.

## Person fields (use exactly these, never invent others)
- `outreachStatus`: QUEUE, DRAFT_READY, SENT, REPLIED, PARKED, SKIPPED
- `lane`: one of the lane options defined on the field (the owner of the prospect)
- `ownerId`: the owner's member id (from `members_list`)
- `channel`: EMAIL, X_DM, REDDIT, OTHER
- Text: `route`, `variant`, `theirWords`, `foundOn`, `messageText`, `response`, `nextStep`, `statusReason`, `subreddit`
- Links (bare https URL only): `sourceLink`, `trackingLink`
- Dates (YYYY-MM-DD): `dateSent`, `nextStepDue`

Fields hold the latest state. The history lives in dated notes on the person.

## Who can see a record
Ensemble records carry a sharing level: Team (everyone on the team, the default), Private (its keeper and admins), or Shared with named members.
- Notes added through the connector are always Team. If the user wants a private note, they write it in Ensemble themselves.
- The connector cannot change who sees a contact. That is set in Ensemble by its keeper.
- A record kept private by someone else answers "not found", and adding it again is refused with "someone on your team already has this contact and keeps it private". Then stop and tell the user to ask the team lead. Never make a lookalike duplicate or look for another way in.
- Never write to another member's private records, and never repeat what a private record says to anyone it is not shared with.

## Workflow
1. Find. A person describes the pain in their own words (X, dev.to, Reddit, developer forums). Record `theirWords` (verbatim quote), `foundOn` (source and date), `sourceLink`. Status QUEUE.
2. Qualify. SKIPPED with a `statusReason` for: competitor builders, consultants selling services, template engagement threads, product launches, Hacker News. PARKED with a reason for real but closed inbox, thin signal, or a tutorial author (for example "DM if their inbox opens").
3. Route. Published email: EMAIL. X inbox open: X_DM. X inbox closed: a public X reply with no link, and a DM only if they reply or like. Reddit and forums: the teammate drafts, the team lead posts (REDDIT, DRAFT_READY). Forums need an account. Respect each subreddit's rules (usually no links, one disclosure clause), and record the `subreddit`.
4. Draft. Quote their words, name the gap their own fix leaves (usually stale or superseded decisions), one line on SmartMemory, and "we're early".
   - Variant A: offer a 15 minute screen share, or "poke at it and tell me what breaks". For teams and senior people.
   - Variant B: a 6 minute walkthrough link, "no call needed". For indie and small accounts.
   - Every DM link carries a per-person tracking code (`?r=` code), stored in `trackingLink`.
   - Booking link, when a call is offered: use the one your team lead gives you.
5. Send. The user sends it. Then status SENT, `dateSent` = the day sent, `nextStep` "one nudge" and `nextStepDue` = `dateSent` + 7 days.
6. Follow up. One nudge if quiet after a week (low priority for tiny accounts). Ensemble does not create a nudge task: a SENT person whose `nextStepDue` has come shows in Ensemble's Outreach list "Nudges". Older "Nudge <name>" tasks left from the CRM are on hold for the team lead: leave them alone.
7. Reply. Status REPLIED, store the reply in `response`, set `nextStep` and `nextStepDue`. Product feedback and feature asks go on the Ensemble wishlist (the user adds them there, the connector has no wishlist tool) or to the team lead.

## Outreach rules
- Nothing goes to anyone outside the team without the member's own yes, given for that message. You never send, post, schedule or approve a send yourself, and that includes Buffer posts on Ensemble's workflow boards. You draft and record, the member sends.
- Email only to an address the person publishes. X DM only where the inbox is open. Public X reply where it is closed.
- Reddit and forum replies are drafted for the team lead, who sends them. Do not post them yourself.
- No Hacker News outreach yet.
- Never say "no" to a prospect about a missing feature. Say "coming soon" and ask for the detail so it goes on the wishlist with their name.
- Every touch is logged by the person who made it. After the first contact, every person has a next step and a due date.
- First message approval: none required by default. Offering a draft to the team lead for review is optional, never a gate.

## History rule (also for hand edits in Ensemble)
Before you change `messageText` or `response`, make sure the current value already sits in a dated note on the person. If it does not, add that note first, then update the field. Never overwrite the only copy of a message or reply.

## Privacy
Never paste a prospect's email address, phone or other contact data into chat or into files. Keep it in Ensemble only.

## Screens in Ensemble
Outreach (Replies, Drafts, Nudges, Calls), People, Companies, the workflow boards, and the wishlist.

## Tool notes
- Find first: `person_find`, `person_find_by_email`, `company_find`. List rows leave out lane, channel and status reason, so open the person with `person_get` to see them.
- Your pipeline: `list_by_owner` with your member id, `list_due` with `owner` set to it, `list_by_status`.
- `person_create` needs `lane` and `ownerId`, and refuses a duplicate name, link or email, naming the existing record.
- There are no bulk tools. Links are set with `person_create` or `person_update` as a bare https URL.
- An edit is refused when the record changed since it was read. Read it again, check, and retry once.
- Archiving a person or company is for admins only. Do not try it for anyone else.
- After every write, read the record back and check it.
