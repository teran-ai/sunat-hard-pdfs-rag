"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { nav } from "@/shared/config/site";

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href.replace(/\/$/, ""));
}

/** Main navigation. Client only to mark the current page (aria-current). */
export function SiteNav() {
  const pathname = usePathname();
  return (
    <nav aria-label="Principal">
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
                    ? "block rounded-full px-1.5 py-1.5 sm:px-3 font-medium text-fg underline decoration-accent decoration-2 underline-offset-[6px]"
                    : "block rounded-full px-1.5 py-1.5 sm:px-3 text-muted transition-colors hover:bg-sunken hover:text-fg"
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
