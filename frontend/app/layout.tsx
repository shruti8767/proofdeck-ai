import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: {
    default: "ProofDeck AI — Source-verified presentations",
    template: "%s · ProofDeck AI",
  },
  description:
    "Turn source documents into editable PowerPoint presentations with claim-level evidence.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
