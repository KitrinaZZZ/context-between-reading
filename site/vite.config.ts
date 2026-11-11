import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" keeps relative asset paths so the site works on GitHub Pages
// sub-paths and on file preview without extra configuration.
export default defineConfig({
  base: "./",
  plugins: [react()],
  server: { proxy: { "/api": { target: "http://127.0.0.1:4188", changeOrigin: true } } },
  build: {
    outDir: "dist",
    sourcemap: false,
    rollupOptions: { input: { main: "index.html", canvas: "canvas.html" } },
  },
});
