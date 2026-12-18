"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

import { nav } from "@/shared/config/site";

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href.replace(/\/$/, ""));
}

/** Main navigation. Client only to mark the current page (aria-current) and, on a phone, to bring it into view. */
export function SiteNav() {
  const pathname = usePathname();
  const ref = useRef<HTMLElement>(null);

  // The links scroll sideways inside their parent when they do not fit. Only that box moves, never the page.
  useEffect(() => {
    const scroller = ref.current?.parentElement;
    const current = ref.current?.querySelector("[aria-current]");
    if (!scroller || !current) return;
    const box = scroller.getBoundingClientRect();
    const link = current.getBoundingClientRect();
    scroller.scrollLeft += link.left + link.width / 2 - (box.left + box.width / 2);
  }, [pathname]);

  return (
    <nav ref={ref} aria-label="Principal">
      <ul className="flex gap-x-0.5 text-[0.78rem] whitespace-nowrap sm:gap-x-1 sm:text-sm">
        {nav.map((item) => {
          const active = isActive(pathname, item.href);
          return (
            <li key={item.href}>
              <Link
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={
                  active
                    ? "text-fg decoration-accent block rounded-full px-1.5 py-1.5 font-medium underline decoration-2 underline-offset-[6px] sm:px-3"
                    : "text-muted hover:bg-sunken hover:text-fg block rounded-full px-1.5 py-1.5 transition-colors sm:px-3"
                }
              >
                {item.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
