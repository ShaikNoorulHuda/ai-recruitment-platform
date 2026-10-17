"use client";

import { motion } from "framer-motion";
import { Check, GitCompareArrows, Sparkles, X } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, EmptyState, Skeleton, Spinner } from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Candidate, CompareResult, Job } from "@/lib/types";
import { avatarColor, cn } from "@/lib/utils";

const MAX = 5;

function scoreColor(v: number): string {
  if (v >= 80) return "text-emerald-500";
  if (v >= 60) return "text-amber-500";
  return "text-rose-500";
}

export default function ComparePage() {
  const [candidates, setCandidates] = useState<Candidate[] | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [jobId, setJobId] = useState("none");
  const [result, setResult] = useState<CompareResult | null>(null);
  const [comparing, setComparing] = useState(false);

  useEffect(() => {
    api.get<Candidate[]>("/api/candidates").then(setCandidates).catch(() => setCandidates([]));
    api.get<Job[]>("/api/jobs?status=Open").then(setJobs).catch(() => {});
  }, []);

  const toggle = (id: number) => {
    setSelected((prev) =>
      prev.includes(id)
        ? prev.filter((x) => x !== id)
        : prev.length >= MAX
          ? (toast.info(`You can compare up to ${MAX} candidates`), prev)
          : [...prev, id]
    );
  };

  const run = async () => {
    setComparing(true);
    try {
      const res = await api.post<CompareResult>("/api/candidates/compare", {
        candidate_ids: selected,
        job_id: jobId !== "none" ? Number(jobId) : null,
      });
      setResult(res);
      toast.success("Comparison ready");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Comparison failed");
    } finally {
      setComparing(false);
    }
  };

  const rows: { label: string; render: (r: CompareResult["candidates"][number]) => React.ReactNode }[] = [
    {
      label: "AI Match Score",
      render: (r) => (
        <span className={cn("text-lg font-bold", scoreColor(r.match_score))}>
          {r.match_score.toFixed(0)}%
        </span>
      ),
    },
    { label: "Experience", render: (r) => `${r.years_experience.toFixed(0)} years` },
    {
      label: "Skills",
      render: (r) => (
        <div className="flex flex-wrap gap-1">
          {r.skills.slice(0, 6).map((s) => (
            <Badge key={s} variant="secondary">{s}</Badge>
          ))}
          {r.skills.length > 6 && <Badge variant="outline">+{r.skills.length - 6}</Badge>}
        </div>
      ),
    },
    {
      label: "Education",
      render: (r) =>
        r.education.length
          ? r.education.map((e, i) => <p key={i} className="text-xs">{e.degree} · {e.school}</p>)
          : <span className="text-muted-foreground">—</span>,
    },
    {
      label: "Certifications",
      render: (r) =>
        r.certificates.length
          ? r.certificates.map((c, i) => <p key={i} className="text-xs">{c}</p>)
          : <span className="text-muted-foreground">None</span>,
    },
    {
      label: "Projects",
      render: (r) =>
        r.projects.length
          ? r.projects.slice(0, 2).map((p, i) => <p key={i} className="text-xs">{p.name}</p>)
          : <span className="text-muted-foreground">—</span>,
    },
    {
      label: "Strengths",
      render: (r) => (
        <ul className="space-y-1">
          {r.strengths.slice(0, 3).map((s, i) => (
            <li key={i} className="flex items-start gap-1.5 text-xs">
              <Check className="mt-0.5 h-3 w-3 shrink-0 text-emerald-500" />{s}
            </li>
          ))}
        </ul>
      ),
    },
    {
      label: "Weaknesses",
      render: (r) => (
        <ul className="space-y-1">
          {r.weaknesses.slice(0, 3).map((s, i) => (
            <li key={i} className="flex items-start gap-1.5 text-xs">
              <X className="mt-0.5 h-3 w-3 shrink-0 text-rose-500" />{s}
            </li>
          ))}
        </ul>
      ),
    },
    {
      label: "Missing Skills",
      render: (r) =>
        r.missing_skills.length ? (
          <div className="flex flex-wrap gap-1">
            {r.missing_skills.map((s) => (
              <Badge key={s} variant="outline" className="border-rose-500/40 text-rose-500">{s}</Badge>
            ))}
          </div>
        ) : (
          <span className="flex items-center gap-1 text-xs text-emerald-500">
            <Check className="h-3 w-3" /> Full coverage
          </span>
        ),
    },
    { label: "Recommended Salary", render: (r) => <span className="text-xs font-medium">{r.recommended_salary}</span> },
    {
      label: "Hiring Recommendation",
      render: (r) => (
        <Badge
          className={cn(
            r.recommendation === "Strong hire" && "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
            r.recommendation === "Hire" && "bg-sky-500/15 text-sky-600 dark:text-sky-400",
            r.recommendation === "Interview further" && "bg-amber-500/15 text-amber-600 dark:text-amber-400",
            r.recommendation === "Hold" && "bg-muted text-muted-foreground"
          )}
        >
          {r.recommendation}
        </Badge>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      {/* Selection toolbar */}
      <Card>
        <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2 text-sm font-medium">
            <GitCompareArrows className="h-4 w-4 text-primary" />
            Select 2–{MAX} candidates
            <Badge variant="secondary">{selected.length} selected</Badge>
          </div>
          <div className="flex flex-1 flex-wrap items-center justify-end gap-2">
            <Select value={jobId} onValueChange={setJobId}>
              <SelectTrigger className="w-60">
                <SelectValue placeholder="Compare against job (optional)" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">No job — general comparison</SelectItem>
                {jobs.map((j) => (
                  <SelectItem key={j.id} value={String(j.id)}>{j.title}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button onClick={run} disabled={selected.length < 2 || comparing}>
              {comparing ? <Spinner /> : <Sparkles className="h-4 w-4" />}
              Compare with AI
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Candidate picker */}
      {candidates === null ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(8)].map((_, i) => <Skeleton key={i} className="h-16" />)}
        </div>
      ) : candidates.length === 0 ? (
        <EmptyState icon={GitCompareArrows} title="No candidates yet" description="Upload CVs first, then compare them here." />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {candidates.map((c) => {
            const active = selected.includes(c.id);
            return (
              <button
                key={c.id}
                onClick={() => toggle(c.id)}
                aria-pressed={active}
                className={cn(
                  "flex items-center gap-3 rounded-xl border p-3 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                  active ? "border-primary bg-primary/5 shadow-sm" : "border-border bg-card hover:border-primary/40"
                )}
              >
                <Avatar name={c.name} color={avatarColor(c.name)} size="sm" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-semibold">{c.name}</p>
                  <p className="truncate text-[11px] text-muted-foreground">{c.current_title || "—"}</p>
                </div>
                {active && <Check className="h-4 w-4 shrink-0 text-primary" />}
              </button>
            );
          })}
        </div>
      )}

      {/* Results */}
      {result && (
        <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
          <Card className="border-primary/30 bg-primary/5">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-primary" /> AI Verdict
                {result.job && <Badge variant="secondary">vs {result.job.title}</Badge>}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p
                className="text-sm leading-relaxed"
                dangerouslySetInnerHTML={{
                  __html: result.ai_summary.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>"),
                }}
              />
            </CardContent>
          </Card>

          <Card>
            <CardContent className="overflow-x-auto p-0">
              <table className="w-full min-w-[720px] border-collapse text-sm">
                <thead>
                  <tr>
                    <th className="w-44 border-b border-border p-3 text-left text-xs font-medium text-muted-foreground" scope="col">
                      Criteria
                    </th>
                    {result.candidates.map((r, i) => (
                      <th key={r.id} className="border-b border-border p-3 text-left" scope="col">
                        <div className="flex items-center gap-2">
                          <Avatar name={r.name} color={avatarColor(r.name)} size="sm" />
                          <div>
                            <p className="text-xs font-semibold">
                              {r.name} {i === 0 && <span aria-label="Top ranked">🏆</span>}
                            </p>
                            <p className="text-[10px] font-normal text-muted-foreground">{r.current_title}</p>
                          </div>
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.label} className="align-top">
                      <th
                        scope="row"
                        className="border-b border-border p-3 text-left text-xs font-medium text-muted-foreground"
                      >
                        {row.label}
                      </th>
                      {result.candidates.map((r) => (
                        <td key={r.id} className="border-b border-border p-3">{row.render(r)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </motion.div>
      )}
    </div>
  );
}
