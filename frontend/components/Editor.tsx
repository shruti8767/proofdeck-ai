"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Info,
  Layers3,
  Plus,
  Save,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { api, download, message } from "@/lib/api";
import {
  date,
  layouts,
  themes,
  type Deck,
  type Doc,
  type Slide,
  type Theme,
} from "@/lib/model";
import Shell, { Alert } from "./Shell";
import { Button } from "./ui/button";
import SlidePreview from "./SlidePreview";
import EvidencePanel from "./EvidencePanel";

const blank = (): Slide => ({
  title: "Untitled slide",
  layout: "bullets",
  subtitle: "",
  content: [],
  notes: "",
  chart: null,
});
export default function Editor({ id }: { id: string }) {
  const [deck, setDeck] = useState<Deck | null>(null),
    [at, setAt] = useState(0),
    [tab, setTab] = useState("Editor");
  const [dirty, setDirty] = useState(false),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  const [source, setSource] = useState<Doc | null>(null);
  const [destination, setDestination] = useState("");
  const leaveDialog = useRef<HTMLDialogElement>(null);
  const leaving = useRef(false);
  const path = "presentations/" + id;
  useEffect(() => {
    api<Deck>(path)
      .then(setDeck)
      .catch((e) => setError(message(e)));
  }, [path]);
  useEffect(() => {
    // All entries into the editor are document loads. Keep exits document
    // loads too so native history traversal and refresh use the same guard.
    const follow = (event: MouseEvent) => {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      )
        return;
      const link =
        event.target instanceof Element
          ? event.target.closest("a[href]")
          : null;
      if (
        !(link instanceof HTMLAnchorElement) ||
        link.hasAttribute("download") ||
        (link.target && link.target !== "_self")
      )
        return;
      const url = new URL(link.href);
      if (
        url.origin !== location.origin ||
        url.pathname.startsWith("/api/") ||
        (url.pathname === location.pathname && url.search === location.search)
      )
        return;
      event.preventDefault();
      event.stopPropagation();
      if (busy) return;
      if (dirty) {
        setError("");
        setDestination(url.href);
        leaveDialog.current?.showModal();
      } else {
        window.location.assign(url.href);
      }
    };
    const restore = (e: PageTransitionEvent) => {
      if (e.persisted && leaving.current) window.location.reload();
    };
    const warn = (e: BeforeUnloadEvent) => {
      if (dirty && !leaving.current) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    document.addEventListener("click", follow, true);
    window.addEventListener("pageshow", restore);
    if (dirty) window.addEventListener("beforeunload", warn);
    return () => {
      document.removeEventListener("click", follow, true);
      window.removeEventListener("pageshow", restore);
      window.removeEventListener("beforeunload", warn);
    };
  }, [dirty, busy]);
  const save = useCallback(async () => {
    if (!deck) throw new Error("Presentation is loading.");
    if (!dirty) return deck;
    const slides = deck.slides.map(
      ({ id, title, layout, subtitle, content, chart, notes }) => ({
        id,
        title,
        layout,
        subtitle,
        content: content.map((x) => x.trim()).filter(Boolean),
        chart,
        notes,
      }),
    );
    for (const [index, slide] of slides.entries()) {
      if (!slide.title.trim())
        throw new Error(`Slide ${index + 1} needs a title.`);
      if (
        slide.content.length > 6 ||
        slide.content.some((line) => line.length > 300)
      ) {
        throw new Error(
          `Slide ${index + 1} supports up to six bullets of 300 characters each.`,
        );
      }
    }
    const updated = await api<Deck>(path, "PUT", {
      revision: deck.revision,
      title: deck.title,
      theme: deck.theme,
      slides,
    });
    setDeck(updated);
    setDirty(false);
    return updated;
  }, [deck, dirty, path]);
  async function action(label: string, fn: () => Promise<void>) {
    if (busy) return;
    setBusy(label);
    setError("");
    setNotice("");
    try {
      await fn();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy("");
    }
  }
  function change(data: Partial<Deck>) {
    if (deck) {
      setDeck({ ...deck, ...data });
      setDirty(true);
      setNotice("");
    }
  }
  function patch(s: Partial<Slide>) {
    if (deck)
      change({
        slides: deck.slides.map((v, i) => (i === at ? { ...v, ...s } : v)),
      });
  }
  function move(delta: number) {
    if (!deck) return;
    const to = at + delta;
    const rows = [...deck.slides];
    if (to < 0 || to >= rows.length) return;
    [rows[at], rows[to]] = [rows[to], rows[at]];
    change({ slides: rows });
    setAt(to);
  }
  async function switchTab(t: string) {
    await action("Opening " + t.toLowerCase() + "…", async () => {
      if (t !== "Editor") await save();
      setTab(t);
    });
  }
  const slide = deck?.slides[at];
  return (
    <Shell>
      <dialog
        ref={leaveDialog}
        aria-labelledby="leave-heading"
        className="panel leave-dialog"
        onCancel={(e) => {
          if (busy) e.preventDefault();
        }}
        onClose={() => setDestination("")}
      >
        <h2 id="leave-heading">Leave with unsaved changes?</h2>
        <p>Save your edits before leaving, or discard them.</p>
        {error && destination && <Alert text={error} />}
        <div className="actions">
          <Button
            variant="secondary"
            disabled={!!busy}
            onClick={() => leaveDialog.current?.close()}
          >
            Keep editing
          </Button>
          <Button
            variant="secondary"
            disabled={!!busy}
            onClick={() => {
              leaving.current = true;
              window.location.assign(destination);
            }}
          >
            Discard and leave
          </Button>
          <Button
            disabled={!!busy}
            onClick={() =>
              action("Saving…", async () => {
                await save();
                leaving.current = true;
                window.location.assign(destination);
              })
            }
          >
            Save and leave
          </Button>
        </div>
      </dialog>
      <Alert text={error} />
      {!deck || !slide ? (
        <p role="status">
          {error
            ? "Unable to open this presentation."
            : "Loading presentation…"}
        </p>
      ) : (
        <>
          <div className="page-title">
            <div>
              <div className="eyebrow">
                <Layers3 size={15} /> {deck.engine.toUpperCase()}
              </div>
              <h1>{deck.title}</h1>
              <small>
                {deck.slides.length} slides · {deck.theme} ·{" "}
                {dirty ? "Unsaved changes" : "Saved"}
              </small>
            </div>
            <div className="actions">
              <Button
                variant="secondary"
                disabled={!!busy || !dirty}
                onClick={() =>
                  action("Saving…", async () => {
                    await save();
                    setNotice("Changes saved and evidence updated.");
                  })
                }
              >
                <Save size={16} />
                Save changes
              </Button>
              <Button
                disabled={!!busy}
                onClick={() =>
                  action("Exporting PowerPoint…", async () => {
                    const d = await save();
                    await download(id, d.revision, d.title);
                    setNotice("PowerPoint exported.");
                  })
                }
              >
                <Download size={16} />
                Export PPTX
              </Button>
            </div>
          </div>
          <div className="tabs">
            {[
              [Layers3, "Editor"],
              [ShieldCheck, "Verification"],
              [Info, "Details"],
            ].map(([ic, t]) => {
              const Icon = ic as typeof Info;
              return (
                <button
                  key={String(t)}
                  className={tab === t ? "current" : ""}
                  disabled={!!busy}
                  onClick={() => switchTab(String(t))}
                >
                  <Icon size={16} />
                  {String(t)}
                </button>
              );
            })}
          </div>
          {(busy || notice) && (
            <p className="notice" role="status">
              {busy || notice}
            </p>
          )}
          {tab === "Editor" ? (
            <fieldset disabled={!!busy} className="editor-grid">
              <div className="filmstrip">
                <div className="flex-head">
                  <strong>Slides</strong>
                  <button
                    aria-label="Add slide"
                    title="Add slide"
                    className="icon-btn"
                    disabled={deck.slides.length >= 30}
                    onClick={() => {
                      const rows = [...deck.slides];
                      rows.splice(at + 1, 0, blank());
                      change({ slides: rows });
                      setAt(at + 1);
                    }}
                  >
                    <Plus size={16} />
                  </button>
                </div>
                {deck.slides.map((s, i) => (
                  <button
                    aria-label={"Slide " + (i + 1) + ": " + s.title}
                    aria-current={i === at ? "step" : undefined}
                    key={s.id || i}
                    className={"thumbnail " + (at === i ? "selected" : "")}
                    onClick={() => setAt(i)}
                  >
                    <SlidePreview
                      slide={s}
                      theme={deck.theme}
                      number={i + 1}
                      mini
                    />
                    <small>
                      {i + 1}. {s.title}
                    </small>
                  </button>
                ))}
              </div>
              <div className="editor-body">
                <SlidePreview
                  slide={slide}
                  theme={deck.theme}
                  number={at + 1}
                />
                <div className="preview-tools">
                  <span>
                    Slide {at + 1} of {deck.slides.length}
                  </span>
                  <button
                    className="icon-btn"
                    aria-label="Previous slide"
                    disabled={!at}
                    onClick={() => setAt(at - 1)}
                  >
                    <ChevronLeft size={16} />
                  </button>
                  <button
                    className="icon-btn"
                    aria-label="Next slide"
                    disabled={at === deck.slides.length - 1}
                    onClick={() => setAt(at + 1)}
                  >
                    <ChevronRight size={16} />
                  </button>
                </div>
                <section className="panel">
                  <div className="flex-head">
                    <h2>Edit slide</h2>
                    <div className="actions tight">
                      <button
                        className="icon-btn"
                        title="Move earlier"
                        aria-label="Move earlier"
                        disabled={!at}
                        onClick={() => move(-1)}
                      >
                        <ArrowUp size={16} />
                      </button>
                      <button
                        className="icon-btn"
                        title="Move later"
                        aria-label="Move later"
                        disabled={at === deck.slides.length - 1}
                        onClick={() => move(1)}
                      >
                        <ArrowDown size={16} />
                      </button>
                      <button
                        className="icon-btn"
                        title="Remove slide"
                        aria-label="Remove slide"
                        disabled={deck.slides.length === 1}
                        onClick={() => {
                          change({
                            slides: deck.slides.filter((_, i) => i !== at),
                          });
                          setAt(Math.min(at, deck.slides.length - 2));
                        }}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </div>
                  <label>
                    Slide title
                    <input
                      maxLength={160}
                      value={slide.title}
                      onChange={(e) => patch({ title: e.target.value })}
                    />
                  </label>
                  <div className="form-row">
                    <label>
                      Layout
                      <select
                        value={slide.layout}
                        onChange={(e) =>
                          patch({ layout: e.target.value as Slide["layout"] })
                        }
                      >
                        {layouts.map((l) => (
                          <option key={l}>{l}</option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Theme
                      <select
                        value={deck.theme}
                        onChange={(e) =>
                          change({ theme: e.target.value as Theme })
                        }
                      >
                        {themes.map((t) => (
                          <option key={t}>{t}</option>
                        ))}
                      </select>
                    </label>
                  </div>
                  <label>
                    Subtitle
                    <input
                      maxLength={220}
                      value={slide.subtitle}
                      onChange={(e) => patch({ subtitle: e.target.value })}
                    />
                  </label>
                  <label>
                    Bullet points{" "}
                    <small>
                      One per line · up to six · 300 characters each
                    </small>
                    <textarea
                      rows={5}
                      value={slide.content.join("\n")}
                      onChange={(e) =>
                        patch({ content: e.target.value.split("\n") })
                      }
                    />
                  </label>
                  {slide.layout === "chart" && !slide.chart && (
                    <Button
                      variant="secondary"
                      onClick={() =>
                        patch({
                          chart: {
                            labels: ["Category"],
                            values: [0],
                            unit: "",
                          },
                        })
                      }
                    >
                      Add chart data
                    </Button>
                  )}
                  {slide.chart && (
                    <fieldset className="chart-fields">
                      <legend>Chart data</legend>
                      <label>
                        Unit
                        <input
                          maxLength={24}
                          value={slide.chart.unit}
                          onChange={(e) =>
                            patch({
                              chart: { ...slide.chart!, unit: e.target.value },
                            })
                          }
                        />
                      </label>
                      {slide.chart.labels.map((l, i) => (
                        <div className="form-row" key={i}>
                          <label>
                            Category {i + 1}
                            <input
                              maxLength={50}
                              value={l}
                              onChange={(e) =>
                                patch({
                                  chart: {
                                    ...slide.chart!,
                                    labels: slide.chart!.labels.map((v, j) =>
                                      i === j ? e.target.value : v,
                                    ),
                                  },
                                })
                              }
                            />
                          </label>
                          <label>
                            Value {i + 1}
                            <input
                              type="number"
                              step="any"
                              value={slide.chart!.values[i]}
                              onChange={(e) =>
                                patch({
                                  chart: {
                                    ...slide.chart!,
                                    values: slide.chart!.values.map((v, j) =>
                                      i === j ? Number(e.target.value) : v,
                                    ),
                                  },
                                })
                              }
                            />
                          </label>
                        </div>
                      ))}
                      <div className="actions">
                        <Button
                          variant="secondary"
                          disabled={slide.chart.labels.length >= 6}
                          onClick={() =>
                            patch({
                              chart: {
                                ...slide.chart!,
                                labels: [...slide.chart!.labels, "Category"],
                                values: [...slide.chart!.values, 0],
                              },
                            })
                          }
                        >
                          Add category
                        </Button>
                        <Button
                          variant="ghost"
                          onClick={() =>
                            patch({
                              chart:
                                slide.chart!.labels.length === 1
                                  ? null
                                  : {
                                      ...slide.chart!,
                                      labels: slide.chart!.labels.slice(0, -1),
                                      values: slide.chart!.values.slice(0, -1),
                                    },
                            })
                          }
                        >
                          Remove last category
                        </Button>
                      </div>
                    </fieldset>
                  )}
                  <details>
                    <summary>Speaker notes</summary>
                    <textarea
                      aria-label="Speaker notes"
                      rows={3}
                      maxLength={1200}
                      value={slide.notes}
                      onChange={(e) => patch({ notes: e.target.value })}
                    />
                  </details>
                </section>
              </div>
            </fieldset>
          ) : tab === "Verification" ? (
            <EvidencePanel
              deck={deck}
              busy={!!busy}
              go={(i) => {
                setAt(i);
                setTab("Editor");
              }}
              verify={() =>
                action("Checking evidence…", async () => {
                  setDeck(
                    await api<Deck>(
                      path + "/verify?revision=" + deck.revision,
                      "POST",
                    ),
                  );
                  setNotice("Verification complete.");
                })
              }
            />
          ) : (
            <section className="panel">
              <h2>Presentation details</h2>
              <label>
                Presentation title
                <input
                  disabled={!!busy}
                  value={deck.title}
                  maxLength={160}
                  onChange={(e) => change({ title: e.target.value })}
                />
              </label>
              <dl className="details-grid">
                {Object.entries({
                  "Source document": deck.document.name,
                  "Source type": deck.document.sample
                    ? "Fictional sample"
                    : "Private upload",
                  Created: date(deck.created_at),
                  "Last saved": date(deck.updated_at),
                  "Generation engine": deck.engine,
                  Audience: deck.audience,
                  Purpose: deck.purpose,
                  Theme: deck.theme,
                }).map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </div>
                ))}
              </dl>
              <div className="actions">
                <a
                  className="btn secondary"
                  href={"/api/documents/" + deck.document.id + "/original"}
                >
                  <Download size={16} />
                  Original document
                </a>
                <Button
                  variant="secondary"
                  onClick={() =>
                    action("Loading passages…", async () =>
                      setSource(
                        await api<Doc>("documents/" + deck.document.id),
                      ),
                    )
                  }
                >
                  <FileText size={16} />
                  Read source passages
                </Button>
              </div>
              {source?.segments?.map((s) => (
                <blockquote key={s.id}>
                  <strong>{s.section}</strong>
                  <p>{s.text}</p>
                </blockquote>
              ))}
            </section>
          )}
        </>
      )}
    </Shell>
  );
}
