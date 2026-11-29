import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Keep asset URLs relative to the canvas entry point.
export default defineConfig({
  base: "./",
  plugins: [react()],
  server: { proxy: { "/api": { target: "http://127.0.0.1:4188", changeOrigin: true } } },
  build: {
    outDir: "dist",
    sourcemap: false,
    rollupOptions: { input: { canvas: "canvas.html" } },
  },
});
