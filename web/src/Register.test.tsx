// T1.3 task checks for the registration page. The real API is not called: fetch is a fake.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import App from "./App";
import Register from "./Register";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const EMPLOYEE = { name: "Test Employee 001", company: "Fake Company", section: "Cutting" };

const answer = (status: number, body: object) => async () =>
  new Response(JSON.stringify(body), { status });
const refusal = (status: number, message: string) => answer(status, { error: { message } });

/** Each call to the API gets the next answer from the list. */
function fakeApi(...answers: (() => Promise<Response>)[]) {
  const fetchMock = vi.fn<typeof fetch>(() => answers.shift()!());
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const button = (name: string) => screen.getByRole("button", { name });

function typeAndPress(label: string, value: string, buttonName: string) {
  fireEvent.change(screen.getByRole("textbox", { name: label }), { target: { value } });
  fireEvent.click(button(buttonName));
}

async function findMe() {
  typeAndPress("Employee ID", " EMP0001 ", "Find me");
  await screen.findByText(EMPLOYEE.name);
}

test("test_T1_3_worker_confirms_details_and_registers", async () => {
  const fetchMock = fakeApi(answer(200, EMPLOYEE), answer(201, EMPLOYEE));
  render(<Register />);

  await findMe();
  expect(screen.getByText("Fake Company")).toBeInTheDocument();
  expect(screen.getByText("Cutting")).toBeInTheDocument();
  typeAndPress("Phone number", "0000000001", "Register");

  expect(await screen.findByText("You are registered.")).toBeInTheDocument();
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  const [lookup, register] = fetchMock.mock.calls;
  expect(lookup[0]).toMatch(/\/api\/v1\/employees\/EMP0001\/lookup$/);
  expect(register[0]).toMatch(/\/api\/v1\/register$/);
  expect(register[1]?.method).toBe("POST");
  expect(register[1]?.body).toBe('{"employee_id":"EMP0001","phone":"0000000001"}');
});

test("test_T1_3_unknown_id_shows_message_and_no_details", async () => {
  fakeApi(refusal(404, "Employee ID not found."));
  render(<Register />);

  typeAndPress("Employee ID", "EMP9999", "Find me");

  expect(await screen.findByRole("alert")).toHaveTextContent("Employee ID not found.");
  expect(screen.queryByText("Name")).not.toBeInTheDocument();
  expect(screen.getByRole("textbox", { name: "Employee ID" })).toHaveValue("EMP9999");
});

test.each([
  ["phone_mismatch", refusal(403, "Phone does not match."), "Phone does not match."],
  ["already_registered", refusal(409, "Already registered."), "Already registered."],
  ["server_error", refusal(500, "internal detail"), "Something went wrong."],
  ["wrong_answer", answer(201, {}), "Something went wrong."],
  ["unreachable", () => Promise.reject(new TypeError("Failed")), "Something went wrong."],
])("test_T1_3_error_is_shown_and_worker_can_retry_%s", async (_name, problem, message) => {
  fakeApi(answer(200, EMPLOYEE), problem, answer(201, EMPLOYEE));
  render(<Register />);

  await findMe();
  typeAndPress("Phone number", "0000000001", "Register");
  expect(await screen.findByRole("alert")).toHaveTextContent(message);

  fireEvent.click(button("Register")); // the phone number is still in the box
  expect(await screen.findByText("You are registered.")).toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

test("test_T1_3_not_me_goes_back_and_clears_everything", async () => {
  fakeApi(answer(200, EMPLOYEE));
  render(<Register />);

  await findMe();
  fireEvent.click(button("This is not me"));

  expect(screen.queryByText(EMPLOYEE.name)).not.toBeInTheDocument();
  expect(screen.getByRole("textbox", { name: "Employee ID" })).toHaveValue("");
});

test("test_T1_3_pressing_twice_sends_once", async () => {
  const fetchMock = fakeApi(answer(200, EMPLOYEE), () => new Promise(() => {}));
  render(<Register />);

  await findMe();
  typeAndPress("Phone number", "0000000001", "Register");
  expect(button("Register")).toBeDisabled();
  fireEvent.submit(screen.getByRole("textbox").closest("form")!); // what Enter does

  expect(fetchMock).toHaveBeenCalledTimes(2); // one lookup, one registration
});

test("test_T1_3_buttons_switch_between_chat_and_register", async () => {
  fakeApi(answer(200, { status: "ok" }));
  render(<App />);
  await screen.findByText("API health: ok");

  expect(screen.getByRole("region", { name: "Chat" })).toBeInTheDocument();
  fireEvent.click(button("Register"));
  expect(screen.getByRole("region", { name: "Register" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Chat" })).not.toBeInTheDocument();
  fireEvent.click(button("Chat"));
  expect(screen.getByRole("region", { name: "Chat" })).toBeInTheDocument();
});
