/** Intent: Configure the dev server and the tests of the page. */

import { fileURLToPath } from "node:url"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vitest/config"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Why: the project folder holds only source files, so the cache goes to a different place.
  cacheDir: "/tmp/meetplan-vite",
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    // The page calls /api/... on its own address, and Vite sends the call to the API.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  test: {
    environment: "jsdom",
    // Why: this cache would go into the project folder, and the tests are fast without it.
    fsModuleCache: false,
    include: ["tests/**/*.test.{ts,tsx}"],
    setupFiles: ["tests/setup.ts"],
    // Why: the local day must differ from the UTC day, so a mix-up of the two shows in a test.
    env: { TZ: "Asia/Kolkata" },
    reporters: ["default", "junit"],
    outputFile: { junit: "../reports/web.xml" },
  },
})
