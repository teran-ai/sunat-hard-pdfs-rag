import "server-only";

import { join } from "node:path";

import { readSiteData, type SiteData } from "./load";

export type { SiteData } from "./load";
export * from "./schema";

// next build runs from web/ (locally and on Vercel with Root Directory = web)
const DATA_DIR = join(process.cwd(), "data");

let cache: SiteData | undefined;

/** The validated data, read once per build. Server Components only: the import of server-only enforces it. */
export function getSiteData(): SiteData {
  cache ??= readSiteData(DATA_DIR);
  return cache;
}
