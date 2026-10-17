"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Bell,
  CalendarClock,
  CheckCheck,
  Gift,
  MessageSquareText,
  Timer,
  UserPlus,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import type { AppNotification } from "@/lib/types";
import { cn, timeAgo } from "@/lib/utils";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "candidate", label: "Candidates" },
  { key: "interview", label: "Interviews" },
  { key: "offer", label: "Offers" },
  { key: "system", label: "System" },
] as const;

const KIND_ICONS = {
  candidate: UserPlus,
  interview: CalendarClock,
  offer: Gift,
  reminder: Timer,
  feedback: MessageSquareText,
} as const;

export function NotificationCenter() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<AppNotification[]>([]);
  const [filter, setFilter] = useState<string>("all");
  const panelRef = useRef<HTMLDivElement>(null);

  const load = useCallback(() => {
    api.get<AppNotification[]>("/api/notifications").then(setItems).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 60_000);
    return () => clearInterval(t);
  }, [load]);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const unread = items.filter((n) => !n.read).length;

  const openItem = async (n: AppNotification) => {
    setOpen(false);
    if (!n.read) {
      setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, read: true } : x)));
      api.post(`/api/notifications/${n.id}/read`).catch(() => {});
    }
    if (n.link) router.push(n.link);
  };

  const markAll = async () => {
    setItems((prev) => prev.map((x) => ({ ...x, read: true })));
    api.post("/api/notifications/read-all").catch(() => {});
  };

  return (
    <div ref={panelRef} className="relative">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-label={unread ? `Notifications (${unread} unread)` : "Notifications"}
        aria-expanded={open}
        className={cn(
          "relative flex h-8 w-8 items-center justify-center rounded-lg transition-colors",
          open ? "bg-primary/10 text-primary" : "text-muted-foreground hover:bg-accent hover:text-foreground"
        )}
      >
        <Bell className="h-4 w-4" />
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[9px] font-bold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.98 }}
            transition={{ duration: 0.15 }}
            className="absolute right-0 top-10 z-50 w-[min(22rem,calc(100vw-2rem))] overflow-hidden rounded-xl border border-border bg-popover shadow-xl"
            role="region"
            aria-label="Notifications panel"
          >
            <div className="flex items-center justify-between border-b border-border px-4 py-3">
              <p className="text-sm font-semibold">Notifications</p>
              {unread > 0 && (
                <button
                  onClick={markAll}
                  className="flex items-center gap-1 text-xs text-primary transition-colors hover:text-primary/80"
                >
                  <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                </button>
              )}
            </div>
            <div className="flex gap-1 border-b border-border px-2 py-1.5" role="tablist" aria-label="Notification filters">
              {FILTERS.map((f) => (
                <button
                  key={f.key}
                  role="tab"
                  aria-selected={filter === f.key}
                  onClick={() => setFilter(f.key)}
                  className={cn(
                    "rounded-full px-2.5 py-1 text-[10px] font-medium transition-colors",
                    filter === f.key ? "bg-primary/10 text-primary" : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  {f.label}
                </button>
              ))}
            </div>
            <div className="max-h-96 overflow-y-auto">
              {items.length === 0 ? (
                <p className="px-4 py-10 text-center text-xs text-muted-foreground">
                  All caught up — no notifications.
                </p>
              ) : (
                items
                  .filter((n) =>
                    filter === "all"
                      ? true
                      : filter === "system"
                        ? !["candidate", "interview", "offer"].includes(n.kind)
                        : n.kind === filter
                  )
                  .map((n) => {
                  const Icon = KIND_ICONS[n.kind as keyof typeof KIND_ICONS] ?? Bell;
                  return (
                    <button
                      key={n.id}
                      onClick={() => openItem(n)}
                      className={cn(
                        "flex w-full items-start gap-3 px-4 py-3 text-left transition-colors hover:bg-accent",
                        !n.read && "bg-primary/[0.04]"
                      )}
                    >
                      <span
                        className={cn(
                          "mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full",
                          n.read ? "bg-muted text-muted-foreground" : "bg-primary/10 text-primary"
                        )}
                      >
                        <Icon className="h-3.5 w-3.5" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className={cn("flex items-center gap-1.5 truncate text-xs", !n.read && "font-semibold")}>
                          {n.title}
                          {n.priority === "high" && (
                            <span className="shrink-0 rounded-full bg-rose-500/15 px-1.5 py-0.5 text-[8px] font-bold uppercase tracking-wide text-rose-500">
                              High
                            </span>
                          )}
                        </span>
                        <span className="mt-0.5 line-clamp-2 block text-[11px] text-muted-foreground">
                          {n.body}
                        </span>
                        <span className="mt-1 block text-[10px] text-muted-foreground">
                          {timeAgo(n.created_at)}
                        </span>
                      </span>
                      {!n.read && <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" aria-hidden="true" />}
                    </button>
                  );
                })
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
