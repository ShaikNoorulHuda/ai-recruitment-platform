"use client";

import { Kanban } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Avatar, EmptyState, Skeleton } from "@/components/ui/misc";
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
import { avatarColor, cn, scoreColor } from "@/lib/utils";

const STAGE_COLORS: Record<string, string> = {
  Applied: "bg-sky-500",
  Screening: "bg-violet-500",
  Interview: "bg-amber-500",
  Final: "bg-fuchsia-500",
  Offer: "bg-emerald-500",
  Rejected: "bg-rose-500",
};

export default function PipelinePage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState<string>("all");
  const [apps, setApps] = useState<Application[] | null>(null);
  const [dragging, setDragging] = useState<number | null>(null);
  const [overStage, setOverStage] = useState<string | null>(null);

  useEffect(() => {
    api.get<Job[]>("/api/jobs").then((js) => setJobs(js.filter((j) => j.status !== "Archived"))).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    try {
      const path = jobId === "all" ? "/api/applications" : `/api/applications?job_id=${jobId}`;
      setApps(await api.get<Application[]>(path));
    } catch {
      toast.error("Failed to load pipeline");
      setApps([]);
    }
  }, [jobId]);

  useEffect(() => {
    setApps(null);
    load();
  }, [load]);

  const moveTo = async (appId: number, stage: string) => {
    const app = apps?.find((a) => a.id === appId);
    if (!app || app.stage === stage) return;
    const prev = app.stage;
    setApps((cur) => cur?.map((a) => (a.id === appId ? { ...a, stage } : a)) ?? null);
    try {
      await api.patch(`/api/applications/${appId}/stage`, { stage });
      toast.success(`${app.candidate_name} → ${stage}`);
    } catch {
      setApps((cur) => cur?.map((a) => (a.id === appId ? { ...a, stage: prev } : a)) ?? null);
      toast.error("Failed to move candidate");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Select value={jobId} onValueChange={setJobId}>
          <SelectTrigger className="w-72">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All jobs</SelectItem>
            {jobs.map((j) => (
              <SelectItem key={j.id} value={String(j.id)}>{j.title}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <p className="hidden text-xs text-muted-foreground sm:block">
          Drag cards between stages — scores and activity update automatically.
        </p>
      </div>

      {apps === null ? (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
          {[...Array(6)].map((_, i) => <Skeleton key={i} className="h-96" />)}
        </div>
      ) : apps.length === 0 ? (
        <EmptyState
          icon={Kanban}
          title="Pipeline is empty"
          description="Upload CVs and attach them to a job, or add candidates from a job's detail page."
        />
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
          {STAGES.map((stage) => {
            const items = apps.filter((a) => a.stage === stage);
            return (
              <div
                key={stage}
                onDragOver={(e) => {
                  e.preventDefault();
                  setOverStage(stage);
                }}
                onDragLeave={() => setOverStage((s) => (s === stage ? null : s))}
                onDrop={(e) => {
                  e.preventDefault();
                  const id = Number(e.dataTransfer.getData("text/plain"));
                  if (id) moveTo(id, stage);
                  setOverStage(null);
                  setDragging(null);
                }}
                className={cn(
                  "flex min-h-[24rem] flex-col rounded-xl border bg-muted/30 p-2 transition-colors",
                  overStage === stage ? "border-primary/60 bg-primary/5" : "border-border"
                )}
              >
                <div className="mb-2 flex items-center gap-2 px-1.5 py-1">
                  <span className={cn("h-2 w-2 rounded-full", STAGE_COLORS[stage])} />
                  <p className="text-xs font-semibold">{stage}</p>
                  <span className="ml-auto rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
                    {items.length}
                  </span>
                </div>

                <div className="flex-1 space-y-2">
                  {items.map((a) => (
                    <div
                      key={a.id}
                      draggable
                      onDragStart={(e) => {
                        e.dataTransfer.setData("text/plain", String(a.id));
                        setDragging(a.id);
                      }}
                      onDragEnd={() => setDragging(null)}
                      className={cn(
                        "cursor-grab rounded-lg border border-border bg-card p-3 shadow-sm transition-all active:cursor-grabbing",
                        dragging === a.id && "opacity-50 ring-2 ring-primary/40"
                      )}
                    >
                      <div className="flex items-center gap-2">
                        <Avatar name={a.candidate_name} color={avatarColor(a.candidate_name)} size="sm" />
                        <div className="min-w-0 flex-1">
                          <Link
                            href={`/candidates/${a.candidate_id}`}
                            className="block truncate text-xs font-medium hover:text-primary"
                            draggable={false}
                          >
                            {a.candidate_name}
                          </Link>
                          <p className="truncate text-[10px] text-muted-foreground">{a.candidate_title || "—"}</p>
                        </div>
                      </div>
                      {jobId === "all" && (
                        <p className="mt-2 truncate text-[10px] text-muted-foreground">{a.job_title}</p>
                      )}
                      <div className="mt-2 flex items-center justify-between">
                        <Badge variant="secondary" className="text-[9px]">
                          Match
                        </Badge>
                        <span className={cn("text-[11px] font-bold", scoreColor(a.match_score))}>
                          {a.match_score.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                  {items.length === 0 && (
                    <div className="flex h-20 items-center justify-center rounded-lg border border-dashed border-border">
                      <p className="text-[10px] text-muted-foreground">Drop here</p>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
