import Link from "next/link";
import { Layers3 } from "lucide-react";
export function Brand() {
  return (
    <Link href="/" className="brand" aria-label="ProofDeck AI home">
      <span className="brand-mark">
        <Layers3 size={21} strokeWidth={2.4} />
      </span>
      ProofDeck <b>AI</b>
    </Link>
  );
}
