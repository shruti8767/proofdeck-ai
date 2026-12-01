import { Layers3 } from "lucide-react";
import { themes, type Slide, type Theme } from "@/lib/model";
export default function SlidePreview({
  slide,
  theme,
  number,
  mini = false,
}: {
  slide: Slide;
  theme: Theme;
  number: number;
  mini?: boolean;
}) {
  const cover =
    ["title", "section"].includes(slide.layout) && !slide.content.length;
  const chart = slide.chart;
  const low = Math.min(0, ...(chart?.values ?? []));
  const high = Math.max(0, ...(chart?.values ?? []));
  const scale = high - low || 1;
  return (
    <div
      className={
        "slide-frame theme-view-" +
        themes.indexOf(theme) +
        (cover ? " cover" : "") +
        (mini ? " mini" : "")
      }
    >
      <div className="slide-sheet">
        <span className="slide-rule" />
        <div className="slide-middle">
          <h3>{slide.title}</h3>
          {slide.subtitle && <p>{slide.subtitle}</p>}
          <div className={"slide-body " + (chart ? "with-chart" : "")}>
            {slide.content.length > 0 && (
              <ul className={"layout-" + slide.layout}>
                {slide.content.map((l, i) => (
                  <li key={i}>{l}</li>
                ))}
              </ul>
            )}
            {chart && (
              <div className="slide-chart" aria-label="Slide chart">
                {chart.labels.map((l, i) => (
                  <div key={i}>
                    <span>
                      {l} · {chart.values[i]}
                      {chart.unit}
                    </span>
                    <i
                      style={{
                        width: (Math.abs(chart.values[i]) / scale) * 100 + "%",
                        marginLeft:
                          ((Math.min(0, chart.values[i]) - low) / scale) * 100 +
                          "%",
                      }}
                    />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
        <div className="slide-foot">
          <span>
            <Layers3 />
            ProofDeck AI
          </span>
          <span>{String(number).padStart(2, "0")}</span>
        </div>
      </div>
    </div>
  );
}
