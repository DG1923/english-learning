import { defineConfig, mergeConfig } from "vite"
import base from "./vite.config.ts"

// S04 #64 live browser verification only. Distinct port and proxy target so it
// never collides with the fixture runner (5236/18033) or S03 (5173/8000).
// The backend is a local isolated-SQLite instance with a synthetic issuer.
export default mergeConfig(
  base,
  defineConfig({
    server: {
      port: 5262,
      strictPort: true,
      proxy: {
        "/api/v1": {
          target: "http://127.0.0.1:18062",
          changeOrigin: true,
          ws: true,
        },
      },
    },
  }),
)
