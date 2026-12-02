"use client";
import { useEffect, useRef, useState } from "react";
import {
  Check,
  FileText,
  FileUp,
  Layers3,
  ListTree,
  LoaderCircle,
  Sparkles,
} from "lucide-react";
import { api, message, workspace } from "@/lib/api";
import {
  layouts,
  samples,
  themes,
  type Deck,
  type Doc,
  type Outline,
  type Theme,
} from "@/lib/model";
import Shell, { Alert } from "./Shell";
import { Button } from "./ui/button";

export default function Create({
  sample,
  documentId,
}: {
  sample?: string;
  documentId?: string;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [doc, setDoc] = useState<Doc | null>(null),
    [title, setTitle] = useState(""),
    [theme, setTheme] = useState<Theme>("Professional");
  const [audience, setAudience] = useState("General audience"),
    [purpose, setPurpose] = useState("Briefing"),
    [count, setCount] = useState(8);
  const [outline, setOutline] = useState<Outline[]>([]),
    [engine, setEngine] = useState(""),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [progress, setProgress] = useState(0),
    [drag, setDrag] = useState(false);
  function accept(d: Doc) {
    setDoc(d);
    setTitle(d.title);
    setOutline([]);
    setError("");
  }
  useEffect(() => {
    let live = true;
    if (!sample && !documentId) return;
    setBusy("Opening document…");
    const req = documentId
      ? api<Doc>("documents/" + documentId)
      : api<Doc>("samples/" + sample, "POST");
    req
      .then((d) => {
        if (live) accept(d);
      })
      .catch((e) => {
        if (live) setError(message(e));
      })
      .finally(() => {
        if (live) setBusy("");
      });
    return () => {
      live = false;
    };
  }, [sample, documentId]);
  async function upload(file?: File) {
    if (!file || busy) return;
    if (
      !/\.(txt|pdf|docx)$/i.test(file.name) ||
      file.size > 8 * 1024 * 1024 ||
      !file.size
    ) {
      setError("Choose a nonempty PDF, DOCX or TXT file up to 8 MB.");
      return;
    }
    setBusy("Uploading document…");
    setError("");
    setProgress(0);
    try {
      await workspace();
      const data = new FormData();
      data.append("file", file);
      const d = await new Promise<Doc>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/documents/upload");
        xhr.setRequestHeader("X-ProofDeck", "studio");
        xhr.responseType = "json";
        xhr.upload.onprogress = (e) => {
          if (e.lengthComputable) {
            const p = Math.round((e.loaded * 100) / e.total);
            setProgress(p);
            if (p === 100) setBusy("Extracting source passages…");
          }
        };
        xhr.onload = () =>
          xhr.status === 201
            ? resolve(xhr.response)
            : reject(new Error(xhr.response?.detail || "Upload failed."));
        xhr.onerror = () =>
          reject(new Error("Connection interrupted during upload."));
        xhr.send(data);
      });
      accept(d);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  }
  async function generate(stage: "outline" | "slides") {
    if (!doc || !title.trim()) return;
    setBusy(
      stage === "outline"
        ? "Preparing outline…"
        : "Building and verifying slides…",
    );
    setError("");
    const config = {
      document_id: doc.id,
      title,
      theme,
      audience,
      purpose,
      slide_count: count,
    };
    try {
      if (stage === "outline") {
        const result = await api<{ outline: Outline[]; engine: string }>(
          "presentations/generate-outline",
          "POST",
          config,
        );
        setOutline(result.outline);
        setEngine(result.engine);
      } else {
        const deck = await api<Deck>("presentations/generate", "POST", {
          ...config,
          outline,
        });
        // A document navigation lets browser Back/Forward honor beforeunload in the editor.
        window.location.assign("/decks/" + deck.id);
      }
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  }
  return (
    <Shell>
      <div className="page-title">
        <div>
          <div className="eyebrow">
            <Layers3 size={15} /> PRESENTATION STUDIO
          </div>
          <h1>Create presentation</h1>
        </div>
      </div>
      <div className="stage-line">
        {["Source document", "Configuration", "Outline"].map((s, i) => (
          <span
            className={
              i === (outline.length ? 2 : doc ? 1 : 0) ? "current" : ""
            }
            key={s}
          >
            {i + 1}. {s}
          </span>
        ))}
      </div>
      <Alert text={error} />
      {busy && (
        <div role="status" className="notice">
          <LoaderCircle className="spin" size={16} />
          {busy}
          {busy.startsWith("Uploading") && progress + "%"}
        </div>
      )}
      {!doc ? (
        <section className="panel">
          <h2>Select a source</h2>
          <button
            disabled={!!busy}
            className={"dropzone " + (drag ? "drag" : "")}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              void upload(e.dataTransfer.files[0]);
            }}
            onClick={() => input.current?.click()}
          >
            <span className="item-icon">
              <FileUp />
            </span>
            <strong>Drop your document here or browse files</strong>
            <span>PDF, DOCX or UTF-8 TXT · up to 8 MB</span>
          </button>
          <p>Private uploads use local generation by default. If the host enables OpenAI, document text is sent to OpenAI for processing.</p>
          <input
            ref={input}
            type="file"
            hidden
            accept=".pdf,.docx,.txt"
            aria-label="Source file"
            onChange={(e) => void upload(e.target.files?.[0])}
          />
          <h3 className="block-title">Try a sample report</h3>
          {samples.map((s) => (
            <button
              className="sample-row"
              disabled={!!busy}
              key={s.slug}
              onClick={async () => {
                setBusy("Opening sample…");
                setError("");
                try {
                  accept(await api<Doc>("samples/" + s.slug, "POST"));
                } catch (e) {
                  setError(message(e));
                } finally {
                  setBusy("");
                }
              }}
            >
              <FileText size={18} />
              {s.title}
              <span>Sample</span>
            </button>
          ))}
        </section>
      ) : (
        <>
          <div className="panel doc-summary">
            <FileText />
            <div>
              <small>
                {doc.sample
                  ? "SAMPLE DOCUMENT · DETERMINISTIC DEMO"
                  : "PRIVATE SOURCE DOCUMENT"}
              </small>
              <h3>{doc.name}</h3>
              <p>{doc.summary}</p>
            </div>
            <button
              disabled={!!busy}
              onClick={() => {
                setDoc(null);
                setOutline([]);
              }}
              className="text-link"
            >
              Change
            </button>
          </div>
          {!outline.length ? (
            <section className="panel">
              <h2>Presentation settings</h2>
              <label>
                Presentation title
                <input
                  value={title}
                  maxLength={160}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </label>
              <div className="form-row">
                <label>
                  Audience
                  <select
                    value={audience}
                    onChange={(e) => setAudience(e.target.value)}
                  >
                    {[
                      "General audience",
                      "Leadership team",
                      "Researchers",
                      "Customers",
                      "Students",
                    ].map((o) => (
                      <option key={o}>{o}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Purpose
                  <select
                    value={purpose}
                    onChange={(e) => setPurpose(e.target.value)}
                  >
                    {[
                      "Briefing",
                      "Research summary",
                      "Performance review",
                      "Teaching presentation",
                    ].map((o) => (
                      <option key={o}>{o}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Slide count
                  <select
                    value={count}
                    onChange={(e) => setCount(Number(e.target.value))}
                  >
                    {[8, 9, 10, 11, 12].map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </label>
              </div>
              <fieldset>
                <legend>Presentation theme</legend>
                <div className="theme-grid">
                  {themes.map((t, i) => (
                    <button
                      disabled={!!busy}
                      key={t}
                      className={
                        "theme-choice theme-" +
                        i +
                        (theme === t ? " selected" : "")
                      }
                      onClick={() => setTheme(t)}
                      aria-pressed={theme === t}
                    >
                      <span className="theme-swatch">Aa</span>
                      {t}
                      {t === theme && <Check size={15} />}
                    </button>
                  ))}
                </div>
              </fieldset>
              <Button
                disabled={!!busy || !title.trim()}
                onClick={() => generate("outline")}
              >
                <ListTree size={17} />
                Generate outline
              </Button>
            </section>
          ) : (
            <section className="panel">
              <div className="flex-head">
                <div>
                  <h2>Review your outline</h2>
                  <small>
                    {outline.length} slides · {theme} · {engine}
                  </small>
                </div>
                <button
                  className="text-link"
                  disabled={!!busy}
                  onClick={() => setOutline([])}
                >
                  Edit settings
                </button>
              </div>
              {outline.map((o, i) => (
                <div className="outline-row" key={i}>
                  <span>{String(i + 1).padStart(2, "0")}</span>
                  <input
                    aria-label={"Outline title " + (i + 1)}
                    value={o.title}
                    maxLength={160}
                    onChange={(e) =>
                      setOutline(
                        outline.map((v, j) =>
                          i === j ? { ...v, title: e.target.value } : v,
                        ),
                      )
                    }
                  />
                  <select
                    aria-label={"Outline layout " + (i + 1)}
                    value={o.layout}
                    onChange={(e) =>
                      setOutline(
                        outline.map((v, j) =>
                          i === j
                            ? {
                                ...v,
                                layout: e.target.value as Outline["layout"],
                              }
                            : v,
                        ),
                      )
                    }
                  >
                    {layouts.map((l) => (
                      <option key={l}>{l}</option>
                    ))}
                  </select>
                </div>
              ))}
              <Button
                disabled={!!busy || outline.some((o) => !o.title.trim())}
                onClick={() => generate("slides")}
              >
                <Sparkles size={17} />
                Generate slides
              </Button>
            </section>
          )}
        </>
      )}
    </Shell>
  );
}
