"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Download,
  FileText,
  FolderOpen,
  Layers3,
  Plus,
  Presentation,
  Upload,
} from "lucide-react";
import { api, message } from "@/lib/api";
import { date, type Doc, type Meta } from "@/lib/model";
import Shell, { Alert } from "./Shell";
import { Button } from "./ui/button";
import SampleCards from "./SampleCards";

export default function Dashboard({
  documentsOnly = false,
}: {
  documentsOnly?: boolean;
}) {
  const [decks, setDecks] = useState<Meta[]>([]),
    [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState(""),
    [ready, setReady] = useState(false);
  useEffect(() => {
    Promise.all([api<Meta[]>("presentations"), api<Doc[]>("documents")])
      .then(([d, s]) => {
        setDecks(d);
        setDocs(s);
        setReady(true);
      })
      .catch((e) => setError(message(e)));
  }, []);
  return (
    <Shell>
      <div className="page-title">
        <div>
          <p className="eyebrow">WORKSPACE</p>
          <h1>
            {documentsOnly ? "Source documents" : "Presentation dashboard"}
          </h1>
        </div>
        <Button asChild>
          <Link href="/create">
            <Upload size={16} />
            Upload document
          </Link>
        </Button>
      </div>
      <Alert text={error} />
      {!ready && !error && <p role="status">Loading workspace…</p>}
      {ready &&
        (documentsOnly ? (
          <section className="panel">
            <h2>Document library</h2>
            {!docs.length && (
              <p>
                Your uploaded documents and imported samples will appear here.
              </p>
            )}
            {docs.map((d) => (
              <div className="record" key={d.id}>
                <FileText />
                <div>
                  <strong>{d.title}</strong>
                  <small>
                    {d.name} · {d.sample ? "Sample report" : "Private upload"} ·{" "}
                    {date(d.created_at)}
                  </small>
                </div>
                <a
                  className="icon-btn"
                  aria-label={"Download " + d.name}
                  href={"/api/documents/" + d.id + "/original"}
                >
                  <Download size={16} />
                </a>
                <Link className="text-link" href={"/create?document=" + d.id}>
                  Create deck
                </Link>
              </div>
            ))}
          </section>
        ) : (
          <>
            <div className="stats">
              {[
                [Presentation, decks.length, "Presentations"],
                [FolderOpen, docs.length, "Source documents"],
                [
                  Layers3,
                  decks.reduce((n, d) => n + d.slide_count, 0),
                  "Slides created",
                ],
              ].map(([ic, n, t]) => {
                const Icon = ic as typeof Layers3;
                return (
                  <div key={String(t)}>
                    <Icon size={20} />
                    <strong>{String(n)}</strong>
                    <span>{String(t)}</span>
                  </div>
                );
              })}
            </div>
            <section className="panel">
              <h2>Recent presentations</h2>
              {decks.length ? (
                decks.map((d) => (
                  <Link className="record" key={d.id} href={"/decks/" + d.id}>
                    <span className="item-icon">
                      <Presentation />
                    </span>
                    <div>
                      <strong>{d.title}</strong>
                      <small>
                        {d.slide_count} slides · {d.theme} ·{" "}
                        {date(d.updated_at)}
                      </small>
                    </div>
                    <span className="tag">Saved</span>
                  </Link>
                ))
              ) : (
                <div className="empty">
                  <Presentation size={28} />
                  <h3>Create your first presentation</h3>
                  <p>Start with a document or choose a sample report below.</p>
                  <Button asChild variant="secondary">
                    <Link href="/create">
                      <Plus size={16} />
                      Create presentation
                    </Link>
                  </Button>
                </div>
              )}
            </section>
            <h2 className="block-title">Sample reports</h2>
            <SampleCards />
          </>
        ))}
    </Shell>
  );
}
