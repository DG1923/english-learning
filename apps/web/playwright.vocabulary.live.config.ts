import { mkdirSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { defineConfig } from "@playwright/test"

// S04 #64 real integration runner: real backend, isolated file-backed SQLite,
// signed synthetic local issuer with two accounts, distinct free ports.
// Every secret below is a synthetic fixture value; nothing is deployed.
const DATA_DIR = join(tmpdir(), "s04-catalog-review-live")
mkdirSync(DATA_DIR, { recursive: true })
// A unique file per config load keeps each run isolated without deleting a
// database that a still-running backend may hold open on Windows.
const DB_PATH = join(
  DATA_DIR,
  `review-live-${Date.now()}-${process.pid}.db`,
).replaceAll("\\", "/")

// Separate ports from the 5251/8027/8117 reservation used by other workers.
const FRONTEND = "http://127.0.0.1:5262"
const ISSUER = "http://127.0.0.1:18162"
const REDIRECT_URI = `${FRONTEND}/api/v1/auth/callback`

export default defineConfig({
  testDir: "./e2e",
  testMatch: "**/vocabulary-review.e2e.ts",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  retries: 0,
  workers: 1,
  use: {
    baseURL: FRONTEND,
    viewport: { width: 390, height: 844 },
    trace: "retain-on-failure",
    launchOptions: {
      args: ["--autoplay-policy=no-user-gesture-required"],
    },
  },
  webServer: [
    {
      command:
        "uv --directory ../backend run python scripts/run_s04_vocabulary_test_issuer.py",
      url: `${ISSUER}/.well-known/openid-configuration`,
      reuseExistingServer: false,
      timeout: 90_000,
      env: {
        S04_ISSUER_URL: ISSUER,
        S04_ISSUER_PORT: "18162",
        S04_REDIRECT_URI: REDIRECT_URI,
      },
    },
    {
      command:
        "uv --directory ../backend run python -m uvicorn english_learning_api.api.main:app --host 127.0.0.1 --port 18062",
      url: "http://127.0.0.1:18062/api/v1/auth/config",
      reuseExistingServer: false,
      timeout: 90_000,
      env: {
        IDENTITY_ENABLED: "true",
        IDENTITY_ISSUER: ISSUER,
        IDENTITY_CLIENT_ID: "s01-app",
        IDENTITY_CLIENT_SECRET: "synthetic-fixture-secret",
        IDENTITY_REDIRECT_URI: REDIRECT_URI,
        IDENTITY_COOKIE_SECURE: "false",
        IDENTITY_COOKIE_SAMESITE: "lax",
        REVIEW_ENABLED: "true",
        DATABASE_URL: `sqlite:///${DB_PATH}`,
      },
    },
    {
      command:
        "corepack pnpm exec vite --config vite.vocabulary.live.config.ts --host 127.0.0.1 --port 5262 --strictPort",
      url: FRONTEND,
      reuseExistingServer: false,
      timeout: 90_000,
      env: {
        VITE_ENABLE_VOCABULARY: "true",
      },
    },
  ],
})
