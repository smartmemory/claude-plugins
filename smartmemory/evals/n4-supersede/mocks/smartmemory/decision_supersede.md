---
expect:
  decision_id: "dec-pg-1"
  new_content: string
  reason: string
---

{"decision_id": "dec-crdb-2", "status": "active", "supersedes": "dec-pg-1", "content": "{{input.new_content}}"}
