// Layer 1 S09 #86 required-race + regression verification. Fresh ports only:
// 5391 (races, flag on), 5392 (revisit, flag on), 5393 (flag unset),
// 5394 (flag false). Never touches user demo 5252/8028/8118, Layer 1 demo
// 5291/8291/9291, Layer 2 5286/8186/9186, L2 recheck 5386-5388/8386-8388/
// 9386-9388, or the prior follow-up 5292/5293. Every API call is answered by
// a page-local stub; no shared backend is started.
import { defineConfig } from "@playwright/test"

const RACES = 5391
const REVISIT = 5392
const UNSET = 5393
const FALSE = 5394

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
      name: "races-flag-on",
      testMatch: /shadowing-library-races\.e2e\.ts$/,
      use: { baseURL: `http://127.0.0.1:${RACES}` },
    },
    {
      name: "revisit-flag-on",
      testMatch: /shadowing-library-revisit\.e2e\.ts$/,
      use: { baseURL: `http://127.0.0.1:${REVISIT}` },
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
    webServer(RACES, { VITE_ENABLE_SHADOWING_LIBRARY: "true" }),
    webServer(REVISIT, { VITE_ENABLE_SHADOWING_LIBRARY: "true" }),
    webServer(UNSET, {}),
    webServer(FALSE, { VITE_ENABLE_SHADOWING_LIBRARY: "false" }),
  ],
})
