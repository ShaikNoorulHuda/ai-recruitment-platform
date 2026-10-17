"use client";

import { motion } from "framer-motion";
import {
  Activity as ActivityIcon,
  ArrowUpRight,
  Bot,
  Briefcase,
  CalendarClock,
  CheckCircle2,
  Circle,
  FileText,
  Lightbulb,
  ListTodo,
  GitCompareArrows,
  Plus,
  Sparkles,
  Target,
  Timer,
  Trash2,
  TrendingUp,
  Upload,
  Users,
  Wand2,
  Zap,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Activity, DashboardData, DashboardExtras, Task } from "@/lib/types";
import { cn, formatDateTime, timeAgo } from "@/lib/utils";

const FUNNEL_COLORS = ["#6366f1", "#8b5cf6", "#a855f7", "#d946ef", "#10b981", "#f43f5e"];

const KIND_ICONS: Record<string, React.ReactNode> = {
  candidate: <Users className="h-3.5 w-3.5 text-sky-500" />,
  job: <Briefcase className="h-3.5 w-3.5 text-violet-500" />,
  interview: <CalendarClock className="h-3.5 w-3.5 text-amber-500" />,
  pipeline: <TrendingUp className="h-3.5 w-3.5 text-emerald-500" />,
  ai: <Bot className="h-3.5 w-3.5 text-indigo-500" />,
  info: <ActivityIcon className="h-3.5 w-3.5 text-muted-foreground" />,
};

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [extras, setExtras] = useState<DashboardExtras | null>(null);
  const [activities, setActivities] = useState<Activity[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [newTask, setNewTask] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [d, a, t] = await Promise.all([
        api.get<DashboardData>("/api/dashboard"),
        api.get<Activity[]>("/api/activities"),
        api.get<Task[]>("/api/tasks"),
      ]);
      setData(d);
      setActivities(a);
      setTasks(t);
      api.get<DashboardExtras>("/api/dashboard/extras").then(setExtras).catch(() => {});
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const addTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTask.trim()) return;
    try {
      const t = await api.post<Task>("/api/tasks", { title: newTask.trim() });
      setTasks((prev) => [t, ...prev]);
      setNewTask("");
    } catch {
      toast.error("Failed to add task");
    }
  };

  const toggleTask = async (id: number) => {
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, done: !t.done } : t)));
    try {
      await api.patch(`/api/tasks/${id}`, {});
    } catch {
      setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, done: !t.done } : t)));
    }
  };

  const deleteTask = async (id: number) => {
    setTasks((prev) => prev.filter((t) => t.id !== id));
    try {
      await api.delete(`/api/tasks/${id}`);
    } catch {
      load();
    }
  };

  if (error) {
    return (
      <EmptyState
        icon={ActivityIcon}
        title="Could not load dashboard"
        description={error}
        action={<Button onClick={load}>Retry</Button>}
      />
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-72 lg:col-span-2" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  const cards = [
    {
      label: "Applications",
      value: data.cards.applications,
      sub: `+${data.cards.new_applications_week} this week`,
      icon: FileText,
      color: "from-indigo-500 to-violet-600",
      href: "/pipeline",
    },
    {
      label: "Open Jobs",
      value: data.cards.open_jobs,
      sub: "actively hiring",
      icon: Briefcase,
      color: "from-sky-500 to-blue-600",
      href: "/jobs",
    },
    {
      label: "Candidates",
      value: data.cards.candidates,
      sub: "in your talent pool",
      icon: Users,
      color: "from-emerald-500 to-teal-600",
      href: "/candidates",
    },
    {
      label: "Interviews",
      value: data.cards.interviews_scheduled,
      sub: "scheduled",
      icon: CalendarClock,
      color: "from-amber-500 to-orange-600",
      href: "/interviews",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((c, i) => (
          <motion.div
            key={c.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.06, duration: 0.35 }}
          >
            <Link href={c.href}>
              <Card className="group cursor-pointer transition-all hover:-translate-y-0.5 hover:shadow-md">
                <CardContent className="flex items-start justify-between p-5">
                  <div>
                    <p className="text-xs font-medium text-muted-foreground">{c.label}</p>
                    <p className="mt-2 text-3xl font-bold tracking-tight">{c.value}</p>
                    <p className="mt-1 text-[11px] text-muted-foreground">{c.sub}</p>
                  </div>
                  <div
                    className={cn(
                      "flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-sm transition-transform group-hover:scale-105",
                      c.color
                    )}
                  >
                    <c.icon className="h-5 w-5" />
                  </div>
                </CardContent>
              </Card>
            </Link>
          </motion.div>
        ))}
      </div>

      {/* V1.1: weekly metrics + AI recommendation + quick actions */}
      {extras && (
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
          <div className="grid gap-4 lg:grid-cols-3">
            {/* Weekly hiring metrics */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Timer className="h-4 w-4 text-primary" /> This Week
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-4">
                {(
                  [
                    ["New applications", extras.weekly.applications_this_week, `${extras.weekly.applications_last_week} last week`],
                    ["Interviews set", extras.weekly.interviews_scheduled_week, "this week"],
                    ["Offers out", extras.weekly.offers_week, "this week"],
                    ["Avg time to hire", `${extras.avg_time_to_hire_days}d`, "application → offer"],
                  ] as const
                ).map(([label, value, sub]) => (
                  <div key={label}>
                    <p className="text-2xl font-bold tracking-tight">{value}</p>
                    <p className="text-[11px] font-medium">{label}</p>
                    <p className="text-[10px] text-muted-foreground">{sub}</p>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* AI recommendation */}
            <Card className="border-primary/25 bg-gradient-to-b from-primary/[0.05] to-transparent">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-primary" /> AI Recommendation
                </CardTitle>
              </CardHeader>
              <CardContent>
                {extras.recommendation ? (
                  <>
                    <p className="text-xs leading-relaxed">{extras.recommendation.reason}</p>
                    <Button asChild size="sm" className="mt-3">
                      <Link href={`/candidates/${extras.recommendation.candidate_id}`}>
                        {extras.recommendation.action} <ArrowUpRight className="h-3.5 w-3.5" />
                      </Link>
                    </Button>
                  </>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    No waiting candidates — your pipeline is fully in motion.
                  </p>
                )}
              </CardContent>
            </Card>

            {/* Quick actions */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Zap className="h-4 w-4 text-amber-500" /> Quick Actions
                </CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-2 gap-2">
                {(
                  [
                    ["New job with AI", Wand2, "/jobs/generate"],
                    ["Upload CVs", Upload, "/candidates"],
                    ["Compare candidates", GitCompareArrows, "/compare"],
                    ["View reports", TrendingUp, "/analytics"],
                  ] as const
                ).map(([label, Icon, href]) => (
                  <Button key={label} asChild variant="outline" size="sm" className="justify-start">
                    <Link href={href}>
                      <Icon className="h-3.5 w-3.5 text-primary" /> {label}
                    </Link>
                  </Button>
                ))}
              </CardContent>
            </Card>
          </div>

          {/* Recent candidate / job activity */}
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-4 w-4 text-primary" /> Recent Candidates
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-1">
                {extras.recent_candidates.map((c) => (
                  <Link
                    key={c.id}
                    href={`/candidates/${c.id}`}
                    className="flex items-center justify-between rounded-lg px-2 py-1.5 text-xs transition-colors hover:bg-accent"
                  >
                    <span className="font-medium">{c.name}</span>
                    <span className="text-muted-foreground">{c.title || "—"}{c.created_at ? ` · ${timeAgo(c.created_at)}` : ""}</span>
                  </Link>
                ))}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Briefcase className="h-4 w-4 text-primary" /> Recent Jobs
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-1">
                {extras.recent_jobs.map((j) => (
                  <Link
                    key={j.id}
                    href={`/jobs/${j.id}`}
                    className="flex items-center justify-between rounded-lg px-2 py-1.5 text-xs transition-colors hover:bg-accent"
                  >
                    <span className="font-medium">{j.title}</span>
                    <span className="text-muted-foreground">{j.status}{j.created_at ? ` · ${timeAgo(j.created_at)}` : ""}</span>
                  </Link>
                ))}
              </CardContent>
            </Card>
          </div>
        </motion.div>
      )}

      {/* Hiring progress + AI insights */}
      <div className="grid gap-4 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="lg:col-span-2"
        >
          <Card>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <div>
                <CardTitle>Application Trend</CardTitle>
                <p className="mt-1 text-xs text-muted-foreground">Last 14 days</p>
              </div>
              <div className="flex items-center gap-4 text-xs text-muted-foreground">
                <span className="flex items-center gap-1.5">
                  <Target className="h-3.5 w-3.5 text-primary" />
                  Avg match {data.cards.avg_match_score}%
                </span>
                <span className="flex items-center gap-1.5">
                  <TrendingUp className="h-3.5 w-3.5 text-emerald-500" />
                  {data.cards.hires_in_progress} offer{data.cards.hires_in_progress === 1 ? "" : "s"} out
                </span>
              </div>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={210}>
                <AreaChart data={data.trend} margin={{ top: 4, right: 4, left: -24, bottom: 0 }}>
                  <defs>
                    <linearGradient id="appGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#6366f1" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 10, fill: "var(--muted-foreground)" }} tickLine={false} axisLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "var(--muted-foreground)" }} tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      background: "var(--card)",
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="applications"
                    stroke="#6366f1"
                    strokeWidth={2}
                    fill="url(#appGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.26 }}>
          <Card className="h-full border-primary/20 bg-gradient-to-b from-primary/[0.04] to-transparent">
            <CardHeader className="flex-row items-center gap-2 space-y-0">
              <Sparkles className="h-4 w-4 text-primary" />
              <CardTitle>AI Insights</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.insights.map((ins, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.3 + i * 0.08 }}
                  className="flex gap-2.5 rounded-lg bg-card p-3 text-xs leading-relaxed shadow-sm"
                >
                  <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                  {ins}
                </motion.div>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Funnel + interviews + tasks/activity */}
      <div className="grid gap-4 lg:grid-cols-3">
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <Card className="h-full">
            <CardHeader>
              <CardTitle>Recruitment Funnel</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={210}>
                <BarChart data={data.funnel} layout="vertical" margin={{ left: 8, right: 12 }}>
                  <XAxis type="number" hide />
                  <YAxis
                    type="category"
                    dataKey="stage"
                    width={70}
                    tick={{ fontSize: 10, fill: "var(--muted-foreground)" }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    cursor={{ fill: "var(--accent)" }}
                    contentStyle={{
                      background: "var(--card)",
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={16}>
                    {data.funnel.map((_, i) => (
                      <Cell key={i} fill={FUNNEL_COLORS[i % FUNNEL_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.34 }}>
          <Card className="h-full">
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle>Upcoming Interviews</CardTitle>
              <Link href="/interviews" className="flex items-center gap-0.5 text-xs text-primary hover:underline">
                View all <ArrowUpRight className="h-3 w-3" />
              </Link>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {data.upcoming_interviews.length === 0 && (
                <p className="py-8 text-center text-xs text-muted-foreground">
                  No interviews scheduled yet.
                </p>
              )}
              {data.upcoming_interviews.map((iv) => (
                <div key={iv.id} className="flex items-center gap-3 rounded-lg border border-border p-2.5">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-amber-500/10">
                    <CalendarClock className="h-4 w-4 text-amber-500" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-medium">{iv.candidate_name}</p>
                    <p className="truncate text-[10px] text-muted-foreground">{iv.job_title}</p>
                  </div>
                  <p className="shrink-0 text-[10px] font-medium text-muted-foreground">
                    {formatDateTime(iv.scheduled_at)}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.38 }}>
          <Card className="h-full">
            <CardHeader className="flex-row items-center gap-2 space-y-0">
              <ListTodo className="h-4 w-4 text-primary" />
              <CardTitle>Today&apos;s Tasks</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <form onSubmit={addTask} className="flex gap-2">
                <input
                  value={newTask}
                  onChange={(e) => setNewTask(e.target.value)}
                  placeholder="Add a task…"
                  className="h-8 flex-1 rounded-lg border border-border bg-background px-2.5 text-xs focus:outline-none focus:ring-2 focus:ring-ring"
                />
                <Button
                  type="submit"
                  size="icon"
                  className="h-8 w-8"
                  aria-label="Add task"
                  disabled={!newTask.trim()}
                >
                  <Plus className="h-3.5 w-3.5" />
                </Button>
              </form>
              <div className="max-h-44 space-y-1 overflow-y-auto">
                {tasks.map((t) => (
                  <div
                    key={t.id}
                    className="group flex items-center gap-2 rounded-lg px-1.5 py-1.5 transition-colors hover:bg-accent"
                  >
                    <button
                      onClick={() => toggleTask(t.id)}
                      aria-label={t.done ? "Mark task as not done" : "Mark task as done"}
                      className="shrink-0"
                    >
                      {t.done ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                      ) : (
                        <Circle className="h-4 w-4 text-muted-foreground" />
                      )}
                    </button>
                    <p
                      className={cn(
                        "flex-1 text-xs",
                        t.done && "text-muted-foreground line-through"
                      )}
                    >
                      {t.title}
                    </p>
                    <span
                      className={cn(
                        "shrink-0 rounded-full px-1.5 text-[9px] font-medium",
                        t.priority === "High"
                          ? "bg-rose-500/10 text-rose-500"
                          : t.priority === "Medium"
                            ? "bg-amber-500/10 text-amber-600"
                            : "bg-muted text-muted-foreground"
                      )}
                    >
                      {t.priority}
                    </span>
                    <button
                      onClick={() => deleteTask(t.id)}
                      aria-label="Delete task"
                      className="shrink-0 text-muted-foreground opacity-0 transition-opacity hover:text-rose-500 focus-visible:opacity-100 group-hover:opacity-100"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                ))}
                {tasks.length === 0 && (
                  <p className="py-6 text-center text-xs text-muted-foreground">All clear ✨</p>
                )}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      {/* Recent activity */}
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.42 }}>
        <Card>
          <CardHeader>
            <CardTitle>Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-1">
              {activities.map((a) => (
                <div key={a.id} className="flex items-center gap-3 rounded-lg px-2 py-2 transition-colors hover:bg-accent">
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-muted">
                    {KIND_ICONS[a.kind] || KIND_ICONS.info}
                  </div>
                  <p className="flex-1 truncate text-xs">{a.message}</p>
                  <p className="shrink-0 text-[10px] text-muted-foreground">{timeAgo(a.created_at)}</p>
                </div>
              ))}
              {activities.length === 0 && (
                <p className="py-6 text-center text-xs text-muted-foreground">No activity yet.</p>
              )}
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
