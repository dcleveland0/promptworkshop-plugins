---
name: promptworkshop
displayName: PromptWorkshop
description: Turn a rough coding task into a scoped, testable brief with constraints and acceptance checks, then review it before your agent runs.
keywords:
  - promptworkshop
  - prompt-engineering
  - coding-agents
  - spec
  - audit
  - mcp
---

# PromptWorkshop Power

Connects Kiro to `https://www.promptworkshop.io/api/mcp/v1` via Streamable HTTP with OAuth 2.1 dynamic client registration. No static secrets are required.

## Capabilities

- **Task hardening**: `promptworkshop_clarify`, `promptworkshop_optimize_start`, `promptworkshop_optimize_wait`, `promptworkshop_optimize_estimate`
- **Saved builds and prompts**: `promptworkshop_list_packages`, `promptworkshop_list_repo_packages`, `promptworkshop_list_presets`, `promptworkshop_list_starred_prompts`
- **Result Audit**: `promptworkshop_result_audit_start`, `promptworkshop_result_audit_wait`, `promptworkshop_result_audit_adopt`

## Quick Start

1. Enable the PromptWorkshop power in Kiro.
2. Sign in when Kiro opens the PromptWorkshop OAuth page.
3. Ask: "Use PromptWorkshop to harden this coding task before we start."
4. Review the hardened prompt before authorizing edits.

## Links

- Documentation: https://www.promptworkshop.io/developers/connector
- Privacy: https://www.promptworkshop.io/privacy
- Terms: https://www.promptworkshop.io/terms
- Support: info@promptworkshop.io
