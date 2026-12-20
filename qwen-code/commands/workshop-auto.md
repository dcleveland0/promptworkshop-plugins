---
description: Harden and immediately execute a coding task when explicitly requested
---

Treat this explicit /workshop-auto command as pre-run authorization. Run PromptWorkshop with handoff_mode "auto_execute" and workflow_tier "full", verify the output succeeded without degradation, then execute and verify the task.

Task: $ARGUMENTS
