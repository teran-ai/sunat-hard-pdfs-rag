import { ViewTransition, type ReactNode } from "react";

import { Container } from "./index";

/**
 * Wraps a page so client navigations fade/lift between pages (styles: `.page` in globals.css).
 * Goes in each page, not in the layout: enter/exit only fire for components that mount and unmount.
 */
export function PageTransition({ children }: { children: ReactNode }) {
  return (
    <ViewTransition enter="page" exit="page" default="none">
      <div>{children}</div>
    </ViewTransition>
  );
}

/** A regular page: transition + centered column. The home page uses PageTransition alone for its full-bleed hero. */
export function Page({ children }: { children: ReactNode }) {
  return (
    <PageTransition>
      <Container className="pt-12 sm:pt-16">{children}</Container>
    </PageTransition>
  );
}
