import { Action, ActionPanel, Detail, Form, Toast, showToast } from "@raycast/api";
import { useState } from "react";
import { apiRequest } from "./api";

interface OptimizeResponse {
  run_id?: string;
  status?: string;
  markdown?: string;
  final_prompt?: string;
}

export default function HardenTaskCommand() {
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(values: { task: string; tier: string }) {
    if (!values.task.trim()) {
      await showToast({ style: Toast.Style.Failure, title: "Enter a task to harden" });
      return;
    }
    setIsLoading(true);
    try {
      const started = await apiRequest<OptimizeResponse>("/api/v1/optimize", {
        method: "POST",
        headers: { Prefer: "respond-async" },
        body: JSON.stringify({
          input: values.task.trim(),
          workflow_tier: values.tier,
          handoff_mode: "review_required",
          idempotency_key: `raycast-${crypto.randomUUID()}`,
        }),
      });
      if (started.markdown || started.final_prompt) {
        setMarkdown(started.markdown ?? started.final_prompt ?? "");
      } else {
        setMarkdown(
          `# Run Accepted\n\nRun ID: \`${started.run_id ?? "unknown"}\`\n\nStatus: ${started.status ?? "queued"}. Check progress in PromptWorkshop or poll with this run ID.`,
        );
      }
      await showToast({ style: Toast.Style.Success, title: "Submitted to PromptWorkshop" });
    } catch (error) {
      await showToast({
        style: Toast.Style.Failure,
        title: "Failed to harden task",
        message: error instanceof Error ? error.message : String(error),
      });
    } finally {
      setIsLoading(false);
    }
  }

  if (markdown) {
    return (
      <Detail
        markdown={markdown}
        actions={
          <ActionPanel>
            <Action.CopyToClipboard title="Copy Result" content={markdown} />
            <Action title="Harden Another Task" onAction={() => setMarkdown(null)} />
          </ActionPanel>
        }
      />
    );
  }

  return (
    <Form
      isLoading={isLoading}
      actions={
        <ActionPanel>
          <Action.SubmitForm title="Harden Task" onSubmit={handleSubmit} />
        </ActionPanel>
      }
    >
      <Form.TextArea id="task" title="Coding Task" placeholder="Describe the task, constraints, and goal" />
      <Form.Dropdown id="tier" title="Depth" defaultValue="smart">
        <Form.Dropdown.Item value="smart" title="Smart (Recommended)" />
        <Form.Dropdown.Item value="light" title="Light (Prompt Only)" />
        <Form.Dropdown.Item value="mid" title="Mid (Prompt + Run Guide)" />
        <Form.Dropdown.Item value="full" title="Full (With Red-Team Review)" />
      </Form.Dropdown>
    </Form>
  );
}
