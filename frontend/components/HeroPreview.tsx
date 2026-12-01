import { BadgeCheck, FileText, Leaf } from "lucide-react";
import "./hero-preview.css";

function WindTurbine({ x, y, scale }: { x: number; y: number; scale: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} fill="#eef3ce">
      <path d="M-1.1 0 .8 0 2.1 66 -2.5 66Z" />
      <path d="M-1.4 0 -3.1 -9 -.7 -44 .4 -42 1.1 -4Z" />
      <path
        d="M-1.4 0 -3.1 -9 -.7 -44 .4 -42 1.1 -4Z"
        transform="rotate(120)"
      />
      <path
        d="M-1.4 0 -3.1 -9 -.7 -44 .4 -42 1.1 -4Z"
        transform="rotate(240)"
      />
      <circle r="2.2" fill="#f9f7db" />
    </g>
  );
}

function WindLandscape() {
  return (
    <svg
      className="pd-hero-landscape"
      aria-hidden="true"
      viewBox="0 0 260 220"
      preserveAspectRatio="xMaxYMax slice"
    >
      <circle cx="190" cy="65" r="36" fill="#d8e5a9" />
      <path
        d="M0 137Q43 129 82 122T152 118Q202 110 260 91V220H0Z"
        fill="#678c79"
      />
      <path d="M0 163Q59 141 124 141T260 120V220H0Z" fill="#547e6d" />
      <WindTurbine x={151} y={108} scale={0.5} />
      <WindTurbine x={206} y={110} scale={0.39} />
      <path d="M0 173Q54 157 114 162T260 132V220H0Z" fill="#416e60" />
      <WindTurbine x={109} y={94} scale={1.09} />
      <WindTurbine x={231} y={122} scale={0.6} />
      <path
        d="M0 192C69 157 98 195 166 172Q209 159 260 162V220H0Z"
        fill="#315e51"
      />
      <path
        d="M0 211C56 179 91 203 148 188Q207 170 260 185V220H0Z"
        fill="#214f43"
      />
      <g fill="none" stroke="#85a592" strokeWidth=".7" opacity=".56">
        <path d="M35 220Q80 196 120 201T204 190T280 192" />
        <path d="M52 220Q90 202 131 206T210 195T280 198" />
        <path d="M73 220Q104 208 140 211T219 201T280 204" />
        <path d="M96 220Q118 214 151 216T225 207T280 210" />
      </g>
    </svg>
  );
}

export default function HeroPreview() {
  return (
    <figure
      className="pd-hero-preview"
      aria-label="Example renewable energy presentation with a claim traced to its source report"
    >
      <div className="pd-hero-studio">
        <div className="pd-hero-sheet pd-hero-sheet-back" aria-hidden="true" />
        <div
          className="pd-hero-sheet pd-hero-sheet-middle"
          aria-hidden="true"
        />
        <div className="pd-hero-cover">
          <WindLandscape />
          <div className="pd-hero-cover-copy">
            <span className="pd-hero-report-brand">
              <Leaf aria-hidden="true" /> Northbank Energy
            </span>
            <span className="pd-hero-cover-title">
              Renewable
              <br />
              energy outlook
            </span>
            <span className="pd-hero-cover-year">2025 annual report</span>
          </div>
        </div>
        <div className="pd-hero-proof">
          <div className="pd-hero-proof-header">
            <strong>Source evidence</strong>
            <span className="pd-hero-status">
              <BadgeCheck aria-hidden="true" /> Supported
            </span>
          </div>
          <blockquote>
            “Wind supplied <mark>46%</mark> of total electricity in 2025.”
          </blockquote>
          <div className="pd-hero-citation">
            <FileText aria-hidden="true" /> energy.txt <span>·</span> Generation
            mix
          </div>
        </div>
      </div>
    </figure>
  );
}
