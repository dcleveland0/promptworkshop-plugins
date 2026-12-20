# PromptWorkshop for JetBrains AI Assistant and Junie

Version 0.5.7. Turn a rough coding task into a scoped, testable brief with constraints and acceptance checks, then review it before your agent runs.

## Install

1. Copy `.junie/mcp/mcp.json` and `.junie/guidelines.md` into your project or JetBrains user configuration.
2. Sign in via OAuth 2.1 when JetBrains connects to `https://www.promptworkshop.io/api/mcp/v1`.

## JetBrains Marketplace plugin status

This bundle provides the zero-compile MCP and guidelines integration. Compiling a native IntelliJ Platform `.jar` plugin for plugins.jetbrains.com requires a JDK and Gradle, which are not installed on the current build machine.
