import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, Sora, Syne } from "next/font/google";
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

// Display: Syne, the TERÁN brand's title face. Reading, UI and figures: Sora (geometric, tech tone).
// Data and citations: IBM Plex Mono.
const display = Syne({ variable: "--font-display-face", subsets: ["latin"], weight: ["600", "700"], display: "swap" });
const sans = Sora({ variable: "--font-sans-face", subsets: ["latin"], display: "swap" });
const mono = IBM_Plex_Mono({ variable: "--font-mono-face", subsets: ["latin"], weight: ["400", "500"] });

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: { default: site.name, template: `%s · ${site.shortName}` },
  description: site.description,
  // No title or description here: each page shares its own. The image is app/opengraph-image.png.
  openGraph: { siteName: site.name, locale: "es_PE", type: "website" },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  themeColor: "#0b1624",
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
      <body className="flex min-h-dvh flex-col bg-bg font-sans text-fg">
        <a
          href="#contenido"
          className="sr-only z-50 rounded bg-accent px-3 py-2 text-accent-fg focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
        >
          Saltar al contenido
        </a>
        <header id="top" className="sticky top-0 z-40 border-b border-line/70 bg-bg/90 backdrop-blur-md">
          <Container className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
            <Link href="/" className="group flex items-center gap-2.5">
              <BrandMark className="size-7 text-fg transition-transform duration-500 group-hover:rotate-90" />
              <span className="leading-tight">
                <span className="block text-sm font-semibold tracking-tight">{site.shortName}</span>
                <span className="mt-0.5 flex items-center gap-1.5 text-[0.625rem] text-muted">
                  por <Logo variant="wordmark" title="TERÁN" className="h-2.5 w-auto text-fg" />
                </span>
              </span>
            </Link>
            <div className="order-3 -mx-2 w-full overflow-x-auto [scrollbar-width:none] sm:order-2 sm:mx-0 sm:w-auto">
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
