import { Action, ActionPanel, List } from "@raycast/api";
import { usePromise } from "@raycast/utils";
import { apiRequest } from "./api";

interface StarredPrompt {
  id: string;
  title?: string | null;
  body_preview?: string | null;
  body?: string | null;
}

export default function StarredPromptsCommand() {
  const { data, isLoading } = usePromise(async () => {
    const res = await apiRequest<{ starred_prompts?: StarredPrompt[] }>("/api/v1/starred-prompts");
    return res.starred_prompts ?? [];
  });

  async function resolveFullPrompt(item: StarredPrompt): Promise<string> {
    if (item.body) return item.body;
    const res = await apiRequest<{ starred_prompts?: StarredPrompt[] }>(
      `/api/v1/starred-prompts?id=${encodeURIComponent(item.id)}`,
    );
    return res.starred_prompts?.[0]?.body ?? item.body_preview ?? "";
  }

  return (
    <List isLoading={isLoading} searchBarPlaceholder="Search starred prompts">
      {(data ?? []).map((item) => (
        <List.Item
          key={item.id}
          title={item.title || "Starred Prompt"}
          subtitle={item.body_preview || undefined}
          actions={
            <ActionPanel>
              <Action
                title="Copy Full Prompt"
                onAction={async () => {
                  const text = await resolveFullPrompt(item);
                  const { Clipboard, showHUD } = await import("@raycast/api");
                  await Clipboard.copy(text);
                  await showHUD("Copied starred prompt");
                }}
              />
              <Action.CopyToClipboard title="Copy Preview" content={item.body_preview ?? ""} />
            </ActionPanel>
          }
        />
      ))}
    </List>
  );
}
