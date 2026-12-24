import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwind()],
  server: {
    host: "127.0.0.1",
    port: Number(process.env.TWIN_WEB_PORT || 5173),
    strictPort: true,
    cors: false,
    headers: {
      "X-Content-Type-Options": "nosniff",
      "X-Frame-Options": "DENY",
      "Referrer-Policy": "no-referrer",
      "Content-Security-Policy":
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:" +
        (process.env.TWIN_WEB_PORT || 5173) +
        " ws://localhost:" +
        (process.env.TWIN_WEB_PORT || 5173),
    },
    proxy: {
      "/api": "http://127.0.0.1:" + (process.env.TWIN_API_PORT || 8000),
    },
  },
});
