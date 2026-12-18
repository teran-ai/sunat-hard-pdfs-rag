import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Vitest runs without globals, so Testing Library cannot register its automatic cleanup.
afterEach(cleanup);

// jsdom has no IntersectionObserver. Nothing scrolls in a test, so it never fires and CountUp keeps its final value.
globalThis.IntersectionObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
} as unknown as typeof IntersectionObserver;
