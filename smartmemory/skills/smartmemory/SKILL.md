---
name: smartmemory
description: How to use the user's SmartMemory long-term memory in Claude Code. Use when the user states a preference, fact or plan worth keeping, states or changes a decision ("we decided", "we're going with", "we're switching to"), asks what was decided or what you remember, asks where they left off, asks you to remember or forget something, or asks which SmartMemory account is connected.
---

# SmartMemory in Claude Code

SmartMemory is the user's own long-term memory. It is reached through the `smartmemory` connection (its tools are named `memory_*`, `decision_*`, `whoami` and so on). The connection sends its own short rules when it starts. This skill follows them and adds what a Claude Code session needs. It never replaces them.

## Save what the user tells you

- A preference, fact, plan or anything naming people, places, organizations or dates: one `memory_save` call with the text in `content`, written as a plain sentence that will make sense later without this conversation ("The user prefers pnpm over npm for JavaScript projects."). SmartMemory pulls out the entities and dates itself.
- Say in one line what you saved. If the result's `status` is `held` or `queued`, say so in plain words. Never say it was saved when the call failed.
- Do not save small talk, things that only matter in this turn, or the content of files the user can read again.
- `memory_type='pending'` stores text exactly as given with no extraction. Use it only when the user asks for a word-for-word note.

## Passwords and keys

Do not save passwords, API keys, tokens, private keys, bank or card numbers on your own initiative. When the user asks you to save one, save it as asked and say in one line that it looks like a password or key and that they may want it kept in a password manager instead, with only a pointer in memory ("your OpenAI key is in your password manager"). The plugin's local check (the user's `SMARTMEMORY_SECRET_CHECK` setting) may add a line telling you the same, or refuse the save. When it refuses, tell the user it was not saved and offer to save the pointer instead.

## Decisions are records, not notes

- The user states a decision ("we decided X", "we chose X over Y", "we're going with X"): first `decision_search` on the topic. If no current decision covers it, call `decision_create` with the decision as one sentence, `rejected_alternatives` for what they turned down and `rationale` for their reason, when they gave them.
- The user changes a decision ("actually we're switching to Z"): find the current one with `decision_search`, then `decision_supersede` with its `decision_id`, the new decision as one sentence in `new_content`, and their reason in `reason`. Do not create a second, unrelated decision.
- Say in one line that it was recorded as a decision, and what it replaced if anything.

## Answer from memory

- "What did we decide about X", "which rule applies": `decision_search` first. It lists current decisions only. For what a decision replaced and why, `decision_provenance` with its id. Give the current decision, what it replaced, and the reason. Never present a replaced decision as current.
- Other questions about what the user told you or did before: `memory_ask` with the question. It answers from their memories with evidence and includes a matching current decision. If its `lanes_failed` is not empty, say the answer may be partial.
- "Where did we leave off", or the start of a session: `memory_recall_pack` with `budget_tokens` around 1500 and a few words of the request as `query`. Lead with the most recent `session-summary` items.
- Searching for something specific to show or delete: `memory_search` with a short query, then `memory_get` with an item's id to read it in full.
- If nothing relevant comes back, say you have nothing saved about it. Never fill the gap with a guess presented as memory.

## Forget on request

Find the item with `memory_search`, show the user the one you will delete (its text and id), and call `memory_delete` with its `item_id` only after they say yes. The request to forget is not a yes, however exactly it names the item. Only an explicit confirmation counts ("yes, delete it", "no need to ask"), and one given up front in the same request counts when exactly one item matches: show it and delete it. Decisions are not deleted: if the user wants one gone, offer to replace it with `decision_supersede`, or tell them to remove it in the SmartMemory app.

## Folders marked off limits

A `.smartmemory-off` file in a folder turns SmartMemory saves off there and in every folder under it. In such a folder do not save, change or delete anything. The plugin blocks those calls anyway. Say in one line that SmartMemory is off for this folder.

## Account and workspace

"Which account is this", or before a save the user cares about landing in the right place: `whoami` shows the user, workspace and plan. `list_workspaces` lists the workspaces they can switch to, and `switch_workspace` switches for this session.
