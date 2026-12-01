export const themes = ["Professional", "Modern Dark", "Minimal Light"] as const;
export const layouts = [
  "title",
  "agenda",
  "introduction",
  "section",
  "bullets",
  "statistics",
  "chart",
  "comparison",
  "process",
  "conclusion",
  "references",
] as const;
export type Theme = (typeof themes)[number];
export type Layout = (typeof layouts)[number];
export interface Source {
  id: string;
  section: string;
  page: number | null;
  text: string;
}
export interface Doc {
  id: string;
  title: string;
  name: string;
  summary: string;
  sample: boolean;
  created_at: string;
  segments?: Source[];
}
export interface Outline {
  title: string;
  layout: Layout;
  segment_ids: string[];
}
export interface Chart {
  labels: string[];
  values: number[];
  unit: string;
}
export interface Slide {
  id?: string;
  title: string;
  layout: Layout;
  subtitle: string;
  content: string[];
  notes: string;
  chart: Chart | null;
  source_references?: string[];
}
export interface Evidence {
  slide_id: string;
  slide_number: number;
  claim: string;
  status: string;
  excerpt: string;
  explanation: string;
  method: string;
  section: string | null;
  page: number | null;
  segment_id: string | null;
}
export interface Meta {
  id: string;
  title: string;
  theme: Theme;
  revision: number;
  engine: string;
  audience: string;
  purpose: string;
  updated_at: string;
  created_at: string;
  slide_count: number;
}
export interface Deck extends Meta {
  slides: Slide[];
  document: Doc;
  verification: Evidence[];
}
export const samples = [
  {
    slug: "energy",
    title: "Renewable energy outlook",
    category: "Energy",
    description: "Generation mix, grid storage and a year of renewable power.",
  },
  {
    slug: "business",
    title: "Business performance review",
    category: "Business",
    description: "Revenue, customer renewal and the operating plan.",
  },
  {
    slug: "technology",
    title: "Edge computing research brief",
    category: "Technology",
    description: "A research trial comparing local and cloud processing.",
  },
];
export const date = (value: string) =>
  new Date(
    /Z$|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z",
  ).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
