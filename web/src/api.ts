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

/** An error whose message is written for the user, so a page can show it as it is. */
export class UserError extends Error {}

const TRY_AGAIN = "Something went wrong. Please try again in a moment.";
const REGISTER_TIMEOUT_MS = 10_000;

/** What registration shows about an employee. */
export type Employee = { name: string; company: string; section: string };

/** Call a registration endpoint. Always throws a UserError if anything goes wrong. */
async function fetchEmployee(path: string, options?: RequestInit): Promise<Employee> {
  try {
    const response = await fetch(`${API_URL}/api/v1${path}`, {
      ...options,
      signal: AbortSignal.timeout(REGISTER_TIMEOUT_MS),
    });
    const body = (await response.json()) as Partial<Employee> & { error?: { message?: string } };
    // 4xx: the API explains what the user can do. 5xx: our problem, so a general message.
    if (response.status >= 400 && response.status < 500 && body.error?.message) {
      throw new UserError(body.error.message);
    }
    const { name, company, section } = body;
    if (!response.ok || !name || !company || !section) throw new Error("Unexpected answer");
    return { name, company, section };
  } catch (error) {
    throw error instanceof UserError ? error : new UserError(TRY_AGAIN);
  }
}

/** Find out who an Employee ID belongs to. */
export function lookupEmployee(employeeId: string): Promise<Employee> {
  return fetchEmployee(`/employees/${encodeURIComponent(employeeId)}/lookup`);
}

/** Create an account. */
export function registerEmployee(employeeId: string, phone: string): Promise<Employee> {
  return fetchEmployee("/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ employee_id: employeeId, phone }),
  });
}
