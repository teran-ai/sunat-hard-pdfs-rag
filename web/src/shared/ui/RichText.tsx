import type { ReactNode } from "react";

import { inlineParts, passageBlocks } from "@/shared/lib/passages";

/** A line of text with its footnote marks as small superscripts, never raw, and **bold** as <strong>. */
export function Inline({ text }: { text: string }) {
  return inlineParts(text).map((part, i): ReactNode => {
    if (part.kind === "note") {
      return (
        <sup key={i} className="text-bronze ml-px font-mono text-[0.65em] leading-none">
          <span className="sr-only"> nota </span>
          {part.text}
        </sup>
      );
    }
    return part.kind === "strong" ? <strong key={i}>{part.text}</strong> : <span key={i}>{part.text}</span>;
  });
}

/** Text of a retrieved fragment: paragraphs, real tables (they scroll on their own) and footnotes at the end. */
export function PassageText({ text }: { text: string }) {
  return (
    <div className="grid gap-2 text-sm leading-relaxed break-words">
      {passageBlocks(text).map((b, i) => {
        if (b.kind === "paragraph") {
          return (
            <p key={i}>
              <Inline text={b.text} />
            </p>
          );
        }
        if (b.kind === "note") {
          return (
            <p key={i} className="border-line text-muted border-t pt-2 text-xs">
              <Inline text={`[^${b.mark}]`} /> <Inline text={b.text} />
            </p>
          );
        }
        return (
          <div key={i} role="region" aria-label="Tabla del fragmento" tabIndex={0} className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr>
                  {b.head.map((c, j) => (
                    <th
                      key={j}
                      scope="col"
                      className="border-line bg-sunken border px-2.5 py-1.5 align-bottom font-medium"
                    >
                      <Inline text={c} />
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {b.rows.map((row, r) => (
                  <tr key={r}>
                    {row.map((c, j) => (
                      <td key={j} className="border-line border px-2.5 py-1.5 align-top">
                        <Inline text={c} />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
}
