/** The demo's mark: a stepped Andean cross (our own drawing, not an institutional symbol) with a lit center. */
export function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className={className}>
      <path
        d="M9 2h6v4h3v3h4v6h-4v3h-3v4H9v-4H6v-3H2V9h4V6h3z"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="miter"
      />
      <rect x="10" y="10" width="4" height="4" className="fill-accent" />
    </svg>
  );
}
