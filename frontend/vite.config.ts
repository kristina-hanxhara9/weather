import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, type Plugin } from "vite";
import { examples } from "./dev/examples.ts";
import { APP_DESCRIPTION, APP_NAME } from "./src/config.ts";

/** Puts the app name into index.html, so src/config.ts stays the only place that holds it. */
const nameInHtml: Plugin = {
  name: "name-in-html",
  transformIndexHtml: (html) =>
    html.replaceAll("%APP_NAME%", APP_NAME).replaceAll("%APP_DESCRIPTION%", APP_DESCRIPTION),
};

const backend = { "/api": "http://127.0.0.1:8000" };

export default defineConfig(({ command, mode }) => {
  const useExamples = command === "serve" && mode === "examples";
  return {
    plugins: [react(), tailwindcss(), nameInHtml, useExamples && examples()],
    server: {
      proxy: useExamples ? undefined : backend,
      // The list of wind and hydro sites lives in the data folder, next to this one.
      fs: { allow: [".", "../data/power-sites.json"] },
    },
    preview: { proxy: backend },
    // The map library is large on purpose. It loads on its own, after the words are on screen.
    build: { chunkSizeWarningLimit: 1200 },
  };
});
