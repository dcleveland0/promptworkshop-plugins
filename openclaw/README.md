# PromptWorkshop for OpenClaw

Version 0.5.7. Native zero-dependency OpenClaw tool plugin exposing six PromptWorkshop tools (`promptworkshop_optimize_start`, `promptworkshop_optimize_wait`, `promptworkshop_optimize_estimate`, `promptworkshop_list_packages`, `promptworkshop_result_audit_start`, `promptworkshop_result_audit_wait`) against `https://www.promptworkshop.io/api/v1`, plus bundled `promptworkshop` and `workshop-loop` skills.

## Validate and install

```bash
openclaw plugins validate --root . --json
openclaw plugins install .
```

Configure your API key in OpenClaw plugin settings (`apiKey`) or connect via the hosted MCP server at `https://www.promptworkshop.io/api/mcp/v1`.
