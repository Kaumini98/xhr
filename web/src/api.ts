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

/** An error whose message is written for the user, so a page can show it as it is. */
export class UserError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.status = status;
  }
}

const TRY_AGAIN = "Something went wrong. Please try again in a moment.";
// Stop waiting after this time, so a page never waits forever.
const REQUEST_TIMEOUT_MS = 10_000;
// The language model can need much longer than the rest of the API.
const CHAT_TIMEOUT_MS = 60_000;

/** What registration shows about an employee. */
export type Employee = { name: string; company: string; section: string };

/** Call the API and return the named text fields of its answer.
 *  Always throws a UserError if anything goes wrong. */
async function call<Field extends string>(
  method: "GET" | "POST",
  path: string,
  fields: Field[],
  data?: object,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<Record<Field, string>> {
  try {
    const response = await fetch(`${API_URL}/api/v1${path}`, {
      method,
      // Send and accept the session cookie. JavaScript itself can never read that cookie.
      credentials: "include",
      signal: AbortSignal.timeout(timeoutMs),
      ...(data && {
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      }),
    });
    // 204 means "done, and there is nothing to read".
    const body = (response.status === 204 ? {} : await response.json()) as Record<string, unknown>;
    // 4xx: the API explains what the user can do. 5xx: our problem, so a general message.
    const message = (body.error as { message?: string } | undefined)?.message;
    if (response.status >= 400 && response.status < 500 && message) {
      throw new UserError(message, response.status);
    }
    if (!response.ok || fields.some((field) => typeof body[field] !== "string")) {
      throw new Error("Unexpected answer");
    }
    return body as Record<Field, string>;
  } catch (error) {
    throw error instanceof UserError ? error : new UserError(TRY_AGAIN);
  }
}

/** One payslip line, ready to show, e.g. { name: "Salary advance", amount: "LKR 2,000.00" }. */
export type CardLine = { name: string; amount: string };

/** The payslip card (T2.8). The API builds every text from the HR data, in the worker's language. */
export type PayslipCard = {
  month: string; // "2026-11"
  language: string;
  month_name: string; // "November 2026"
  labels: Record<
    "title" | "earnings" | "deductions" | "gross" | "total_deductions" | "net",
    string
  >;
  earnings: CardLine[];
  deductions: CardLine[];
  gross: string;
  total_deductions: string;
  net: string;
};

export type ChatAnswer = { reply: string; payslip?: PayslipCard };

const isText = (value: unknown): value is string => typeof value === "string";
const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;
const isLines = (value: unknown): value is CardLine[] =>
  Array.isArray(value) &&
  value.every((line) => isObject(line) && isText(line.name) && isText(line.amount));

/** True only for a complete card. Anything else is left out, so the page never shows half a card. */
function isPayslipCard(value: unknown): value is PayslipCard {
  if (!isObject(value) || !isObject(value.labels)) return false;
  const texts = ["month", "language", "month_name", "gross", "total_deductions", "net"];
  const labels = ["title", "earnings", "deductions", "gross", "total_deductions", "net"];
  return (
    texts.every((key) => isText(value[key])) &&
    labels.every((key) => isText((value.labels as Record<string, unknown>)[key])) &&
    isLines(value.earnings) &&
    isLines(value.deductions)
  );
}

/** Send one chat message and return the reply, and the payslip card if there is one.
 *  The API knows who is asking from the cookie. */
export async function sendMessage(message: string): Promise<ChatAnswer> {
  const answer = await call("POST", "/chat", ["reply"], { message }, CHAT_TIMEOUT_MS);
  const payslip: unknown = (answer as Record<string, unknown>).payslip;
  return isPayslipCard(payslip) ? { reply: answer.reply, payslip } : { reply: answer.reply };
}

/** Find out who an Employee ID belongs to. */
export function lookupEmployee(employeeId: string): Promise<Employee> {
  const path = `/employees/${encodeURIComponent(employeeId)}/lookup`;
  return call("GET", path, ["name", "company", "section"]);
}

/** Create an account. */
export function registerEmployee(employeeId: string, phone: string): Promise<Employee> {
  const data = { employee_id: employeeId, phone };
  return call("POST", "/register", ["name", "company", "section"], data);
}

/** Who is logged in, and when the session ends (a date and time as text). */
export type Me = { name: string; expires_at: string };

/** Set the first PIN of an account. */
export async function setPin(employeeId: string, phone: string, pin: string): Promise<void> {
  await call("POST", "/pin", [], { employee_id: employeeId, phone, pin });
}

/** Start a session. The API puts it in a cookie. */
export function logIn(employeeId: string, pin: string): Promise<Me> {
  return call("POST", "/login", ["name", "expires_at"], { employee_id: employeeId, pin });
}

/** The running session, or null when nobody is logged in. */
export async function getMe(): Promise<Me | null> {
  try {
    return await call("GET", "/me", ["name", "expires_at"]);
  } catch (error) {
    if (error instanceof UserError && error.status === 401) return null;
    throw error;
  }
}

/** End the session. */
export async function logOut(): Promise<void> {
  await call("POST", "/logout", []);
}
