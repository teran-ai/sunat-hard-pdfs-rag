"use client";

import { THEME_STORAGE_KEY } from "@/shared/config/theme";

const html = `try{if(localStorage.getItem("${THEME_STORAGE_KEY}")==="light")document.documentElement.dataset.theme="light"}catch(e){}`;

/**
 * Runs in <head> before the first paint, so a saved light theme never flashes dark. Dark needs no attribute.
 * The browser only runs the script of the HTML document; when React renders it again on the client (hot reload) it is
 * inert text, which also avoids React's "script tag" warning. Pattern from the Next.js guide
 * "Preventing flash before hydration".
 */
export function ThemeScript() {
  return (
    <script
      type={typeof window === "undefined" ? "text/javascript" : "text/plain"}
      suppressHydrationWarning
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
