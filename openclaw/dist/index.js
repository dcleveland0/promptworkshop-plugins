import { randomUUID } from 'node:crypto'

const DEFAULT_BASE_URL = 'https://www.promptworkshop.io'
const TOOL_METADATA_SYMBOL = Symbol.for('openclaw.plugin-sdk.tool-plugin.metadata')

function resolveConfig(config) {
  const baseUrl = String(config?.apiBaseUrl || DEFAULT_BASE_URL).replace(/\/$/, '')
  const apiKey = String(config?.apiKey || '').trim()
  if (!apiKey) {
    throw new Error('PromptWorkshop API key is not configured in plugin config.')
  }
  return { baseUrl, apiKey }
}

async function pwFetch(config, path, { method = 'GET', body, signal } = {}) {
  const { baseUrl, apiKey } = resolveConfig(config)
  const response = await fetch(`${baseUrl}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${apiKey}`,
      ...(body ? { 'Content-Type': 'application/json' } : {}),
      ...(method === 'POST' && path === '/api/v1/optimize' ? { Prefer: 'respond-async' } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
    ...(signal ? { signal } : {}),
  })
  const text = await response.text()
  let data = text
  try {
    data = JSON.parse(text)
  } catch {
    // Keep raw text when response is not JSON.
  }
  if (!response.ok) {
    throw new Error(`PromptWorkshop API ${response.status}: ${text.slice(0, 500)}`)
  }
  return data
}

const toolDefinitions = [
  {
    name: 'promptworkshop_optimize_start',
    label: 'Start PromptWorkshop run',
    description: 'Start an asynchronous PromptWorkshop optimization run for a coding task.',
    parameters: {
      type: 'object',
      additionalProperties: false,
      required: ['input'],
      properties: {
        input: { type: 'string', description: 'Rough task text to harden.' },
        workflow_tier: { type: 'string', enum: ['light', 'mid', 'full', 'smart'] },
        handoff_mode: { type: 'string', enum: ['review_required', 'auto_execute'] },
        package_slug: { type: 'string', description: 'Optional saved build slug.' },
        idempotency_key: { type: 'string', description: 'Optional UUID for safe retries.' },
      },
    },
    execute: (params, config, ctx) =>
      pwFetch(config, '/api/v1/optimize', {
        method: 'POST',
        body: {
          ...params,
          idempotency_key: params.idempotency_key || `openclaw-${randomUUID()}`,
        },
        signal: ctx?.signal,
      }),
  },
  {
    name: 'promptworkshop_optimize_wait',
    label: 'Check PromptWorkshop run',
    description: 'Fetch status and result for a PromptWorkshop run ID.',
    parameters: {
      type: 'object',
      additionalProperties: false,
      required: ['run_id'],
      properties: {
        run_id: { type: 'string', description: 'PromptWorkshop run ID.' },
      },
    },
    execute: async (params, config, ctx) => {
      const id = encodeURIComponent(params.run_id)
      const status = await pwFetch(config, `/api/v1/runs/${id}`, { signal: ctx?.signal })
      const state = String(status?.status || status?.run?.status || '').toLowerCase()
      if (['succeeded', 'completed', 'complete', 'success'].includes(state)) {
        return pwFetch(config, `/api/v1/runs/${id}/result`, { signal: ctx?.signal })
      }
      return status
    },
  },
  {
    name: 'promptworkshop_optimize_estimate',
    label: 'Estimate PromptWorkshop run',
    description: 'Estimate token usage for a PromptWorkshop run without starting it.',
    parameters: {
      type: 'object',
      additionalProperties: false,
      required: ['input'],
      properties: {
        input: { type: 'string', description: 'Task text to estimate.' },
        workflow_tier: { type: 'string', enum: ['light', 'mid', 'full', 'smart'] },
      },
    },
    execute: (params, config, ctx) =>
      pwFetch(config, '/api/v1/optimize/estimate', {
        method: 'POST',
        body: params,
        signal: ctx?.signal,
      }),
  },
  {
    name: 'promptworkshop_list_packages',
    label: 'List saved builds',
    description: 'List saved PromptWorkshop builds available to the signed-in account.',
    parameters: { type: 'object', additionalProperties: false, properties: {} },
    execute: (_params, config, ctx) => pwFetch(config, '/api/v1/packages', { signal: ctx?.signal }),
  },
  {
    name: 'promptworkshop_result_audit_start',
    label: 'Start Result Audit',
    description: 'Submit an exact agent response to PromptWorkshop Result Audit.',
    parameters: {
      type: 'object',
      additionalProperties: false,
      required: ['run_id', 'downstream_response'],
      properties: {
        run_id: { type: 'string', description: 'Prior PromptWorkshop run ID.' },
        downstream_response: { type: 'string', description: 'Exact reported agent response.' },
      },
    },
    execute: (params, config, ctx) =>
      pwFetch(config, `/api/v1/runs/${encodeURIComponent(params.run_id)}/result-audits`, {
        method: 'POST',
        body: {
          downstream_response: params.downstream_response,
          ...(params.idempotency_key ? { idempotency_key: params.idempotency_key } : {}),
        },
        signal: ctx?.signal,
      }),
  },
  {
    name: 'promptworkshop_result_audit_wait',
    label: 'Check Result Audit',
    description: 'Poll a PromptWorkshop Result Audit by run ID and audit ID.',
    parameters: {
      type: 'object',
      additionalProperties: false,
      required: ['run_id', 'audit_id'],
      properties: {
        run_id: { type: 'string' },
        audit_id: { type: 'string' },
      },
    },
    execute: (params, config, ctx) =>
      pwFetch(
        config,
        `/api/v1/runs/${encodeURIComponent(params.run_id)}/result-audits/${encodeURIComponent(params.audit_id)}`,
        { signal: ctx?.signal },
      ),
  },
]

function wrapResult(value) {
  const text = typeof value === 'string' ? value : JSON.stringify(value, null, 2)
  return { content: [{ type: 'text', text }], details: value }
}

const entry = {
  id: 'promptworkshop',
  name: 'PromptWorkshop',
  description: "Turn a rough coding task into a scoped, testable brief with constraints and acceptance checks, then review it before your agent runs.",
  register(api) {
    const config = api?.pluginConfig ?? {}
    for (const tool of toolDefinitions) {
      api.registerTool({
        name: tool.name,
        label: tool.label,
        description: tool.description,
        parameters: tool.parameters,
        execute: async (_callId, params, signal) =>
          wrapResult(await tool.execute(params, config, { api, signal })),
      })
    }
  },
}

Object.defineProperty(entry, TOOL_METADATA_SYMBOL, {
  enumerable: false,
  value: {
    id: 'promptworkshop',
    name: 'PromptWorkshop',
    description: "Turn a rough coding task into a scoped, testable brief with constraints and acceptance checks, then review it before your agent runs.",
    activation: { onStartup: true },
    configSchema: {"type":"object","additionalProperties":false,"properties":{"apiBaseUrl":{"type":"string","default":"https://www.promptworkshop.io","description":"Base URL for the PromptWorkshop API."},"apiKey":{"type":"string","description":"PromptWorkshop API key. Prefer setting via environment or OpenClaw secrets."}}},
    tools: toolDefinitions.map(({ name, label, description, parameters }) => ({
      name,
      label,
      description,
      parameters,
    })),
  },
})

export default entry
