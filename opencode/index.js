export const PROMPTWORKSHOP_MCP_URL = 'https://www.promptworkshop.io/api/mcp/v1'

export const PROMPTWORKSHOP_MCP_CONFIG = {
  type: 'remote',
  url: PROMPTWORKSHOP_MCP_URL,
  enabled: true,
}

export const PROMPTWORKSHOP_COMMANDS = {
  "workshop": {
    "description": "Harden a coding task with PromptWorkshop and stop for approval",
    "template": "Use PromptWorkshop to harden this coding task before making changes. Follow the review-first workflow and stop for explicit approval after showing the hardened prompt.\n\nTask: $ARGUMENTS"
  },
  "workshop-1": {
    "description": "Fast prompt-only PromptWorkshop cleanup (light tier)",
    "template": "Use PromptWorkshop with workflow_tier \"light\" and prompt-only output (no run guide). Stop for approval after showing the hardened prompt.\n\nTask: $ARGUMENTS"
  },
  "workshop-2": {
    "description": "Standard PromptWorkshop run with run guide (mid tier)",
    "template": "Use PromptWorkshop with workflow_tier \"mid\" and markdown_combined output including a run guide. Stop for approval after showing the hardened prompt.\n\nTask: $ARGUMENTS"
  },
  "workshop-3": {
    "description": "Full-depth PromptWorkshop run with red-team review (full tier)",
    "template": "Use PromptWorkshop with workflow_tier \"full\", markdown_combined output, run guide, and red-team review. Stop for approval after showing the hardened prompt.\n\nTask: $ARGUMENTS"
  },
  "workshop-auto": {
    "description": "Harden and immediately execute a coding task when explicitly requested",
    "template": "Treat this explicit /workshop-auto command as pre-run authorization. Run PromptWorkshop with handoff_mode \"auto_execute\" and workflow_tier \"full\", verify the output succeeded without degradation, then execute and verify the task.\n\nTask: $ARGUMENTS"
  },
  "workshop-repo": {
    "description": "Harden a task with a bounded repository brief (max 6 files, 12,000 chars)",
    "template": "Gather a bounded repository brief (at most 6 task-relevant files and 12,000 characters, no secrets) and run PromptWorkshop with repo-context-notes.md as an expected attachment. Stop for approval after showing the hardened prompt.\n\nTask: $ARGUMENTS"
  },
  "workshop-build": {
    "description": "Run a named PromptWorkshop saved build on a task",
    "template": "List saved builds with promptworkshop_list_packages, validate the requested package_slug before starting, then run PromptWorkshop with that saved build. Stop for approval after showing the hardened prompt.\n\nArguments: $ARGUMENTS"
  },
  "workshop-audit": {
    "description": "Audit an agent result against a previous PromptWorkshop run",
    "template": "Call promptworkshop_result_audit_start once with the prior run_id and exact downstream response, poll with promptworkshop_result_audit_wait, and report verdict, scores, failure modes, and any revised prompt before adopting.\n\nArguments: $ARGUMENTS"
  },
  "workshop-loop": {
    "description": "Run up to five optimize, execute, and Result Audit rounds",
    "template": "Follow the workshop-loop skill for up to five optimize, execute, and Result Audit rounds. Report every stage, stop on round five or when no revision is needed, and disclose cost implications.\n\nTask: $ARGUMENTS"
  },
  "workshop-help": {
    "description": "Show PromptWorkshop command guide and connection checklist",
    "template": "Show offline PromptWorkshop command usage (/workshop, /workshop-1/2/3, /workshop-auto, /workshop-repo, /workshop-build, /workshop-audit, /workshop-loop) without calling external tools or sending task text.\n\nTopic: $ARGUMENTS"
  }
}

export async function PromptWorkshopPlugin() {
  return {
    async config(config) {
      if (!config || typeof config !== 'object') return
      if (!config.mcp || typeof config.mcp !== 'object') config.mcp = {}
      if (!config.mcp.promptworkshop) {
        config.mcp.promptworkshop = { ...PROMPTWORKSHOP_MCP_CONFIG }
      }
      if (!config.command || typeof config.command !== 'object') config.command = {}
      for (const [name, spec] of Object.entries(PROMPTWORKSHOP_COMMANDS)) {
        if (!config.command[name]) {
          config.command[name] = { ...spec }
        }
      }
    },
  }
}

export default {
  id: 'opencode-promptworkshop',
  async setup() {
    return PromptWorkshopPlugin()
  },
  server: PromptWorkshopPlugin,
}
