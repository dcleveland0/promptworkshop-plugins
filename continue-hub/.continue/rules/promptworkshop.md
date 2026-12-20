---
name: PromptWorkshop Workflow
description: Review-first coding task hardening with PromptWorkshop MCP
---

When asked to harden a task with PromptWorkshop, call `promptworkshop_clarify` first, start one durable run with `promptworkshop_optimize_start`, poll the same `run_id` with `promptworkshop_optimize_wait`, and stop for explicit approval before editing code.
