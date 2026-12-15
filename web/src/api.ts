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
