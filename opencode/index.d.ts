export declare const PROMPTWORKSHOP_MCP_URL: 'https://www.promptworkshop.io/api/mcp/v1'

export declare const PROMPTWORKSHOP_MCP_CONFIG: {
  type: 'remote'
  url: 'https://www.promptworkshop.io/api/mcp/v1'
  enabled: true
}

export declare const PROMPTWORKSHOP_COMMANDS: Record<
  string,
  { description: string; template: string }
>

export declare function PromptWorkshopPlugin(): Promise<{
  config(config: Record<string, unknown>): Promise<void>
}>

declare const plugin: {
  id: 'opencode-promptworkshop'
  setup(): ReturnType<typeof PromptWorkshopPlugin>
  server: typeof PromptWorkshopPlugin
}

export default plugin
