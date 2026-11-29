import path from "node:path"
import { fileURLToPath } from "node:url"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

const rootDir = path.dirname(fileURLToPath(import.meta.url))

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(rootDir, "./src"),
    },
  },
  server: {
    allowedHosts: [".ts.net"],
    proxy: {
      // LiveKit room signaling; WebRTC media uses the private tailnet ICE route.
      "/rtc": {
        target: "http://127.0.0.1:7880",
        changeOrigin: true,
        ws: true,
      },
      // Backend serves /api/v1/* with prefix: forward as-is.
      "/api/v1": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        ws: true,
      },
      // Backend serves /voice/* and /livekit/* WITHOUT prefix:
      // strip the leading /api (mirrors nginx.conf in production).
      "^/api/(voice|livekit)(/.*)?$": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        ws: true,
        rewrite: (path: string) => path.replace(/^\/api/, ""),
      },
    },
  },
})
