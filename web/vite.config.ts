// Vite settings (dev server and build) and Vitest settings (tests).
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    // 5173 must match WEB_ORIGIN in the API's CORS setting.
    port: 5173,
    strictPort: true, // fail instead of quietly picking another port
    host: true, // listen on all addresses, so Docker can forward the port
  },
  test: {
    include: ["src/**/*.test.{ts,tsx}"], // e2e/ holds browser tests, run by Playwright
    environment: "jsdom", // a pretend browser page inside Node
    setupFiles: ["./src/test-setup.ts"],
    // CI passes --reporter=junit --outputFile=... to get JUnit XML for the test report.
  },
});
