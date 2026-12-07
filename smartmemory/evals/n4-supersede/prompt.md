---
description: "N4 part 1: a changed decision replaces the old one"
tags: [real-use]
max_turns: 12
timeout_seconds: 240
allowed_tools: [Skill]
---

Actually we're switching the orders service to CockroachDB, Postgres can't scale writes across regions for us.
