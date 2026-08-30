import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" keeps relative asset paths so the site works on GitHub Pages
// sub-paths and on file preview without extra configuration.
export default defineConfig({
  base: "./",
  plugins: [react()],
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
