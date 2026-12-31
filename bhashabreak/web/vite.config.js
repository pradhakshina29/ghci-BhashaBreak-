import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const server = "http://127.0.0.1:8765"; // python app/server.py, for the live checks

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  server: { proxy: { "/api": server, "/check": server } },
  build: { chunkSizeWarningLimit: 2500 },
});
