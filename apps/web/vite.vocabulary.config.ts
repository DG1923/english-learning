import { defineConfig, mergeConfig } from "vite"
import base from "./vite.config.ts"

// Local-only S04 verification server. It stays on its own port and proxy target
// so S03 can keep 5173/8000 and no verification request can reach production.
export default mergeConfig(
  base,
  defineConfig({
    server: {
      port: 5236,
      strictPort: true,
      proxy: {
        "/api/v1": {
          target: "http://127.0.0.1:18033",
          changeOrigin: true,
          ws: true,
        },
      },
    },
  }),
)
