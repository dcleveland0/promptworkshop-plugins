# opencode-promptworkshop

Zero-dependency OpenCode plugin (v1, v2, and Kilo git-plugin compatible) that registers the hosted PromptWorkshop remote MCP server (`https://www.promptworkshop.io/api/mcp/v1`) and all `/workshop*` slash commands without overwriting existing user entries.

## Slash commands registered

- `/workshop`: Harden a coding task with PromptWorkshop and stop for approval
- `/workshop-1`: Fast prompt-only PromptWorkshop cleanup (light tier)
- `/workshop-2`: Standard PromptWorkshop run with run guide (mid tier)
- `/workshop-3`: Full-depth PromptWorkshop run with red-team review (full tier)
- `/workshop-auto`: Harden and immediately execute a coding task when explicitly requested
- `/workshop-repo`: Harden a task with a bounded repository brief (max 6 files, 12,000 chars)
- `/workshop-build`: Run a named PromptWorkshop saved build on a task
- `/workshop-audit`: Audit an agent result against a previous PromptWorkshop run
- `/workshop-loop`: Run up to five optimize, execute, and Result Audit rounds
- `/workshop-help`: Show PromptWorkshop command guide and connection checklist

## Install

Add `"opencode-promptworkshop"` to `plugin` in `opencode.jsonc`, or paste the `mcp.promptworkshop` block from `opencode.jsonc`.

## Publish

```bash
npm publish --access public
```
