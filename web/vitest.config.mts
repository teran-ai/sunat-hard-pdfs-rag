import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

/** Next imports an image as { src, width, height }; Vite as a bare URL. Give the tests the Next shape. */
const nextStaticImages = {
  name: "next-static-images",
  enforce: "pre" as const,
  load(id: string) {
    if (/\.(webp|png|jpe?g)$/.test(id))
      return `export default { src: ${JSON.stringify(id)}, width: 1, height: 1 };`;
  },
};

export default defineConfig({
  plugins: [react(), nextStaticImages],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
