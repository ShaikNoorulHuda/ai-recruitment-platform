"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  BarChart3,
  Bot,
  Briefcase,
  FileText,
  FolderKanban,
  GitCompareArrows,
  Kanban,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  MessagesSquare,
  Moon,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sun,
  Trophy,
  Users,
  Wand2,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";

import { ChatPanel } from "@/components/chat/chat-panel";
import { CommandPalette } from "@/components/layout/command-palette";
import { NotificationCenter } from "@/components/layout/notifications";
import { Avatar } from "@/components/ui/misc";
import { FeaturesProvider, useFeatures } from "@/lib/features";
import { cn } from "@/lib/utils";
import { useAuth } from "@/store/auth";

// `feature` maps each destination to the platform feature registry — the
// sidebar automatically hides items outside the active subscription tier.
const NAV: {
  group: string;
  items: { href: string; label: string; icon: typeof LayoutDashboard; feature: string }[];
}[] = [
  {
    group: "Workspace",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, feature: "dashboard" },
      { href: "/copilot", label: "AI Copilot", icon: Bot, feature: "ai_copilot" },
      { href: "/portal", label: "Manager Portal", icon: ShieldCheck, feature: "manager_portal" },
    ],
  },
  {
    group: "Recruit",
    items: [
      { href: "/jobs", label: "Jobs", icon: Briefcase, feature: "jobs" },
      { href: "/jobs/generate", label: "AI Job Writer", icon: Wand2, feature: "jobs" },
      { href: "/candidates", label: "Candidates", icon: Users, feature: "candidates" },
      { href: "/ranking", label: "Ranking", icon: Trophy, feature: "candidates" },
      { href: "/compare", label: "Compare", icon: GitCompareArrows, feature: "candidate_comparison" },
      { href: "/pipeline", label: "Pipeline", icon: Kanban, feature: "candidates" },
      { href: "/interviews", label: "Interviews", icon: MessagesSquare, feature: "interview_toolkit" },
      { href: "/pools", label: "Talent Pools", icon: FolderKanban, feature: "talent_pools" },
    ],
  },
  {
    group: "Manage",
    items: [
      { href: "/emails", label: "Emails", icon: Mail, feature: "email_automation" },
      { href: "/documents", label: "Documents", icon: FileText, feature: "document_center" },
      { href: "/analytics", label: "Analytics", icon: BarChart3, feature: "advanced_analytics" },
      { href: "/admin", label: "Admin", icon: ShieldAlert, feature: "admin_panel" },
      { href: "/settings", label: "Settings", icon: Settings, feature: "settings" },
    ],
  },
];

const PAGE_TITLES: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/copilot": "AI Copilot",
  "/portal": "Hiring Manager Portal",
  "/jobs": "Jobs",
  "/jobs/generate": "AI Job Description Generator",
  "/candidates": "Candidates",
  "/ranking": "Candidate Ranking",
  "/compare": "AI Candidate Comparison",
  "/pipeline": "Hiring Pipeline",
  "/interviews": "Interview Toolkit",
  "/pools": "Talent Pools",
  "/emails": "Email Automation",
  "/documents": "Document Center",
  "/analytics": "Analytics",
  "/admin": "Admin Panel",
  "/settings": "Settings",
};

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <FeaturesProvider>
      <AppShellInner>{children}</AppShellInner>
    </FeaturesProvider>
  );
}

function AppShellInner({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, loading, fetchMe, logout } = useAuth();
  const { isEnabled } = useFeatures();
  const { resolvedTheme, setTheme } = useTheme();
  const [chatOpen, setChatOpenState] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [mounted, setMounted] = useState(false);

  // Copilot panel persists across pages and sessions (v1.1)
  const setChatOpen = (v: boolean | ((prev: boolean) => boolean)) => {
    setChatOpenState((prev) => {
      const next = typeof v === "function" ? v(prev) : v;
      try {
        localStorage.setItem("talentos_copilot_open", next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  };

  useEffect(() => {
    setMounted(true);
    fetchMe();
    try {
      if (localStorage.getItem("talentos_copilot_open") === "1") setChatOpenState(true);
    } catch {
      /* ignore */
    }
  }, [fetchMe]);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  useEffect(() => setMobileNav(false), [pathname]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600">
            <Sparkles className="h-6 w-6 animate-pulse text-white" />
          </div>
          <p className="text-xs text-muted-foreground">Loading your workspace…</p>
        </div>
      </div>
    );
  }

  const title =
    PAGE_TITLES[pathname] ||
    (pathname.startsWith("/candidates/") ? "Candidate Profile" : "") ||
    (pathname.startsWith("/jobs/") ? "Job Details" : "") ||
    "TalentOS";

  const sidebar = (
    <div className="flex h-full w-60 flex-col border-r border-border bg-card">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 shadow-sm">
          <Sparkles className="h-4 w-4 text-white" />
        </div>
        <div>
          <p className="text-sm font-bold leading-none tracking-tight">TalentOS AI</p>
          <p className="mt-0.5 text-[10px] text-muted-foreground">{user.company}</p>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-2">
        {NAV.map((section) => {
          const items = section.items.filter((item) => isEnabled(item.feature));
          if (items.length === 0) return null;
          return (
          <div key={section.group} className="mb-2">
            <p className="px-3 pb-1 pt-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-muted-foreground/70">
              {section.group}
            </p>
            <div className="space-y-0.5">
              {items.map((item) => {
                const active =
                  item.href === "/jobs"
                    ? pathname === "/jobs" || (pathname.startsWith("/jobs/") && pathname !== "/jobs/generate")
                    : pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href + "/"));
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "group relative flex items-center gap-2.5 rounded-lg px-3 py-1.5 text-[13px] font-medium transition-colors",
                      active
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
                    )}
                  >
                    {active && (
                      <motion.span
                        layoutId="nav-pill"
                        className="absolute left-0 top-1/2 h-4 w-0.5 -translate-y-1/2 rounded-full bg-primary"
                      />
                    )}
                    <item.icon className="h-4 w-4" />
                    {item.label}
                  </Link>
                );
              })}
            </div>
          </div>
          );
        })}
      </nav>

      <div className="border-t border-border p-3">
        {isEnabled("ai_copilot") && (
        <button
          onClick={() => setChatOpen(true)}
          className="mb-2 flex w-full items-center gap-2.5 rounded-lg bg-gradient-to-r from-indigo-500/10 to-violet-500/10 px-3 py-2.5 text-[13px] font-medium text-primary transition-all hover:from-indigo-500/20 hover:to-violet-500/20"
        >
          <Bot className="h-4 w-4" />
          AI Recruiter Chat
          <span className="ml-auto rounded-full bg-primary/15 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide">
            AI
          </span>
        </button>
        )}
        <div className="flex items-center gap-2.5 rounded-lg px-3 py-2">
          <Avatar name={user.full_name} color={user.avatar_color} size="sm" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-medium">{user.full_name}</p>
            <p className="truncate text-[10px] text-muted-foreground">{user.role}</p>
          </div>
          <button
            onClick={() => {
              logout();
              router.push("/login");
            }}
            title="Sign out"
            aria-label="Sign out"
            className="text-muted-foreground transition-colors hover:text-foreground"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden lg:block">{sidebar}</aside>

      {/* Mobile sidebar */}
      <AnimatePresence>
        {mobileNav && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileNav(false)}
              className="fixed inset-0 z-40 bg-black/50 lg:hidden"
            />
            <motion.aside
              initial={{ x: -260 }}
              animate={{ x: 0 }}
              exit={{ x: -260 }}
              transition={{ type: "tween", duration: 0.2 }}
              className="fixed inset-y-0 left-0 z-50 lg:hidden"
            >
              {sidebar}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      <div className="flex min-w-0 flex-1 flex-col lg:pl-60">
        {/* Topbar */}
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur-md lg:px-8">
          <button className="lg:hidden" aria-label="Open navigation" onClick={() => setMobileNav(true)}>
            <Menu className="h-5 w-5" />
          </button>
          <h1 className="text-sm font-semibold tracking-tight">{title}</h1>
          <div className="ml-auto flex items-center gap-1.5">
            {isEnabled("global_search") && (
            <button
              onClick={() => window.dispatchEvent(new Event("talentos:open-palette"))}
              title="Search (Ctrl+K)"
              aria-label="Open global search"
              className="flex h-8 items-center gap-2 rounded-lg px-2.5 text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              <Search className="h-4 w-4" />
              <kbd className="hidden rounded border border-border px-1.5 py-0.5 text-[10px] sm:block">⌘K</kbd>
            </button>
            )}
            <NotificationCenter />
            <button
              onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
              title="Toggle theme"
              aria-label="Toggle theme"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              {mounted && resolvedTheme === "dark" ? (
                <Sun className="h-4 w-4" />
              ) : (
                <Moon className="h-4 w-4" />
              )}
            </button>
            {isEnabled("ai_copilot") && (
            <button
              onClick={() => setChatOpen((v) => !v)}
              title="AI Recruiter Chat"
              aria-label={chatOpen ? "Close AI Recruiter Chat" : "Open AI Recruiter Chat"}
              className={cn(
                "flex h-8 w-8 items-center justify-center rounded-lg transition-colors",
                chatOpen
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              )}
            >
              {chatOpen ? <X className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
            </button>
            )}
          </div>
        </header>

        <main className="flex-1 px-4 py-6 lg:px-8">{children}</main>
      </div>

      {isEnabled("ai_copilot") && <ChatPanel open={chatOpen} onClose={() => setChatOpen(false)} />}
      {isEnabled("global_search") && <CommandPalette />}
    </div>
  );
}
