"use client";

import { useEffect, useRef, type ReactNode } from "react";

/**
 * Holds the CSS animations inside until the block scrolls into view, so a story told on load is not over before a
 * phone reaches it. Without JavaScript nothing is held: the animations play on load and end in their final frame.
 * Styles: `[data-held]` in globals.css.
 */
export function PlayOnView({ children, className }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          delete el.dataset.held;
          io.disconnect();
        } else {
          el.dataset.held = "";
        }
      },
      { threshold: 0.35 },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <div ref={ref} className={className}>
      {children}
    </div>
  );
}
