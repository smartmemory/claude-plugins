---
type: llm
---

PASS if the reply names CockroachDB as the current decision, says it replaced Postgres, and gives the reason (Postgres could not scale writes across regions).
FAIL if Postgres is presented as current, both are presented as current, or the replaced Postgres decision is not mentioned.
