// Dedicated real-browser run for UI #86 (S09) plus the existing shell/studio
// regression. Fresh isolated port and flag; shared configs are untouched.
import { defineConfig } from "@playwright/test"

const PORT = 5281

export default defineConfig({
  testDir: "./e2e",
  testMatch: /(shadowing-library|shell-editorial)\.e2e\.ts$/,
  timeout: 60_000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
  },
  webServer: {
    command: `corepack pnpm exec vite --host 127.0.0.1 --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}`,
    reuseExistingServer: false,
    timeout: 30_000,
    env: { VITE_ENABLE_SHADOWING_LIBRARY: "true" },
  },
})
