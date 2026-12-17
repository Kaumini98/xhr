// T1.4 task checks for choosing a PIN and logging in. The real API is not called.
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import Login from "./Login";
import SetPin from "./SetPin";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

const inMinutes = (minutes: number) => new Date(Date.now() + minutes * 60_000).toISOString();
const ME = () => ({ name: "Test Employee 001", expires_at: inMinutes(15) });

const answer = (status: number, body: object | null) => async () =>
  new Response(body && JSON.stringify(body), { status });
const refusal = (status: number, message: string) => answer(status, { error: { message } });
const NOT_LOGGED_IN = refusal(401, "Please log in with your PIN.");

/** Each call to the API gets the next answer from the list. */
function fakeApi(...answers: (() => Promise<Response>)[]) {
  const fetchMock = vi.fn<typeof fetch>(() => answers.shift()!());
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));

async function tryToLogIn() {
  await screen.findByRole("form", { name: "Log in" });
  type("Employee ID", " EMP0001 ");
  type("PIN", "2580");
  press("Log in");
}

test("test_T1_4_worker_logs_in_and_out", async () => {
  const fetchMock = fakeApi(NOT_LOGGED_IN, answer(200, ME()), answer(204, null));
  render(<Login />);

  await tryToLogIn();
  expect(await screen.findByText(/You are logged in as Test Employee 001/)).toBeInTheDocument();
  press("Log out");
  expect(await screen.findByRole("form", { name: "Log in" })).toBeInTheDocument();
  expect(screen.getByLabelText("PIN")).toHaveValue("");

  const [, login, logout] = fetchMock.mock.calls;
  expect(login[0]).toMatch(/\/api\/v1\/login$/);
  expect(login[1]?.body).toBe('{"employee_id":"EMP0001","pin":"2580"}');
  expect(login[1]?.credentials).toBe("include");
  expect(logout[0]).toMatch(/\/api\/v1\/logout$/);
});

test("test_T1_4_refresh_keeps_the_worker_logged_in", async () => {
  fakeApi(answer(200, ME()));
  render(<Login />);

  expect(await screen.findByText(/You are logged in as Test Employee 001/)).toBeInTheDocument();
});

test.each([
  ["wrong_pin", refusal(401, "Employee ID or PIN is wrong."), "Employee ID or PIN is wrong."],
  ["locked", refusal(423, "This account is locked."), "This account is locked."],
  ["unreachable", () => Promise.reject(new TypeError("Failed")), "Something went wrong."],
])("test_T1_4_login_error_is_shown_and_pin_is_cleared_%s", async (_name, problem, message) => {
  fakeApi(NOT_LOGGED_IN, problem);
  render(<Login />);

  await tryToLogIn();

  expect(await screen.findByRole("alert")).toHaveTextContent(message);
  expect(screen.getByLabelText("PIN")).toHaveValue("");
  expect(screen.getByLabelText("Employee ID")).toHaveValue(" EMP0001 ");
});

test("test_T2_4_login_page_shows_the_time_in_sri_lanka", async () => {
  vi.stubEnv("TZ", "America/New_York"); // this computer is far away
  try {
    // 20:30 in UTC is 02:00 the next morning in Sri Lanka.
    fakeApi(answer(200, { name: "Test Employee 001", expires_at: "2026-11-30T20:30:00Z" }));
    render(<Login />);

    expect(await screen.findByText(/until 0?2:00/)).toBeInTheDocument();
  } finally {
    vi.unstubAllEnvs();
  }
});

test("test_T1_4_page_notices_when_the_session_has_ended", async () => {
  vi.useFakeTimers();
  fakeApi(answer(200, ME()), NOT_LOGGED_IN);
  render(<Login />);

  await vi.waitFor(() => expect(screen.getByText(/You are logged in/)).toBeInTheDocument());
  await vi.advanceTimersByTimeAsync(15 * 60_000);

  await vi.waitFor(() => expect(screen.getByRole("form", { name: "Log in" })).toBeInTheDocument());
});

test("test_T1_4_worker_chooses_a_pin_after_registration", async () => {
  const fetchMock = fakeApi(refusal(422, "This PIN is too easy to guess."), answer(204, null));
  render(<SetPin account={{ employeeId: "EMP0001", phone: "0000000001" }} />);
  expect(screen.queryByLabelText("Employee ID")).not.toBeInTheDocument();

  const choose = (first: string, second: string) => {
    type("New PIN", first);
    type("New PIN again", second);
    press("Set PIN");
  };
  choose("2580", "2581");
  expect(screen.getByRole("alert")).toHaveTextContent("The two PINs are not the same.");
  expect(fetchMock).not.toHaveBeenCalled();

  choose("1234", "1234");
  expect(await screen.findByText("This PIN is too easy to guess.")).toBeInTheDocument();
  choose("2580", "2580");
  expect(await screen.findByText(/Your PIN is set/)).toBeInTheDocument();
  expect(fetchMock.mock.calls[1][1]?.body).toBe(
    '{"employee_id":"EMP0001","phone":"0000000001","pin":"2580"}',
  );
});

test("test_T1_4_worker_without_pin_can_set_one_from_the_login_page", async () => {
  const fetchMock = fakeApi(NOT_LOGGED_IN, answer(204, null));
  render(<Login />);
  await screen.findByRole("form", { name: "Log in" });

  press("I registered but have no PIN");
  const form = within(screen.getByRole("form", { name: "Choose a PIN" }));
  expect(form.getByLabelText("New PIN")).toHaveAttribute("type", "password");
  type("Employee ID", "EMP0001");
  type("Phone number", "0000000001");
  type("New PIN", "2580");
  type("New PIN again", "2580");
  press("Set PIN");

  expect(await screen.findByText(/Your PIN is set/)).toBeInTheDocument();
  expect(fetchMock.mock.calls[1][0]).toMatch(/\/api\/v1\/pin$/);
  press("Back to log in");
  expect(screen.getByRole("form", { name: "Log in" })).toBeInTheDocument();
});
