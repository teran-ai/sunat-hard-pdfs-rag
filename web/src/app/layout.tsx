import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Martian_Mono, Onest } from "next/font/google";
import Link from "next/link";

import { site } from "@/shared/config/site";
import { getSiteData } from "@/shared/data";
import { Container, PregeneratedNotice } from "@/shared/ui";
import { BrandMark } from "@/shared/ui/BrandMark";
import { Logo } from "@/shared/ui/Logo";
import { SiteFooter } from "@/shared/ui/SiteFooter";
import { SiteNav } from "@/shared/ui/SiteNav";
import { ThemeScript } from "@/shared/ui/ThemeScript";
import { ThemeToggle } from "@/shared/ui/ThemeToggle";

import "./globals.css";

// Display and big figures: Bricolage Grotesque, with its optical sizes. Reading and UI: Onest.
// What the OCR read, data and citations: Martian Mono, narrowed a little (globals.css).
const display = Bricolage_Grotesque({
  variable: "--font-display-face",
  subsets: ["latin"],
  axes: ["opsz"],
  display: "swap",
});
const sans = Onest({ variable: "--font-sans-face", subsets: ["latin"], display: "swap" });
const mono = Martian_Mono({
  variable: "--font-mono-face",
  subsets: ["latin"],
  axes: ["wdth"],
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: { default: site.name, template: `%s · ${site.shortName}` },
  description: site.description,
  // No title or description here: each page shares its own. The image is app/opengraph-image.png.
  openGraph: { siteName: site.name, locale: "es_PE", type: "website" },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  themeColor: "#060b0c",
  colorScheme: "dark light",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  const { meta } = getSiteData();
  return (
    <html
      lang="es"
      className={`${display.variable} ${sans.variable} ${mono.variable} antialiased`}
      // the inline script may set data-theme before React hydrates
      suppressHydrationWarning
    >
      <head>
        <ThemeScript />
      </head>
      <body className="bg-bg text-fg flex min-h-dvh flex-col font-sans">
        <a
          href="#contenido"
          className="bg-accent text-accent-fg sr-only z-50 rounded px-3 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
        >
          Saltar al contenido
        </a>
        <header
          id="top"
          className="border-line/70 bg-bg/90 sticky top-0 z-40 border-b backdrop-blur-md"
        >
          <Container className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
            <Link href="/" className="group flex items-center gap-2.5">
              <BrandMark className="text-fg size-7 transition-transform duration-500 group-hover:rotate-90" />
              <span className="leading-tight">
                <span className="block text-sm font-semibold tracking-tight">{site.shortName}</span>
                <span className="text-muted mt-0.5 flex items-center gap-1.5 text-[0.625rem]">
                  por <Logo variant="wordmark" title="TERÁN" className="text-fg h-2.5 w-auto" />
                </span>
              </span>
            </Link>
            <div className="order-3 -mx-2 w-full [scrollbar-width:none] overflow-x-auto sm:order-2 sm:mx-0 sm:w-auto">
              <SiteNav />
            </div>
            <div className="order-2 sm:order-3">
              <ThemeToggle />
            </div>
          </Container>
          <PregeneratedNotice />
        </header>
        <main id="contenido" className="flex-1 pb-24">
          {children}
        </main>
        <SiteFooter generatedOn={meta.generated_on} commit={meta.commit} />
      </body>
    </html>
  );
}
