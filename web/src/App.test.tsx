// T0.4 task checks: the page shows the app name and the API health.
// The real API is not called: fetch is replaced with a fake for each test.
// Test names start with test_T0_4_ so the CI report lists them under T0.4.
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function fakeApi(status: number, body: object) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
}

test("test_T0_4_shows_app_name_and_ok_when_api_healthy", async () => {
  fakeApi(200, { status: "ok", checks: { postgres: "ok", redis: "ok" } });
  render(<App />);

  expect(screen.getByRole("heading", { name: "XHR" })).toBeInTheDocument();
  expect(await screen.findByText("API health: ok")).toBeInTheDocument();
});

test("test_T0_4_shows_down_when_api_unhealthy", async () => {
  fakeApi(503, { status: "unhealthy", checks: { postgres: "down", redis: "ok" } });
  render(<App />);

  expect(await screen.findByText("API health: down")).toBeInTheDocument();
});

test("test_T0_4_shows_friendly_message_when_api_unreachable", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
  render(<App />);

  expect(await screen.findByText(/can't reach the XHR server/)).toBeInTheDocument();
});
