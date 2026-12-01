import Link from "next/link";
import {
  AudioWaveform,
  ChartNoAxesCombined,
  Cpu,
  FileText,
  Leaf,
} from "lucide-react";
import { samples } from "@/lib/model";
const icons = [Leaf, ChartNoAxesCombined, Cpu];
export default function SampleCards() {
  return (
    <div className="sample-grid">
      {samples.map((s, i) => {
        const Icon = icons[i];
        return (
          <Link
            className="sample-card"
            href={"/create?sample=" + s.slug}
            key={s.slug}
          >
            <div className={"sample-art art-" + s.slug}>
              <Icon size={30} />
              <span>{s.category}</span>
              <div className="art-lines" aria-hidden="true">
                <AudioWaveform />
              </div>
            </div>
            <div className="sample-copy">
              <h3>{s.title}</h3>
              <p>{s.description}</p>
              <small>
                <FileText size={14} /> Sample report
              </small>
            </div>
          </Link>
        );
      })}
    </div>
  );
}
