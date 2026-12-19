// T0.5 task checks for the chat page. The real API is not called: fetch is a fake.
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import Chat from "./Chat";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function fakeFetch(answer: () => Promise<Response>) {
  const fetchMock = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const jsonResponse = (status: number, body: object) =>
  new Response(JSON.stringify(body), { status });

const box = () => screen.getByRole<HTMLInputElement>("textbox", { name: "Message" });
const sendButton = () => screen.getByRole("button", { name: "Send" });
const messages = () =>
  within(screen.getByRole("list", { name: "Messages" }))
    .queryAllByRole("listitem")
    .map((item) => item.textContent);

function typeAndSend(text: string) {
  fireEvent.change(box(), { target: { value: text } });
  fireEvent.click(sendButton());
}

test("test_T0_5_shows_message_then_sending_then_reply", async () => {
  // The fake API answers only when we call answerNow(), so we can look at the page before that.
  let answerNow!: (response: Response) => void;
  const fetchMock = fakeFetch(() => new Promise((resolve) => (answerNow = resolve)));
  render(<Chat />);

  typeAndSend("hello");
  expect(messages()).toEqual(["You: hello"]);
  expect(screen.getByText("sending...")).toBeInTheDocument();
  expect(sendButton()).toBeDisabled();

  answerNow(jsonResponse(200, { reply: "hello" }));
  await vi.waitFor(() => expect(messages()).toEqual(["You: hello", "XHR: hello"]));
  expect(screen.queryByText("sending...")).not.toBeInTheDocument();
  expect(box().value).toBe("");

  const [url, options] = fetchMock.mock.calls[0];
  expect(url).toMatch(/\/api\/v1\/chat$/);
  expect(options?.method).toBe("POST");
  expect(options?.body).toBe('{"message":"hello"}');
  expect(options?.credentials).toBe("include"); // sends the login cookie
});

test.each([
  ["server_error", async () => jsonResponse(500, { error: { code: "internal_error" } })],
  ["wrong_answer", async () => jsonResponse(200, {})],
  ["unreachable", () => Promise.reject(new TypeError("Failed to fetch"))],
])("test_T0_5_friendly_error_and_text_kept_when_%s", async (_name, answer) => {
  fakeFetch(answer);
  render(<Chat />);

  typeAndSend("hello");

  expect(await screen.findByRole("alert")).toHaveTextContent("Please try again");
  expect(messages()).toEqual([]);
  expect(box().value).toBe("hello");
  expect(sendButton()).toBeEnabled();
});

test("test_T0_5_empty_or_blank_message_is_not_sent", () => {
  const fetchMock = fakeFetch(async () => jsonResponse(200, { reply: "" }));
  render(<Chat />);

  expect(sendButton()).toBeDisabled();
  fireEvent.change(box(), { target: { value: "   " } });
  expect(sendButton()).toBeDisabled();
  fireEvent.submit(box().form!); // what Enter does
  expect(fetchMock).not.toHaveBeenCalled();
});

test.each([
  [401, "Please log in with your PIN."],
  [429, "You are sending messages very quickly. Please wait a minute and try again."],
])("test_T1_6_api_message_is_shown_and_text_kept_for_%i", async (status, message) => {
  fakeFetch(async () => jsonResponse(status, { error: { message } }));
  render(<Chat />);

  typeAndSend("hello");

  expect(await screen.findByRole("alert")).toHaveTextContent(message);
  expect(box().value).toBe("hello");
});

test("test_T2_8_reply_list_is_shown_as_a_list", async () => {
  fakeFetch(async () => jsonResponse(200, { reply: "Deductions:\n- Advance\n- EPF" }));
  render(<Chat />);

  typeAndSend("why was money cut?");

  const reply = await screen.findByRole("list", { name: "" });
  expect(
    within(reply)
      .getAllByRole("listitem")
      .map((item) => item.textContent),
  ).toEqual(["Advance", "EPF"]);
  // The worker's own message stays plain text.
  expect(screen.getByText("why was money cut?").tagName).toBe("SPAN");
});
