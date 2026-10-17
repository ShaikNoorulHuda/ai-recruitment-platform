"use client";

import { motion } from "framer-motion";
import { BarChart3, Clock, Download, Gauge, Target } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Funnel,
  FunnelChart,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, Skeleton, Spinner } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { api } from "@/lib/api";
import type { AnalyticsData, ExecAnalytics } from "@/lib/types";
import { cn } from "@/lib/utils";

const FUNNEL_COLORS = ["#6366f1", "#8b5cf6", "#a855f7", "#d946ef", "#10b981", "#f43f5e"];
const BUCKET_COLORS = ["#f43f5e", "#f59e0b", "#eab308", "#84cc16", "#10b981"];

const tooltipStyle = {
  background: "var(--card)",
  border: "1px solid var(--border)",
  borderRadius: 10,
  fontSize: 12,
};

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState("");
  const [exec, setExec] = useState<ExecAnalytics | null>(null);
  const [deptFilter, setDeptFilter] = useState("all");
  const [locFilter, setLocFilter] = useState("all");

  useEffect(() => {
    const params = new URLSearchParams();
    if (deptFilter !== "all") params.set("department", deptFilter);
    if (locFilter !== "all") params.set("location", locFilter);
    api.get<ExecAnalytics>(`/api/analytics/executive?${params}`).then(setExec).catch(() => {});
  }, [deptFilter, locFilter]);

  const downloadReport = async (kind: string, label: string) => {
    setDownloading(kind);
    try {
      await api.download(`/api/reports/${kind}`, `${kind}_report.pdf`);
      toast.success(`${label} report downloaded`);
    } catch {
      toast.error("Report download failed");
    } finally {
      setDownloading("");
    }
  };

  useEffect(() => {
    api
      .get<AnalyticsData>("/api/analytics")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"));
  }, []);

  if (error) {
    return <EmptyState icon={BarChart3} title="Could not load analytics" description={error} />;
  }

  if (!data) {
    return (
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          {[...Array(3)].map((_, i) => <Skeleton key={i} className="h-24" />)}
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-72" />)}
        </div>
      </div>
    );
  }

  const maxSkill = Math.max(1, ...data.candidates_by_skill.map((s) => s.count));

  const stats = [
    { label: "Total applications", value: data.total_applications, icon: BarChart3, color: "text-indigo-500" },
    { label: "Average match score", value: `${data.avg_match_score}%`, icon: Target, color: "text-emerald-500" },
    { label: "Avg days in pipeline", value: data.avg_days_in_pipeline, icon: Clock, color: "text-amber-500" },
  ];

  return (
    <div className="space-y-4">
      {/* V1.1: PDF report exports */}
      <div className="flex flex-wrap items-center justify-end gap-2">
        {(
          [
            ["analytics", "Analytics"],
            ["pipeline", "Pipeline"],
            ["interviews", "Interviews"],
          ] as const
        ).map(([kind, label]) => (
          <Button
            key={kind}
            variant="outline"
            size="sm"
            disabled={downloading !== ""}
            onClick={() => downloadReport(kind, label)}
          >
            {downloading === kind ? <Spinner /> : <Download className="h-3.5 w-3.5" />}
            {label} PDF
          </Button>
        ))}
      </div>

      {/* V2.0: executive dashboard */}
      {exec && (
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <Card>
            <CardHeader className="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
              <CardTitle className="flex items-center gap-2">
                <Gauge className="h-4 w-4 text-primary" /> Executive Dashboard
              </CardTitle>
              <div className="flex gap-2">
                <Select value={deptFilter} onValueChange={setDeptFilter}>
                  <SelectTrigger className="h-8 w-40 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All departments</SelectItem>
                    {exec.filters.departments.map((d) => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                  </SelectContent>
                </Select>
                <Select value={locFilter} onValueChange={setLocFilter}>
                  <SelectTrigger className="h-8 w-40 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All locations</SelectItem>
                    {exec.filters.locations.map((l) => <SelectItem key={l} value={l}>{l}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-x-8 gap-y-5 sm:grid-cols-4">
                {(
                  [
                    ["Time to hire", `${exec.kpis.time_to_hire_days}d`, "application → offer"],
                    ["Time to fill", `${exec.kpis.time_to_fill_days}d`, "job open → first offer"],
                    ["Offer acceptance", `${exec.kpis.offer_acceptance_rate}%`, "of offers extended"],
                    ["Interview conversion", `${exec.kpis.interview_conversion_rate}%`, "interview → offer"],
                    ["Apps per job", exec.kpis.applications_per_job, "average"],
                    ["Total applications", exec.kpis.total_applications, "in scope"],
                    ["Open jobs", exec.kpis.open_jobs, "actively hiring"],
                    ["Recruiter actions", exec.kpis.recruiter_actions_week, "last 7 days"],
                  ] as const
                ).map(([label, value, sub]) => (
                  <div key={label}>
                    <p className="text-2xl font-bold tracking-tight text-primary">{value}</p>
                    <p className="text-[11px] font-medium">{label}</p>
                    <p className="text-[10px] text-muted-foreground">{sub}</p>
                  </div>
                ))}
              </div>

              <div className="mt-8 grid gap-8 lg:grid-cols-3">
                {(
                  [
                    ["Candidate Sources", exec.sources.map((s) => [s.source, s.count] as const)],
                    ["Department Hiring", exec.departments.map((d) => [d.department, d.applications] as const)],
                    ["Top Locations", exec.locations.slice(0, 6).map((l) => [l.location, l.count] as const)],
                  ] as const
                ).map(([title, rows]) => {
                  const max = Math.max(1, ...rows.map(([, v]) => v));
                  return (
                    <div key={title}>
                      <p className="mb-3 text-xs font-semibold">{title}</p>
                      <div className="space-y-2">
                        {rows.map(([label, value]) => (
                          <div key={label} className="flex items-center gap-2 text-[11px]">
                            <span className="w-28 truncate text-muted-foreground">{label}</span>
                            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500"
                                style={{ width: `${(value / max) * 100}%` }}
                              />
                            </div>
                            <span className="w-8 text-right font-semibold">{value}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-8">
                <p className="mb-3 text-xs font-semibold">Language Diversity (talent pool)</p>
                <div className="flex flex-wrap gap-1.5">
                  {exec.languages.map((l) => (
                    <span key={l.language} className="rounded-full border border-border px-2.5 py-1 text-[10px] text-muted-foreground">
                      {l.language} <strong className="text-foreground">{l.count}</strong>
                    </span>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Stat row */}
      <div className="grid gap-4 sm:grid-cols-3">
        {stats.map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.06 }}>
            <Card>
              <CardContent className="flex items-center gap-4 p-5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-muted">
                  <s.icon className={cn("h-5 w-5", s.color)} />
                </div>
                <div>
                  <p className="text-2xl font-bold tracking-tight">{s.value}</p>
                  <p className="text-xs text-muted-foreground">{s.label}</p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Funnel */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
          <Card>
            <CardHeader>
              <CardTitle>Hiring Funnel</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={260}>
                <FunnelChart margin={{ right: 80 }}>
                  <Tooltip contentStyle={tooltipStyle} />
                  <Funnel
                    dataKey="count"
                    data={data.funnel
                      .filter((f) => f.stage !== "Rejected")
                      .map((f, i) => ({ ...f, fill: FUNNEL_COLORS[i] }))}
                    isAnimationActive
                  >
                    <LabelList dataKey="stage" position="right" fill="var(--muted-foreground)" fontSize={11} />
                  </Funnel>
                </FunnelChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        {/* Score distribution */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
          <Card>
            <CardHeader>
              <CardTitle>Match Score Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={data.score_distribution} margin={{ left: -24 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="bucket" tick={{ fontSize: 10, fill: "var(--muted-foreground)" }} tickLine={false} axisLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: "var(--muted-foreground)" }} tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip cursor={{ fill: "var(--accent)" }} contentStyle={tooltipStyle} />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {data.score_distribution.map((_, i) => (
                      <Cell key={i} fill={BUCKET_COLORS[i % BUCKET_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </motion.div>

        {/* Skills heatmap */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }}>
          <Card>
            <CardHeader>
              <CardTitle>Candidates by Skill</CardTitle>
              <p className="text-xs text-muted-foreground">Talent pool skills heatmap</p>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2">
                {data.candidates_by_skill.map((s) => {
                  const intensity = s.count / maxSkill;
                  return (
                    <div
                      key={s.skill}
                      className="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-transform hover:scale-105"
                      style={{
                        backgroundColor: `color-mix(in oklch, var(--primary) ${Math.round(intensity * 75) + 8}%, transparent)`,
                        color: intensity > 0.55 ? "white" : "var(--foreground)",
                      }}
                      title={`${s.count} candidate${s.count === 1 ? "" : "s"}`}
                    >
                      {s.skill}
                      <span className="rounded-full bg-black/10 px-1.5 text-[10px] dark:bg-white/10">{s.count}</span>
                    </div>
                  );
                })}
                {data.candidates_by_skill.length === 0 && (
                  <p className="text-xs text-muted-foreground">Upload candidates to see the skills map.</p>
                )}
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Job stats */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Gauge className="h-4 w-4 text-primary" /> Per-Job Performance
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0 pb-2">
              <div className="grid grid-cols-[1fr_auto_auto_auto_auto] gap-x-4 px-5 pb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                <span>Job</span>
                <span className="text-right">Apps</span>
                <span className="text-right">Avg match</span>
                <span className="text-right">Interviewing</span>
                <span className="text-right">Offers</span>
              </div>
              {data.job_stats.map((j, i) => (
                <div
                  key={j.id ?? `${j.job}-${i}`}
                  className="grid grid-cols-[1fr_auto_auto_auto_auto] items-center gap-x-4 border-t border-border px-5 py-2.5 text-xs transition-colors hover:bg-accent"
                >
                  <span className="truncate font-medium">{j.job}</span>
                  <span className="text-right">{j.applications}</span>
                  <span className={cn("text-right font-semibold", j.avg_match >= 75 ? "text-emerald-500" : j.avg_match >= 55 ? "text-amber-500" : "text-muted-foreground")}>
                    {j.avg_match ? `${j.avg_match}%` : "—"}
                  </span>
                  <span className="text-right">{j.in_interview}</span>
                  <span className="text-right">{j.offers}</span>
                </div>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
}
