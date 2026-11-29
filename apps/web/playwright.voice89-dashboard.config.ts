import { defineConfig } from "@playwright/test"

// Dedicated S08 dashboard runners. Two fresh processes, never the demo ports
// 5252/8028/8118 or 5496/8496/9496, and never a reused server.
const flagsOn = process.env.VOICE89_FLAGS === "on"
const port = flagsOn ? 5631 : 5632

export default defineConfig({
  testDir: "./e2e",
  testMatch: "**/dashboard.e2e.ts",
  grep: flagsOn ? /flags on/ : /flags off/,
  timeout: 60_000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    viewport: { width: 390, height: 844 },
    trace: "retain-on-failure",
  },
  webServer: {
    command: `corepack pnpm exec vite --host 127.0.0.1 --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}`,
    reuseExistingServer: false,
    timeout: 60_000,
    env: flagsOn
      ? { VITE_ENABLE_VOCABULARY: "true", VITE_ENABLE_SHADOWING_LIBRARY: "true" }
      : { VITE_ENABLE_VOCABULARY: "", VITE_ENABLE_SHADOWING_LIBRARY: "" },
  },
})
