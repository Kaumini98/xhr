// Playwright settings: browser tests in e2e/, run against the real stack (`make up`).
import { defineConfig } from "@playwright/test";

// This file runs in Node.js. Telling TypeScript about the one thing we use from Node
// saves adding the @types/node package.
declare const process: { env: Record<string, string | undefined> };

export default defineConfig({
  testDir: "./e2e",
  forbidOnly: !!process.env.CI, // fail CI if a leftover test.only would hide other tests
  use: {
    browserName: "chromium",
    // Same address rule as tests/integration/test_web_container.py.
    baseURL: process.env.WEB_URL || `http://localhost:${process.env.WEB_HOST_PORT || "5173"}`,
  },
});
