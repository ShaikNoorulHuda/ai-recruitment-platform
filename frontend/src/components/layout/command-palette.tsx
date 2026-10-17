"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Briefcase, FileText, FolderKanban, Search, User, Users } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import type { SearchHit } from "@/lib/types";
import { cn } from "@/lib/utils";

const TYPE_ICONS: Record<string, typeof User> = {
  candidate: User,
  job: Briefcase,
  pool: Users,
  document: FileText,
};

const QUICK_LINKS: SearchHit[] = [
  { type: "page", id: 1, title: "Dashboard", subtitle: "Overview", link: "/dashboard" },
  { type: "page", id: 2, title: "AI Copilot", subtitle: "Ask the AI recruiter", link: "/copilot" },
  { type: "page", id: 3, title: "Compare candidates", subtitle: "Side-by-side AI comparison", link: "/compare" },
  { type: "page", id: 4, title: "Talent pools", subtitle: "Reusable candidate pools", link: "/pools" },
  { type: "page", id: 5, title: "Analytics", subtitle: "Executive metrics", link: "/analytics" },
];

export function CommandPalette() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<SearchHit[]>(QUICK_LINKS);
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  // Global Cmd/Ctrl+K
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
      if (e.key === "Escape") setOpen(false);
    };
    const onOpen = () => setOpen(true);
    window.addEventListener("keydown", onKey);
    window.addEventListener("talentos:open-palette", onOpen);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("talentos:open-palette", onOpen);
    };
  }, []);

  useEffect(() => {
    if (open) {
      setQ("");
      setHits(QUICK_LINKS);
      setActive(0);
      setTimeout(() => inputRef.current?.focus(), 30);
    }
  }, [open]);

  const search = useCallback((query: string) => {
    if (!query.trim()) {
      setHits(QUICK_LINKS);
      return;
    }
    api
      .get<SearchHit[]>(`/api/search?q=${encodeURIComponent(query)}`)
      .then((r) => {
        setHits(r.length ? r : []);
        setActive(0);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const t = setTimeout(() => search(q), 180);
    return () => clearTimeout(t);
  }, [q, search]);

  const go = (hit: SearchHit) => {
    setOpen(false);
    router.push(hit.link);
  };

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setOpen(false)}
            className="fixed inset-0 z-[90] bg-black/40 backdrop-blur-[2px]"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: -8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: -8 }}
            transition={{ duration: 0.15 }}
            role="dialog"
            aria-label="Command palette"
            className="fixed left-1/2 top-[18vh] z-[95] w-[min(38rem,calc(100vw-2rem))] -translate-x-1/2 overflow-hidden rounded-2xl border border-border bg-popover shadow-2xl"
          >
            <div className="flex items-center gap-2.5 border-b border-border px-4">
              <Search className="h-4 w-4 shrink-0 text-muted-foreground" />
              <input
                ref={inputRef}
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "ArrowDown") {
                    e.preventDefault();
                    setActive((a) => Math.min(a + 1, hits.length - 1));
                  } else if (e.key === "ArrowUp") {
                    e.preventDefault();
                    setActive((a) => Math.max(a - 1, 0));
                  } else if (e.key === "Enter" && hits[active]) {
                    go(hits[active]);
                  }
                }}
                placeholder="Search candidates, jobs, pools, documents…"
                aria-label="Global search"
                className="h-12 flex-1 bg-transparent text-sm focus:outline-none"
              />
              <kbd className="rounded border border-border px-1.5 py-0.5 text-[10px] text-muted-foreground">esc</kbd>
            </div>
            <div className="max-h-80 overflow-y-auto p-1.5" role="listbox">
              {hits.length === 0 && (
                <p className="px-3 py-8 text-center text-xs text-muted-foreground">No results for “{q}”.</p>
              )}
              {hits.map((h, i) => {
                const Icon = TYPE_ICONS[h.type] ?? FolderKanban;
                return (
                  <button
                    key={`${h.type}-${h.id}`}
                    role="option"
                    aria-selected={i === active}
                    onMouseEnter={() => setActive(i)}
                    onClick={() => go(h)}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition-colors",
                      i === active ? "bg-accent" : "hover:bg-accent/60"
                    )}
                  >
                    <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary/10">
                      <Icon className="h-3.5 w-3.5 text-primary" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-xs font-medium">{h.title}</span>
                      <span className="block truncate text-[11px] text-muted-foreground">{h.subtitle}</span>
                    </span>
                    <span className="text-[10px] uppercase tracking-wide text-muted-foreground">{h.type}</span>
                  </button>
                );
              })}
            </div>
            <div className="flex items-center gap-3 border-t border-border px-4 py-2 text-[10px] text-muted-foreground">
              <span><kbd className="rounded border border-border px-1">↑↓</kbd> navigate</span>
              <span><kbd className="rounded border border-border px-1">↵</kbd> open</span>
              <span className="ml-auto">TalentOS AI 2.0</span>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
