"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Archive,
  Briefcase,
  Building2,
  CalendarDays,
  MapPin,
  MoreHorizontal,
  Pencil,
  Plus,
  Search,
  Trash2,
  Users,
  Wand2,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { JobFormDialog } from "@/components/jobs/job-form";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { EmptyState, Skeleton } from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Job } from "@/lib/types";
import { formatDate } from "@/lib/utils";

const STATUS_VARIANT: Record<string, "success" | "secondary" | "warning" | "danger"> = {
  Open: "success",
  Draft: "warning",
  Closed: "danger",
  Archived: "secondary",
};

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("all");
  const [department, setDepartment] = useState("all");
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Job | null>(null);
  const [deleting, setDeleting] = useState<Job | null>(null);
  const [menuFor, setMenuFor] = useState<number | null>(null);

  const load = useCallback(async () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (status !== "all") params.set("status", status);
    if (department !== "all") params.set("department", department);
    try {
      setJobs(await api.get<Job[]>(`/api/jobs?${params}`));
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to load jobs");
      setJobs([]);
    }
  }, [q, status, department]);

  useEffect(() => {
    const t = setTimeout(load, q ? 250 : 0);
    return () => clearTimeout(t);
  }, [load, q]);

  const onSaved = () => load();

  const archive = async (job: Job) => {
    try {
      await api.patch(`/api/jobs/${job.id}`, { status: job.status === "Archived" ? "Open" : "Archived" });
      toast.success(job.status === "Archived" ? "Job restored" : "Job archived");
      load();
    } catch {
      toast.error("Failed to update job");
    }
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    try {
      await api.delete(`/api/jobs/${deleting.id}`);
      toast.success("Job deleted");
      setDeleting(null);
      load();
    } catch {
      toast.error("Failed to delete job");
    }
  };

  const departments = ["Engineering", "Data", "Product", "Design", "Infrastructure", "Marketing", "Sales"];

  return (
    <div className="space-y-5" onClick={() => setMenuFor(null)}>
      {/* Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search jobs…"
            className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <div className="flex gap-2">
          <Select value={status} onValueChange={setStatus}>
            <SelectTrigger className="w-32">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              {["Open", "Draft", "Closed", "Archived"].map((s) => (
                <SelectItem key={s} value={s}>{s}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={department} onValueChange={setDepartment}>
            <SelectTrigger className="w-36">
              <SelectValue placeholder="Department" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All departments</SelectItem>
              {departments.map((d) => (
                <SelectItem key={d} value={d}>{d}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button variant="outline" asChild>
            <Link href="/jobs/generate">
              <Wand2 className="h-4 w-4" /> AI Writer
            </Link>
          </Button>
          <Button
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            <Plus className="h-4 w-4" /> New Job
          </Button>
        </div>
      </div>

      {/* Grid */}
      {jobs === null ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <Skeleton key={i} className="h-48" />
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No jobs found"
          description={q || status !== "all" ? "Try adjusting your search or filters." : "Create your first job or let AI draft one for you."}
          action={
            <div className="flex gap-2">
              <Button variant="outline" asChild>
                <Link href="/jobs/generate"><Wand2 className="h-4 w-4" /> AI Writer</Link>
              </Button>
              <Button onClick={() => { setEditing(null); setFormOpen(true); }}>
                <Plus className="h-4 w-4" /> New Job
              </Button>
            </div>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          <AnimatePresence>
            {jobs.map((job, i) => (
              <motion.div
                key={job.id}
                layout
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.97 }}
                transition={{ delay: Math.min(i * 0.04, 0.3), duration: 0.3 }}
              >
                <Card className="group relative h-full transition-all hover:-translate-y-0.5 hover:shadow-md">
                  <CardContent className="flex h-full flex-col p-5">
                    <div className="flex items-start justify-between gap-2">
                      <Link href={`/jobs/${job.id}`} className="min-w-0">
                        <h3 className="truncate text-sm font-semibold transition-colors hover:text-primary">
                          {job.title}
                        </h3>
                        <p className="mt-0.5 flex items-center gap-1 text-xs text-muted-foreground">
                          <Building2 className="h-3 w-3" /> {job.department}
                        </p>
                      </Link>
                      <div className="relative flex items-center gap-1.5">
                        <Badge variant={STATUS_VARIANT[job.status] || "secondary"}>{job.status}</Badge>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setMenuFor(menuFor === job.id ? null : job.id);
                          }}
                          className="rounded-md p-1 text-muted-foreground opacity-0 transition-all hover:bg-accent group-hover:opacity-100"
                        >
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                        {menuFor === job.id && (
                          <div className="absolute right-0 top-7 z-10 w-36 rounded-lg border border-border bg-popover p-1 shadow-lg">
                            <button
                              onClick={() => { setEditing(job); setFormOpen(true); setMenuFor(null); }}
                              className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-xs hover:bg-accent"
                            >
                              <Pencil className="h-3.5 w-3.5" /> Edit
                            </button>
                            <button
                              onClick={() => { archive(job); setMenuFor(null); }}
                              className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-xs hover:bg-accent"
                            >
                              <Archive className="h-3.5 w-3.5" />
                              {job.status === "Archived" ? "Restore" : "Archive"}
                            </button>
                            <button
                              onClick={() => { setDeleting(job); setMenuFor(null); }}
                              className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-xs text-rose-500 hover:bg-rose-500/10"
                            >
                              <Trash2 className="h-3.5 w-3.5" /> Delete
                            </button>
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {job.required_skills.slice(0, 4).map((s) => (
                        <Badge key={s} variant="secondary">{s}</Badge>
                      ))}
                      {job.required_skills.length > 4 && (
                        <Badge variant="outline">+{job.required_skills.length - 4}</Badge>
                      )}
                    </div>

                    <div className="mt-auto space-y-1.5 pt-4 text-xs text-muted-foreground">
                      <p className="flex items-center gap-1.5">
                        <MapPin className="h-3 w-3" /> {job.location} · {job.work_mode}
                      </p>
                      <div className="flex items-center justify-between">
                        <p className="flex items-center gap-1.5">
                          <CalendarDays className="h-3 w-3" /> Due {formatDate(job.deadline)}
                        </p>
                        <p className="flex items-center gap-1 font-medium text-foreground">
                          <Users className="h-3 w-3" /> {job.applicant_count}
                        </p>
                      </div>
                      {job.salary_max > 0 && (
                        <p className="font-medium text-foreground">
                          {job.currency} {job.salary_min.toLocaleString()} – {job.salary_max.toLocaleString()}
                        </p>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      )}

      <JobFormDialog open={formOpen} onOpenChange={setFormOpen} job={editing} onSaved={onSaved} />

      <Dialog open={!!deleting} onOpenChange={(v) => !v && setDeleting(null)}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>Delete job?</DialogTitle>
            <DialogDescription>
              This will permanently delete <strong>{deleting?.title}</strong> and all its
              applications. This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleting(null)}>Cancel</Button>
            <Button variant="destructive" onClick={confirmDelete}>Delete</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
