import { defineConfig } from "@playwright/test"

// Isolated S04 verification runner: 390 px viewport, own port 5236, explicit
// local proxy target 18033 in vite.vocabulary.config.ts.
export default defineConfig({
  testDir: "./e2e",
  testMatch: "**/vocabulary-study.e2e.ts",
  timeout: 60_000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5236",
    viewport: { width: 390, height: 844 },
    trace: "retain-on-failure",
    launchOptions: {
      args: ["--autoplay-policy=no-user-gesture-required"],
    },
  },
  webServer: {
    command:
      "corepack pnpm exec vite --config vite.vocabulary.config.ts --host 127.0.0.1",
    url: "http://127.0.0.1:5236",
    reuseExistingServer: false,
    timeout: 60_000,
    env: {
      VITE_ENABLE_VOCABULARY: "true",
      VITE_VOCABULARY_REVIEW_FIXTURE: "true",
    },
  },
})
