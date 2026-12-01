"use client";
import { useState } from "react";
import { BookOpenCheck, FileText, RotateCw } from "lucide-react";
import type { Deck } from "@/lib/model";
import { Button } from "./ui/button";
const statuses = [
  "Supported",
  "Partially Supported",
  "Needs Review",
  "Conflicting",
  "Unsupported",
];
export default function EvidencePanel({
  deck,
  busy,
  verify,
  go,
}: {
  deck: Deck;
  busy: boolean;
  verify: () => void;
  go: (i: number) => void;
}) {
  const [filter, setFilter] = useState("All claims");
  const rows = deck.verification.filter(
    (e) => filter === "All claims" || filter === e.status,
  );
  return (
    <>
      <div className="panel">
        <div className="flex-head">
          <div>
            <div className="eyebrow">
              <BookOpenCheck size={16} /> SOURCE VERIFICATION
            </div>
            <h2>{deck.verification.length} claims analyzed</h2>
          </div>
          <Button disabled={busy} variant="secondary" onClick={verify}>
            <RotateCw size={16} />
            Run verification
          </Button>
        </div>
        <p>
          Evidence reflects the uploaded source. Automated checks cannot
          guarantee factual correctness.
        </p>
        <div className="status-grid">
          {statuses.map((s) => (
            <button
              key={s}
              aria-pressed={filter === s}
              onClick={() => setFilter(filter === s ? "All claims" : s)}
            >
              <strong>
                {deck.verification.filter((e) => e.status === s).length}
              </strong>
              {s}
            </button>
          ))}
        </div>
      </div>
      <div className="flex-head">
        <h2>Claim evidence</h2>
        <select
          aria-label="Filter claims"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          {["All claims", ...statuses].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </div>
      {rows.map((e, i) => (
        <article className="panel evidence" key={i}>
          <div className="flex-head">
            <button
              className="text-link"
              onClick={() => go(e.slide_number - 1)}
            >
              Slide {e.slide_number}
            </button>
            <span
              className={
                "status status-" + e.status.split(" ").join("-").toLowerCase()
              }
            >
              {e.status}
            </span>
          </div>
          <h3>{e.claim}</h3>
          {e.excerpt && (
            <blockquote>
              {e.excerpt}
              <cite>
                <FileText size={14} />
                {deck.document.name} · {e.section}
              </cite>
            </blockquote>
          )}
          <p>{e.explanation}</p>
          <small>{e.method}</small>
        </article>
      ))}
      {rows.length === 0 && (
        <div className="panel empty">No claims in this category.</div>
      )}
    </>
  );
}
