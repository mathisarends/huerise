import { defineConfig } from "@playwright/test";

const backend = "http://127.0.0.1:8418";
const baseURL = "http://127.0.0.1:5187";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 45000,
  expect: { timeout: 7500 },
  use: {
    baseURL,
    locale: "de-DE",
    timezoneId: "Europe/Berlin",
    viewport: { width: 390, height: 844 },
    hasTouch: true,
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: "uv run --locked python -m tests.web_demo --port 8418",
      cwd: "..",
      url: `${backend}/health`,
      timeout: 120000,
    },
    {
      command: "npm run preview -- --port 5187 --host 127.0.0.1 --strictPort",
      url: baseURL,
      env: { HUERISE_API_ORIGIN: backend },
      timeout: 60000,
    },
    {
      command: "npm run dev -- --port 5188 --host 127.0.0.1 --strictPort",
      url: "http://127.0.0.1:5188",
      env: { HUERISE_API_ORIGIN: backend },
      timeout: 60000,
    },
  ],
});
