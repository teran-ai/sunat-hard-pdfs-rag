import type { ReactNode } from "react";

import { inlineParts, passageBlocks } from "@/shared/lib/passages";
import { answerBlocks, splitCitations } from "@/shared/lib/text";

import { cx } from "./index";

/** A line of text with its footnote marks as small superscripts, never raw, and **bold** as <strong>. */
export function Inline({ text }: { text: string }) {
  return inlineParts(text).map((part, i): ReactNode => {
    if (part.kind === "note") {
      return (
        <sup key={i} className="text-bronze mx-0.5 font-mono text-[0.65em] leading-none">
          <span className="sr-only"> nota </span>
          {part.text}
        </sup>
      );
    }
    return part.kind === "strong" ? (
      <strong key={i}>{part.text}</strong>
    ) : (
      <span key={i}>{part.text}</span>
    );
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
          <div
            key={i}
            role="region"
            aria-label="Tabla del fragmento"
            tabIndex={0}
            className="overflow-x-auto"
          >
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

type CitationRef = { citation: string; chunk_id: string };

/** Answer of the system. With `refs` and `href`, each citation links to its fragment. */
export function AnswerText({
  text,
  refs = [],
  href,
}: {
  text: string;
  refs?: CitationRef[];
  href?: (chunkId: string) => string;
}) {
  const line = (s: string) =>
    splitCitations(s, href ? refs : []).map((part, i) =>
      part.chunkId && href ? (
        <a
          key={i}
          href={href(part.chunkId)}
          className="bg-accent-soft text-accent ring-accent/30 hover:ring-accent mx-0.5 rounded-md box-decoration-clone px-1.5 py-0.5 font-mono text-[0.8em] ring-1 transition"
        >
          {part.text}
        </a>
      ) : (
        <Inline key={i} text={part.text} />
      ),
    );
  return (
    <div className="space-y-3 leading-relaxed break-words">
      {answerBlocks(text).map((b, i) =>
        b.kind === "paragraph" ? (
          <p
            key={i}
            // the closing notice is added by the code, after the model's text
            className={cx(
              b.text.startsWith("Información referencial") &&
                "border-line text-muted border-t pt-3 text-sm",
            )}
          >
            {line(b.text)}
          </p>
        ) : (
          <ul key={i} className="space-y-2">
            {b.items.map((item, j) => (
              <li key={j} className={cx("relative", item.depth ? "ml-5 pl-5" : "pl-5")}>
                {item.num ? (
                  <span className="text-bronze absolute left-0 font-mono text-[0.85em]">
                    {item.num}.
                  </span>
                ) : (
                  <span
                    aria-hidden="true"
                    className={cx(
                      "absolute top-[0.65em] left-0 size-1.5 rounded-full",
                      item.depth ? "bg-line-strong" : "bg-accent",
                    )}
                  />
                )}
                {line(item.text)}
              </li>
            ))}
          </ul>
        ),
      )}
    </div>
  );
}
