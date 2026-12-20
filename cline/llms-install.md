# Install PromptWorkshop MCP server in Cline

This is a hosted remote MCP server. No local build or repository clone is required.

## Step 1: Add MCP server configuration

Add the following entry to Cline's `cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "promptworkshop": {
      "type": "streamableHttp",
      "url": "https://www.promptworkshop.io/api/mcp/v1"
    }
  }
}
```

## Step 2: Authenticate via OAuth 2.1

Complete OAuth sign-in in the browser when Cline connects. Do not ask the user to paste API keys or passwords into chat.

## Step 3: Verify connection

Confirm tools including `promptworkshop_clarify`, `promptworkshop_optimize_start`, and `promptworkshop_optimize_wait` appear under the `promptworkshop` server.
