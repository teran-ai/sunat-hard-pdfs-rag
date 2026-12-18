// TERÁN brand marks, copied as-is from the portfolio (Portfolio/src/shared/ui/Logo.tsx, drawn from its public/brand SVGs).
// The dark parts follow `currentColor`; the accent (T arm and the accent mark) keeps the brand teal (--c-brand).

const SYMBOL = (
  <>
    <polygon points="440,343 757,343 757,808 672,714 672,452 540,452" />
    <polygon points="789,473 874,473 874,714 789,808" />
    <polygon className="fill-brand" points="789,343 1106,343 1006,452 789,452" />
  </>
);

const LETTERS = (
  <>
    <polygon points="128,543 595,543 595,591 405,591 405,925 318,925 318,591 128,591" />
    <polygon points="718,543 1026,543 1026,591 805,591 805,708 1003,708 1003,756 805,756 805,877 1037,877 1037,925 718,925" />
    <polygon points="1879,543 2087,925 1991,925 1863.6,691 1727,925 1656,925" />
    <polygon points="2214,543 2245,543 2536,787 2536,543 2598,543 2598,925 2567,925 2276,681 2276,925 2214,925" />
    <path
      fillRule="evenodd"
      d="M1192,543 L1390,543 A150,112 0 0 1 1540,655 A140,118 0 0 1 1440,768 L1568,925 L1464,925 L1278,731 L1278,925 L1192,925 Z M1278,591 L1350,591 A96,64 0 0 1 1446,655 A106,76 0 0 1 1340,731 L1278,731 Z"
    />
    <polygon
      className="fill-brand"
      points="1979,341 1979,416 1782,528 1782,453"
    />
  </>
);

const variants = {
  symbol: { viewBox: "440 343 666 465", content: SYMBOL },
  wordmark: { viewBox: "128 341 2470 584", content: LETTERS },
  lockup: {
    viewBox: "230 195 1880 380",
    content: (
      <>
        <g transform="translate(-115.851,-60.918) scale(0.787)">{SYMBOL}</g>
        <g transform="translate(810.571,25) scale(0.5)">{LETTERS}</g>
      </>
    ),
  },
  vertical: {
    viewBox: "185 255 1178 774",
    content: (
      <>
        <g transform="translate(1,-88)">{SYMBOL}</g>
        <g transform="translate(123.954,588.031) scale(0.47692)">{LETTERS}</g>
      </>
    ),
  },
} as const;

export type LogoProps = {
  variant?: keyof typeof variants;
  /** Accessible name. Omit for decorative use (the logo is then hidden from assistive tech). */
  title?: string;
  className?: string;
};

export function Logo({ variant = "lockup", title, className }: LogoProps) {
  const { viewBox, content } = variants[variant];
  return (
    <svg
      viewBox={viewBox}
      fill="currentColor"
      className={className}
      role={title ? "img" : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
      focusable="false"
    >
      {content}
    </svg>
  );
}
