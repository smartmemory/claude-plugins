# SmartMemory GTM kit

Four helpers for working prospects in Ensemble, the team's record (it replaced the SmartMemory CRM on 2026-12-07): research a prospect, draft a message, log what you sent or what they replied, and see your pipeline. It also teaches Claude how the team does outreach, so you do not have to explain it each time.

Pick the setup that matches how you use Claude.

## A. Claude Code

1. Add the SmartMemory plugin catalog (one time): `claude plugin marketplace add smartmemory/claude-plugins`
2. Install: `claude plugin install smartmemory-gtm@smartmemory`
3. Connect the connector (section C below).

You then have four commands: `/smartmemory-gtm:research-prospect`, `/smartmemory-gtm:draft-message`, `/smartmemory-gtm:log-touch`, `/smartmemory-gtm:my-pipeline`.

## B. Claude app or claude.ai (web)

1. Get the skill zip from your SmartMemory contact, or zip the folder `skills/smartmemory-gtm` yourself so that the zip contains the folder `smartmemory-gtm` with `SKILL.md` inside.
2. In Claude, open Settings, then Capabilities (or Skills), and upload the zip. Turn the skill on.
3. Add the SmartMemory CRM connector (section C below).
4. In a chat, just say what you want, for example "research this prospect: <link>", "draft a message for Jane", "log that I sent Jane the DM today", or "show my pipeline".

## C. Connect under your own login

This matters: every call acts as the person who is signed in, and records and notes are credited to them. The connector is still called "SmartMemory CRM" and keeps its address, but it now reads and writes Ensemble (https://ensemble.smartmemory.ai). The old CRM address forwards to Ensemble.

1. Ask your SmartMemory contact to add you to Ensemble and to the connector's member list.
2. Claude Code: add the connector with `claude mcp add --transport http smartmemory-crm https://mcp.smartmemory.ai/crm/mcp`, then run `/mcp`, choose it, and sign in with your own SmartMemory account when the browser opens.
   Claude app or web: open Settings, then Connectors, add a custom connector with the URL `https://mcp.smartmemory.ai/crm/mcp`, and sign in with your own SmartMemory account.
3. Check it works: ask Claude "list my prospects". If it says it cannot see the records, or answers "forbidden", the connector is not signed in yet or you are not on its member list.

Without being on the member list the connector will not let you in, and you will see no data.

## Good to know

- Claude never sends, posts or schedules anything, Buffer posts on Ensemble's boards included. You send your own messages, each with your own yes. Public forum replies are drafted for your team lead to post.
- Before changing a message or a reply in Ensemble by hand, add the old one as a note first, then update the field.
- Notes added through Claude are visible to the whole team. For a private note, or to change who sees a contact, use Ensemble itself.
- Claude never writes to a record another member keeps private. If one blocks you, ask your team lead.
- Follow-ups due show in Ensemble's Outreach list "Nudges". Ensemble does not make nudge tasks.
- Keep contact details in Ensemble only. Do not paste them into chats.
- The process is a draft and may change.

## Changes

- 2.1.0 (2026-12-07): points at Ensemble, which replaced the SmartMemory CRM. New: the owner field on create, sharing levels, Ensemble's Nudges list, and the rule that nothing is sent without your yes.
- 2.0.1: first release.
