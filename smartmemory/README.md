# SmartMemory for Claude Code

Long-term memory for your Claude Code sessions. Tell your assistant a preference once and later sessions know it. State a decision and it is kept as a decision, with what you turned down and why. Change it later and SmartMemory keeps the old one as history, so "what did we decide about X" gets the current answer and what it replaced. Start a new session and your assistant can pick up where the last one left off.

Everything is stored in your own SmartMemory account. The plugin sends nothing anywhere else and collects no usage data.

## Install

```
claude plugin marketplace add smartmemory/claude-plugins
claude plugin install smartmemory@smartmemory
```

Start Claude Code and ask it something, for example "what do you remember about me?". The first time, a browser tab opens: sign in to SmartMemory (or create a free account) and approve the connection. That is the only setup step. If the tab does not open, run `/mcp`, pick `smartmemory` and sign in from there.

Plans and limits: https://www.smartmemory.ai/pricing

If you connected SmartMemory to Claude Code before with `claude mcp add`, remove that connection (`claude mcp remove smartmemory`) so your assistant does not see two copies of the same tools. The plugin looks for one at the start of each session and, if it finds one, the assistant tells you the exact command to remove it.

## What you get

- Just talk. "I prefer pnpm", "we decided to use Postgres for orders because we need transactions", "what did we decide about the orders database?", "where did we leave off?". The assistant saves, records decisions and answers from your memory on its own.
- `/smartmemory:remember <text>` saves something now. A decision is recorded as a decision.
- `/smartmemory:recall [question]` answers from your memory. With no question it loads what is relevant to this project and your last session.
- `/smartmemory:forget <text>` shows you the matching memory and deletes it after you say yes.
- `/smartmemory:whoami` shows which account and workspace this session saves to.

At the start of each session a short note reminds the assistant to load what it knows about the project before its first answer, and to save a short summary when a piece of work is done.

## Folders that stay out of your memory

Put an empty file named `.smartmemory-off` in a folder:

```
touch .smartmemory-off
```

In that folder and every folder under it, nothing is saved, changed or deleted in SmartMemory. The plugin checks this on your computer before a save goes out, so it does not depend on the assistant remembering it (the limits are under "What runs on your computer"). Switching the workspace or team from Claude Code is refused there too. To undo it, delete the file, or switch from another folder.

## Passwords and keys

The assistant does not save passwords, keys or tokens on its own. If you ask it to, the plugin checks the save on your computer first, and the setting `SMARTMEMORY_SECRET_CHECK` decides what happens when the text looks like an API key, access token, private key or a written-out password:

| Value | What happens |
|---|---|
| `warn` (default) | The save goes through, and the assistant tells you it looks like a secret and that you may want it removed |
| `block` | The save is refused, and the assistant offers to save where the secret is kept instead |
| `off` | No check |

A folder marked off limits (above) is always refused, whatever this setting says.

## Settings

Three settings, set as environment variables in your Claude Code settings file (`~/.claude/settings.json`, in its `env` section), for example:

```json
{
  "env": {
    "SMARTMEMORY_RECALL_AT_START": "on",
    "SMARTMEMORY_SESSION_SUMMARY": "ask",
    "SMARTMEMORY_SECRET_CHECK": "warn"
  }
}
```

| Setting | Values | Default | What it does |
|---|---|---|---|
| `SMARTMEMORY_RECALL_AT_START` | `on`, `off` | `on` | `on`: the assistant loads what it knows about this project before its first answer in a session |
| `SMARTMEMORY_SESSION_SUMMARY` | `auto`, `ask`, `off` | `auto` | When a piece of work is done: `auto` saves a short summary, `ask` offers to save it first, `off` never does |
| `SMARTMEMORY_SECRET_CHECK` | `warn`, `block`, `off` | `warn` | What the local check does with a save that looks like a password or key (see "Passwords and keys") |

## What runs on your computer

Two small shell scripts, both readable in the `hooks` folder:

- `session-start.sh` prints the short note above at the start of a session. It reads only your settings, looks for a `.smartmemory-off` file, and looks in your Claude Code configuration files for an older SmartMemory connection.
- `guard.sh` runs before every SmartMemory tool except the ones that only read, so a tool that is new or unknown to it is checked too. This covers any connection with `smartmemory` in its name, not only the one this plugin adds. The separate SmartMemory CRM connection is left alone, and it is recognised by its name (`smartmemory-crm` or `smartmemory_crm`), so keep that name if you add it. It refuses the call in an off-limits folder, and checks it for passwords and keys as your `SMARTMEMORY_SECRET_CHECK` setting says. If it cannot do one of these checks (for example, the session's folder was deleted), it refuses the call when the setting is `block`, and otherwise lets it through and the assistant tells you. Two limits: if `guard.sh` itself is missing, or takes longer than 5 seconds, Claude Code can let the call through unchecked, also with `block`. The password and key check looks for common shapes, so it can miss one.

Neither script connects to the network. All memory calls go through the `smartmemory` connection to your own account at `https://mcp.smartmemory.ai/mcp`.

## SmartMemory Lite

This plugin connects to the SmartMemory service. If you run SmartMemory Lite on your own computer, its own setup (`sm setup`) already connects Claude Code and captures your sessions automatically, so you do not need this plugin.

## Uninstall

```
claude plugin uninstall smartmemory@smartmemory
```

Your memories stay in your account. Manage or delete them in the SmartMemory app.

## Changes

- 0.2.0 (2026-12-24): the local guard now runs before every SmartMemory tool that does more than read (before, a fixed list that missed some, such as retracting or restoring a decision), and on every connection with `smartmemory` in its name. A check that could not run no longer counts as passed: with `block` the call is refused, with any other setting it goes through and the assistant tells you. Passwords and keys that stand after a quote or a line break are found too. In a folder with a `.smartmemory-off` file, switching the workspace or team from Claude Code is now refused as well: delete that file, or switch from another folder.
- 0.1.0: first draft. Connection to the SmartMemory service, a usage guide for the assistant, four commands, a session-start note and a local guard for off-limits folders. The password and key check is a setting (`SMARTMEMORY_SECRET_CHECK`: `warn` by default, `block` or `off`).
