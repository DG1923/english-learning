// Layer 1 follow-up for UI #86. Fresh ports only: 5291 (flag on), 5292 (flag
// unset) and 5293 (flag "false"). User demo 5252/8028/8118 and Layer 2
// 5286/8186/9186 are never touched. Vite proxies are not used here: every API
// call in these browser cases is answered by a page-local stub.
import { defineConfig } from "@playwright/test"

const ENABLED = 5291
const UNSET = 5292
const FALSE = 5293

function webServer(port: number, env: Record<string, string>) {
  return {
    command: `corepack pnpm exec vite --host 127.0.0.1 --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}`,
    reuseExistingServer: false,
    timeout: 30_000,
    env,
  }
}

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  retries: 0,
  workers: 1,
  use: {
    viewport: { width: 390, height: 844 },
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "enabled",
      testMatch: /shadowing-library-revisit\.e2e\.ts$/,
      use: { baseURL: `http://127.0.0.1:${ENABLED}` },
    },
    {
      name: "disabled-unset",
      testMatch: /shadowing-library-disabled\.e2e\.ts$/,
      use: { baseURL: `http://127.0.0.1:${UNSET}` },
    },
    {
      name: "disabled-false",
      testMatch: /shadowing-library-disabled\.e2e\.ts$/,
      use: { baseURL: `http://127.0.0.1:${FALSE}` },
    },
  ],
  webServer: [
    webServer(ENABLED, { VITE_ENABLE_SHADOWING_LIBRARY: "true" }),
    webServer(UNSET, {}),
    webServer(FALSE, { VITE_ENABLE_SHADOWING_LIBRARY: "false" }),
  ],
})
