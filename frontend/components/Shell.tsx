"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  FolderOpen,
  LayoutDashboard,
  Plus,
  ShieldCheck,
} from "lucide-react";
import { Brand } from "./Brand";
import { Button } from "./ui/button";
export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return (
    <div className="studio">
      <aside className="sidebar">
        <Brand />
        <Button asChild>
          <Link href="/create">
            <Plus size={17} />
            Create presentation
          </Link>
        </Button>
        <nav aria-label="Workspace">
          {[
            [LayoutDashboard, "Dashboard", "/workspace"],
            [FolderOpen, "Documents", "/documents"],
            [BookOpen, "Sample library", "/#samples"],
          ].map(([ic, t, h]) => {
            const Icon = ic as typeof BookOpen;
            return (
              <Link
                key={String(h)}
                className={path === h ? "active" : ""}
                href={String(h)}
              >
                <Icon size={18} />
                {String(t)}
              </Link>
            );
          })}
        </nav>
        <div className="side-note">
          <ShieldCheck size={18} />
          <span>
            Private workspace<small>Saved in this browser session</small>
          </span>
        </div>
      </aside>
      <div className="studio-main">
        <header className="studio-bar">
          <span>ProofDeck Studio</span>
          <span className="avatar" aria-label="Personal workspace">
            P
          </span>
        </header>
        <main className="studio-content">{children}</main>
      </div>
    </div>
  );
}
export function Alert({ text }: { text: string }) {
  return text ? (
    <p className="alert" role="alert">
      {text}
    </p>
  ) : null;
}
