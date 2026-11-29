import { defineConfig, mergeConfig } from "vite"
import base from "./vite.config.ts"

// Layer 1 #86 follow-up manual review only. Fresh ports 5291/8291/9291;
// never touches user demo 5252/8028/8118 or Layer 2 5286/8186/9186.
export default mergeConfig(
  base,
  defineConfig({
    server: {
      port: 5291,
      strictPort: true,
      proxy: {
        "/api/v1": {
          target: "http://127.0.0.1:8291",
          changeOrigin: true,
          ws: true,
        },
      },
    },
  }),
)
