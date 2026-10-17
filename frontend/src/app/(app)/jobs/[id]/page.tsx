"use client";

import { motion } from "framer-motion";
import {
  ArrowLeft,
  Briefcase,
  Building2,
  CalendarDays,
  CircleDollarSign,
  ClipboardList,
  Download,
  MapPin,
  Pencil,
  Plus,
  Sparkles,
  User as UserIcon,
  Users,
} from "lucide-react";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";

import { JobFormDialog } from "@/components/jobs/job-form";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Avatar, EmptyState, Progress, Skeleton } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Application, Candidate, Job } from "@/lib/types";
import { avatarColor, formatDate, scoreBg, scoreColor } from "@/lib/utils";

export default function JobDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [job, setJob] = useState<Job | null>(null);
  const [apps, setApps] = useState<Application[]>([]);
  const [editOpen, setEditOpen] = useState(false);
  const [addOpen, setAddOpen] = useState(false);
  const [pool, setPool] = useState<Candidate[]>([]);
  const [notFound, setNotFound] = useState(false);

  const load = useCallback(async () => {
    try {
      const [j, a] = await Promise.all([
        api.get<Job>(`/api/jobs/${id}`),
        api.get<Application[]>(`/api/applications?job_id=${id}`),
      ]);
      setJob(j);
      setApps(a);
    } catch {
      setNotFound(true);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const openAdd = async () => {
    setAddOpen(true);
    try {
      const all = await api.get<Candidate[]>("/api/candidates");
      const linked = new Set(apps.map((a) => a.candidate_id));
      setPool(all.filter((c) => !linked.has(c.id)));
    } catch {
      toast.error("Failed to load candidates");
    }
  };

  const addCandidate = async (candidateId: number) => {
    try {
      await api.post("/api/applications", { job_id: Number(id), candidate_id: candidateId });
      toast.success("Candidate added to pipeline");
      setAddOpen(false);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to add candidate");
    }
  };

  if (notFound) {
    return (
      <EmptyState
        icon={Briefcase}
        title="Job not found"
        action={<Button asChild><Link href="/jobs"><ArrowLeft className="h-4 w-4" /> Back to jobs</Link></Button>}
      />
    );
  }

  if (!job) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-32" />
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-64 lg:col-span-2" />
          <Skeleton className="h-64" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <Link href="/jobs" className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground">
        <ArrowLeft className="h-3.5 w-3.5" /> All jobs
      </Link>

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
        <Card>
          <CardContent className="p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-3">
                  <h1 className="text-xl font-bold tracking-tight">{job.title}</h1>
                  <Badge variant={job.status === "Open" ? "success" : "secondary"}>{job.status}</Badge>
                </div>
                <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1"><Building2 className="h-3.5 w-3.5" /> {job.department}</span>
                  <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {job.location} · {job.work_mode}</span>
                  <span className="flex items-center gap-1"><UserIcon className="h-3.5 w-3.5" /> {job.hiring_manager || "No hiring manager"}</span>
                  <span className="flex items-center gap-1"><CalendarDays className="h-3.5 w-3.5" /> Deadline {formatDate(job.deadline)}</span>
                  {job.salary_max > 0 && (
                    <span className="flex items-center gap-1 font-medium text-foreground">
                      <CircleDollarSign className="h-3.5 w-3.5" />
                      {job.currency} {job.salary_min.toLocaleString()} – {job.salary_max.toLocaleString()}
                    </span>
                  )}
                </div>
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={async () => {
                    try {
                      await api.download(`/api/reports/job/${job.id}`, "job_report.pdf");
                      toast.success("Job report downloaded");
                    } catch {
                      toast.error("Export failed");
                    }
                  }}
                >
                  <Download className="h-3.5 w-3.5" /> Export PDF
                </Button>
                <Button variant="outline" size="sm" onClick={() => setEditOpen(true)}>
                  <Pencil className="h-3.5 w-3.5" /> Edit
                </Button>
                <Button size="sm" onClick={openAdd}>
                  <Plus className="h-3.5 w-3.5" /> Add candidate
                </Button>
              </div>
            </div>
            {job.summary && <p className="mt-4 max-w-3xl text-sm leading-relaxed text-muted-foreground">{job.summary}</p>}
          </CardContent>
        </Card>
      </motion.div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Candidates */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 }} className="lg:col-span-2">
          <Card>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle className="flex items-center gap-2">
                <Users className="h-4 w-4 text-primary" /> Candidates ({apps.length})
              </CardTitle>
              <Link href="/ranking" className="text-xs text-primary hover:underline">Open ranking →</Link>
            </CardHeader>
            <CardContent className="space-y-2">
              {apps.length === 0 && (
                <EmptyState
                  icon={Users}
                  title="No candidates yet"
                  description="Add candidates from your talent pool or upload new CVs."
                  action={<Button size="sm" onClick={openAdd}><Plus className="h-3.5 w-3.5" /> Add candidate</Button>}
                />
              )}
              {apps.map((a) => (
                <Link
                  key={a.id}
                  href={`/candidates/${a.candidate_id}`}
                  className="flex items-center gap-3 rounded-lg border border-border p-3 transition-colors hover:bg-accent"
                >
                  <Avatar name={a.candidate_name} color={avatarColor(a.candidate_name)} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{a.candidate_name}</p>
                    <p className="truncate text-xs text-muted-foreground">{a.candidate_title || "—"}</p>
                  </div>
                  <Badge variant="outline">{a.stage}</Badge>
                  <div className="w-28">
                    <div className="mb-1 flex justify-between text-[10px]">
                      <span className="text-muted-foreground">Match</span>
                      <span className={`font-semibold ${scoreColor(a.match_score)}`}>{a.match_score.toFixed(0)}%</span>
                    </div>
                    <Progress value={a.match_score} barClassName={scoreBg(a.match_score)} />
                  </div>
                </Link>
              ))}
            </CardContent>
          </Card>
        </motion.div>

        {/* JD detail */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.14 }} className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-primary" /> Skills
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div>
                <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">Required</p>
                <div className="flex flex-wrap gap-1.5">
                  {job.required_skills.map((s) => <Badge key={s}>{s}</Badge>)}
                  {job.required_skills.length === 0 && <p className="text-xs text-muted-foreground">None listed</p>}
                </div>
              </div>
              <div>
                <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">Preferred</p>
                <div className="flex flex-wrap gap-1.5">
                  {job.preferred_skills.map((s) => <Badge key={s} variant="secondary">{s}</Badge>)}
                  {job.preferred_skills.length === 0 && <p className="text-xs text-muted-foreground">None listed</p>}
                </div>
              </div>
              {job.soft_skills.length > 0 && (
                <div>
                  <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">Soft skills</p>
                  <ul className="space-y-1 text-xs text-muted-foreground">
                    {job.soft_skills.map((s) => <li key={s}>· {s}</li>)}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>

          {job.responsibilities.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ClipboardList className="h-4 w-4 text-primary" /> Responsibilities
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5 text-xs leading-relaxed text-muted-foreground">
                  {job.responsibilities.map((r, i) => (
                    <li key={i} className="flex gap-2">
                      <span className="text-primary">•</span> {r}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}
        </motion.div>
      </div>

      <JobFormDialog open={editOpen} onOpenChange={setEditOpen} job={job} onSaved={(j) => setJob(j)} />

      <Dialog open={addOpen} onOpenChange={setAddOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add candidate to pipeline</DialogTitle>
            <DialogDescription>AI will compute a match score automatically.</DialogDescription>
          </DialogHeader>
          <div className="max-h-80 space-y-1.5 overflow-y-auto">
            {pool.length === 0 && (
              <p className="py-6 text-center text-xs text-muted-foreground">
                Everyone in your talent pool is already linked to this job.
              </p>
            )}
            {pool.map((c) => (
              <button
                key={c.id}
                onClick={() => addCandidate(c.id)}
                className="flex w-full items-center gap-3 rounded-lg border border-border p-2.5 text-left transition-colors hover:border-primary/40 hover:bg-accent"
              >
                <Avatar name={c.name} color={avatarColor(c.name)} size="sm" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-medium">{c.name}</p>
                  <p className="truncate text-[10px] text-muted-foreground">
                    {c.current_title} · {c.years_experience.toFixed(0)} yrs
                  </p>
                </div>
                <Plus className="h-4 w-4 text-muted-foreground" />
              </button>
            ))}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
