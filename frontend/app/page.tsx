import Link from "next/link";
import {
  BookOpenCheck,
  FileUp,
  Fingerprint,
  GalleryVerticalEnd,
  Layers3,
  Play,
  Presentation,
  ScanText,
  ShieldCheck,
} from "lucide-react";
import { Brand } from "@/components/Brand";
import { Button } from "@/components/ui/button";
import HeroPreview from "@/components/HeroPreview";
import SampleCards from "@/components/SampleCards";

export default function Home() {
  return (
    <>
      <header className="public-header">
        <nav className="wrap nav">
          <Brand />
          <div className="nav-links">
            <a href="#workflow">How it works</a>
            <a href="#samples">Sample library</a>
          </div>
          <Button asChild variant="secondary">
            <Link href="/workspace">Open workspace</Link>
          </Button>
        </nav>
      </header>
      <main>
        <section className="hero">
          <div className="wrap hero-grid">
            <div className="hero-copy">
              <div className="eyebrow">
                <span className="accent-line" /> SOURCE-VERIFIED PRESENTATIONS
              </div>
              <h1>
                Turn documents into presentations <em>you can trust.</em>
              </h1>
              <p>
                Go from report to editable PowerPoint. Trace each claim back to
                its source and see exactly what needs a second look.
              </p>
              <div className="actions">
                <Button asChild>
                  <Link href="/create?sample=energy">
                    <Play size={16} fill="currentColor" />
                    Try the demo
                  </Link>
                </Button>
                <Button asChild variant="secondary">
                  <Link href="/create">
                    <FileUp size={17} />
                    Upload a document
                  </Link>
                </Button>
              </div>
              <small className="hero-note">
                <Fingerprint size={15} /> No sign-up or API key required for the
                demo
              </small>
            </div>
            <HeroPreview />
          </div>
        </section>
        <div className="capabilities">
          <div className="wrap">
            <span>
              <ScanText />
              PDF, DOCX &amp; TXT
            </span>
            <span>
              <ShieldCheck />
              Claim-level evidence
            </span>
            <span>
              <Presentation />
              Editable PowerPoint
            </span>
          </div>
        </div>
        <section id="samples" className="wrap section">
          <div className="section-heading">
            <div>
              <div className="eyebrow">
                <BookOpenCheck size={16} /> SAMPLE LIBRARY
              </div>
              <h2>Start with a report</h2>
            </div>
            <p>Explore the full workflow with a fictional source document.</p>
          </div>
          <SampleCards />
        </section>
        <section className="workflow" id="workflow">
          <div className="wrap section">
            <div className="eyebrow">
              <Layers3 size={16} /> HOW IT WORKS
            </div>
            <h2>From source to slide</h2>
            <div className="steps">
              {[
                [
                  FileUp,
                  "Bring your source",
                  "Upload a document. ProofDeck keeps page numbers and section references with its extracted text.",
                ],
                [
                  GalleryVerticalEnd,
                  "Shape the presentation",
                  "Choose a theme, refine the outline and edit slide content in your workspace.",
                ],
                [
                  ShieldCheck,
                  "Inspect the evidence",
                  "Compare claims with original passages, review discrepancies and export a native PowerPoint file.",
                ],
              ].map(([Icon, title, copy]) => {
                const I = Icon as typeof FileUp;
                return (
                  <article key={String(title)}>
                    <I />
                    <h3>{String(title)}</h3>
                    <p>{String(copy)}</p>
                  </article>
                );
              })}
            </div>
          </div>
        </section>
      </main>
      <footer className="wrap footer">
        <Brand />
        <span>Turn documents into presentations you can trust.</span>
        <Link href="/workspace">Workspace</Link>
      </footer>
    </>
  );
}
