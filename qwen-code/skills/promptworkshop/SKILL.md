---
name: promptworkshop
description: Improve coding tasks with PromptWorkshop. Explicit requests work; offer only when a saved preference can be checked.
---

# PromptWorkshop

Use these instructions in any coding tool that loads this skill. Do not assume a particular vendor's CLI, model, file tools, or login flow.

## Explicit requests

- Treat `/workshop <task>` as a direct request. Remove only the leading command and preserve the rest of the task.
- First call `promptworkshop_clarify` once with the same task text and a fresh UUID `idempotency_key`; show any questions it returns and wait for the answers, then pass them as `clarification_answers` (no questions, including when questions are turned off in Settings, means continue). Then start one durable run with `promptworkshop_optimize_start`, `handoff_mode: "review_required"`, and `prompt_starter: "off"`. Keep its `run_id`; poll only that run with `promptworkshop_optimize_wait` using bounded waits of up to 25 seconds. Continue the same run after a timeout.
- Show the first available stage to the user, then relay changed stage, progress, or status messages while waiting.
- Present **Build prompt**, **Structure run guide**, **Harden workflow**, and **Final QA**. If a phase is skipped, say so.
- Show only the hardened prompt for review, confirm that the run was saved, and stop for the user's approval. Do not execute it before approval.
- Use `handoff_mode: "auto_execute"` only when the user explicitly asks for automatic execution before the run starts.

## Prompt guidance

- Handle `/workshop-help` offline. Explain outcome, useful context, constraints, desired output, and a check for success. Include a brief before-and-after and a copyable template. Do not call PromptWorkshop tools or inspect account state for help requests.
- For ordinary coding work, check `promptworkshop_get_suggestion_preference` only when that tool is available. If it is unavailable, do not guess or offer automatically. When a preference is available, offer once before sending any task text to PromptWorkshop.

## Access

Local Model Manager includes API Starter, the light API. Connect at https://www.promptworkshop.io/connect/lmm, create a personal access token under Settings, then Connectors, and call the API with your own model key. A paid PromptWorkshop plan stays in place.

## Connection and privacy

- Use only PromptWorkshop tools registered in the current host. If required tools are missing, inspect this host's connection settings and report what is missing. Never replace the MCP connection silently with a wrapper, direct API call, or another provider.
- Do not show raw tool envelopes, access tokens, or private provider-routing details.
- If the host cannot provide a durable start-and-wait workflow, explain that limitation instead of claiming a completed run.
