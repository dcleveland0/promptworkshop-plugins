import { getPreferenceValues } from "@raycast/api";

export interface Preferences {
  apiKey: string;
  apiBaseUrl?: string;
}

export function getBaseUrl(): string {
  const prefs = getPreferenceValues<Preferences>();
  return (prefs.apiBaseUrl?.trim() || "https://www.promptworkshop.io").replace(/\/$/, "");
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { apiKey } = getPreferenceValues<Preferences>();
  const response = await fetch(`${getBaseUrl()}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${apiKey.trim()}`,
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...(init.headers ?? {}),
    },
  });
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`PromptWorkshop API ${response.status}: ${text.slice(0, 400)}`);
  }
  return JSON.parse(text) as T;
}
