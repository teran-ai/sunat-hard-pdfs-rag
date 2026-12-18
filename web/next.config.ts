import type { NextConfig } from "next";

// Static export (docs/plan-web-site.md): `next build` writes plain HTML/CSS/JS to out/, no server at runtime.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true, // /preguntas/dev-11/ → out/preguntas/dev-11/index.html, served as-is by any static host
  images: { unoptimized: true }, // the default image loader needs a server
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
