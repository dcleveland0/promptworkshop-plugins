import { Action, ActionPanel, List } from "@raycast/api";
import { usePromise } from "@raycast/utils";
import { apiRequest } from "./api";

interface PackageItem {
  slug: string;
  name?: string;
  description?: string;
}

export default function SavedBuildsCommand() {
  const { data, isLoading } = usePromise(async () => {
    const res = await apiRequest<{ packages?: PackageItem[] }>("/api/v1/packages");
    return res.packages ?? [];
  });

  return (
    <List isLoading={isLoading} searchBarPlaceholder="Filter saved builds">
      {(data ?? []).map((pkg) => (
        <List.Item
          key={pkg.slug}
          title={pkg.name || pkg.slug}
          subtitle={pkg.description}
          accessories={[{ text: pkg.slug }]}
          actions={
            <ActionPanel>
              <Action.CopyToClipboard title="Copy Build Slug" content={pkg.slug} />
              <Action.CopyToClipboard title="Copy /workshop-build Command" content={`/workshop-build ${pkg.slug} -- `} />
            </ActionPanel>
          }
        />
      ))}
    </List>
  );
}
