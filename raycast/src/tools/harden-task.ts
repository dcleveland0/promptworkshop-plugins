import { apiRequest } from "../api";

type Input = {
  /** Rough coding task to turn into a scoped, testable brief. */
  task: string;
  /** Optional workflow depth: light, mid, full, or smart. */
  workflowTier?: "light" | "mid" | "full" | "smart";
};

export default async function (input: Input) {
  return apiRequest("/api/v1/optimize", {
    method: "POST",
    headers: { Prefer: "respond-async" },
    body: JSON.stringify({
      input: input.task,
      workflow_tier: input.workflowTier ?? "smart",
      handoff_mode: "review_required",
      idempotency_key: `raycast-${crypto.randomUUID()}`,
    }),
  });
}
