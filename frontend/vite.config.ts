import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// El frontend solo presenta; toda la matemática vive en el motor (FastAPI).
// En desarrollo, /api se redirige al backend para evitar CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
