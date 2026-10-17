"use client";

import { motion } from "framer-motion";
import { ArrowUpDown, Trophy } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Avatar, EmptyState, Progress, Skeleton } from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import { STAGES, type Application, type Job } from "@/lib/types";
import { avatarColor, cn, scoreBg, scoreColor, trafficLight } from "@/lib/utils";

type SortKey = "match_score" | "skills_match" | "experience_match" | "education_match";

const LIGHT_STYLES = {
  green: "bg-emerald-500",
  yellow: "bg-amber-500",
  red: "bg-rose-500",
};

export default function RankingPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState<string>("");
  const [apps, setApps] = useState<Application[] | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>("match_score");
  const [sortDesc, setSortDesc] = useState(true);
  const [stageFilter, setStageFilter] = useState("all");
  const [lightFilter, setLightFilter] = useState("all");

  useEffect(() => {
    api
      .get<Job[]>("/api/jobs")
      .then((js) => {
        const active = js.filter((j) => j.status !== "Archived");
        setJobs(active);
        if (active.length) setJobId(String(active[0].id));
        else setApps([]);
      })
      .catch(() => toast.error("Failed to load jobs"));
  }, []);

  const load = useCallback(async () => {
    if (!jobId) return;
    setApps(null);
    try {
      setApps(await api.get<Application[]>(`/api/applications?job_id=${jobId}`));
    } catch {
      toast.error("Failed to load applications");
      setApps([]);
    }
  }, [jobId]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setSortDesc((d) => !d);
    else {
      setSortKey(key);
      setSortDesc(true);
    }
  };

  const filtered = (apps || [])
    .filter((a) => stageFilter === "all" || a.stage === stageFilter)
    .filter((a) => lightFilter === "all" || trafficLight(a.match_score) === lightFilter)
    .sort((a, b) => (sortDesc ? b[sortKey] - a[sortKey] : a[sortKey] - b[sortKey]));

  const columns: { key: SortKey; label: string }[] = [
    { key: "match_score", label: "AI Match" },
    { key: "skills_match", label: "Skills" },
    { key: "experience_match", label: "Experience" },
    { key: "education_match", label: "Education" },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <Select value={jobId} onValueChange={setJobId}>
          <SelectTrigger className="w-full sm:w-72">
            <SelectValue placeholder="Select a job" />
          </SelectTrigger>
          <SelectContent>
            {jobs.map((j) => (
              <SelectItem key={j.id} value={String(j.id)}>
                {j.title} ({j.applicant_count})
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <div className="flex gap-2">
          <Select value={stageFilter} onValueChange={setStageFilter}>
            <SelectTrigger className="w-36">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All stages</SelectItem>
              {STAGES.map((s) => (
                <SelectItem key={s} value={s}>{s}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={lightFilter} onValueChange={setLightFilter}>
            <SelectTrigger className="w-36">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All ratings</SelectItem>
              <SelectItem value="green">🟢 Strong (75+)</SelectItem>
              <SelectItem value="yellow">🟡 Possible (55–74)</SelectItem>
              <SelectItem value="red">🔴 Weak (&lt;55)</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {apps === null ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => <Skeleton key={i} className="h-20" />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Trophy}
          title="No candidates to rank"
          description={
            apps.length > 0
              ? "No candidates match the current filters."
              : "Add candidates to this job's pipeline first — upload CVs or assign from the talent pool."
          }
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            {/* Header row */}
            <div className="hidden items-center gap-4 border-b border-border px-5 py-3 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground md:flex">
              <span className="w-8">#</span>
              <span className="flex-1">Candidate</span>
              {columns.map((c) => (
                <button
                  key={c.key}
                  onClick={() => toggleSort(c.key)}
                  className={cn(
                    "flex w-24 items-center gap-1 transition-colors hover:text-foreground",
                    sortKey === c.key && "text-primary"
                  )}
                >
                  {c.label} <ArrowUpDown className="h-2.5 w-2.5" />
                </button>
              ))}
              <span className="w-20 text-center">Stage</span>
              <span className="w-12 text-center">Rating</span>
            </div>

            {filtered.map((a, i) => {
              const light = trafficLight(a.match_score);
              return (
                <motion.div
                  key={a.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: Math.min(i * 0.04, 0.4) }}
                >
                  <Link
                    href={`/candidates/${a.candidate_id}`}
                    className="flex flex-col gap-3 border-b border-border px-5 py-4 transition-colors last:border-0 hover:bg-accent md:flex-row md:items-center md:gap-4"
                  >
                    <span className={cn(
                      "hidden w-8 text-sm font-bold md:block",
                      i === 0 ? "text-amber-500" : i === 1 ? "text-slate-400" : i === 2 ? "text-orange-400" : "text-muted-foreground"
                    )}>
                      {i + 1}
                    </span>
                    <div className="flex flex-1 items-center gap-3">
                      <Avatar name={a.candidate_name} color={avatarColor(a.candidate_name)} />
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{a.candidate_name}</p>
                        <p className="truncate text-xs text-muted-foreground">{a.candidate_title || "—"}</p>
                      </div>
                    </div>
                    {columns.map((c) => (
                      <div key={c.key} className="flex items-center justify-between gap-2 md:w-24 md:flex-col md:items-stretch md:justify-center md:gap-1">
                        <span className="text-[10px] text-muted-foreground md:hidden">{c.label}</span>
                        <span className={cn("text-xs font-semibold md:text-center", scoreColor(a[c.key]))}>
                          {a[c.key].toFixed(0)}%
                        </span>
                        <Progress value={a[c.key]} barClassName={scoreBg(a[c.key])} className="hidden md:block" />
                      </div>
                    ))}
                    <div className="flex items-center justify-between md:w-20 md:justify-center">
                      <Badge variant="outline">{a.stage}</Badge>
                    </div>
                    <div className="hidden w-12 items-center justify-center md:flex">
                      <span className={cn("h-3 w-3 rounded-full shadow-sm", LIGHT_STYLES[light])} title={light} />
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
