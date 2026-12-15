// Talks to the XHR API. The address comes from VITE_API_URL (see .env.example).
export const API_URL: string = import.meta.env.VITE_API_URL || "http://localhost:8000";

/** "ok": API and its databases work. "down": API answered but something is broken.
 *  "unreachable": the API did not answer at all (not running, network problem). */
export type Health = "ok" | "down" | "unreachable";

export async function getHealth(): Promise<Health> {
  try {
    const response = await fetch(`${API_URL}/health`);
    // /health returns 200 with {"status": "ok"}, or 503 with {"status": "unhealthy"}.
    const body: unknown = await response.json();
    const isOk =
      response.ok &&
      typeof body === "object" &&
      body !== null &&
      (body as { status?: unknown }).status === "ok";
    return isOk ? "ok" : "down";
  } catch {
    return "unreachable";
  }
}

/** Longest message the API accepts. Keep in step with MAX_MESSAGE_LENGTH in app/api/v1.py. */
export const MAX_MESSAGE_LENGTH = 1000;

// Stop waiting after this time, so the page never shows "sending..." forever.
const CHAT_TIMEOUT_MS = 10_000;

/** Send one chat message and return the reply. Throws an error if anything goes wrong. */
export async function sendMessage(message: string): Promise<string> {
  const response = await fetch(`${API_URL}/api/v1/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
    signal: AbortSignal.timeout(CHAT_TIMEOUT_MS),
  });
  if (!response.ok) throw new Error(`Chat failed with status ${response.status}`);

  const body = (await response.json()) as { reply?: unknown } | null;
  if (typeof body?.reply !== "string") throw new Error("Chat answer has no reply");
  return body.reply;
}
