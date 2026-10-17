"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Briefcase,
  Check,
  CheckSquare,
  Download,
  FileUp,
  Mail,
  MapPin,
  Search,
  Sparkles,
  Square,
  Trash2,
  Upload,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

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
import type { Candidate, EmailDraft, Job, NLSearchResult } from "@/lib/types";
import { STAGES } from "@/lib/types";
import { avatarColor, cn, timeAgo } from "@/lib/utils";

export default function CandidatesPage() {
  const [candidates, setCandidates] = useState<Candidate[] | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [q, setQ] = useState("");
  const [skill, setSkill] = useState("all");
  const [jobTarget, setJobTarget] = useState("none");
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  // V1.1: natural-language search
  const [aiSearching, setAiSearching] = useState(false);
  const [aiFilter, setAiFilter] = useState<NLSearchResult | null>(null);

  // V1.1: bulk selection
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [bulkBusy, setBulkBusy] = useState(false);
  const [moveStage, setMoveStage] = useState("Screening");
  const [emailDrafts, setEmailDrafts] = useState<EmailDraft[] | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const load = useCallback(async () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (skill !== "all") params.set("skill", skill);
    try {
      setCandidates(await api.get<Candidate[]>(`/api/candidates?${params}`));
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to load candidates");
      setCandidates([]);
    }
  }, [q, skill]);

  useEffect(() => {
    if (aiFilter) return; // AI search results take over the list
    const t = setTimeout(load, q ? 250 : 0);
    return () => clearTimeout(t);
  }, [load, q, aiFilter]);

  useEffect(() => {
    api.get<Job[]>("/api/jobs?status=Open").then(setJobs).catch(() => {});
  }, []);

  const aiSearch = async () => {
    if (!q.trim()) return;
    setAiSearching(true);
    try {
      const res = await api.post<NLSearchResult>("/api/candidates/search", { query: q });
      setAiFilter(res);
      toast.success(`AI search found ${res.count} candidate${res.count === 1 ? "" : "s"}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "AI search failed");
    } finally {
      setAiSearching(false);
    }
  };

  const clearAiSearch = () => {
    setAiFilter(null);
    setQ("");
  };

  const uploadFiles = async (files: File[]) => {
    const valid = files.filter((f) => /\.(pdf|docx|txt)$/i.test(f.name));
    if (valid.length === 0) {
      toast.error("Only PDF, DOCX, and TXT files are supported");
      return;
    }
    setUploading(true);
    try {
      const path =
        jobTarget !== "none"
          ? `/api/candidates/upload?job_id=${jobTarget}`
          : "/api/candidates/upload";
      const created = await api.upload<Candidate[]>(path, valid);
      toast.success(
        `Parsed ${created.length} resume${created.length === 1 ? "" : "s"}${jobTarget !== "none" ? " and matched to job" : ""}`
      );
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  // ---------- bulk actions ----------
  const toggleSelect = (id: number) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const ids = Array.from(selected);

  const bulk = async (action: string, extra?: Record<string, unknown>) => {
    setBulkBusy(true);
    try {
      const res = await api.post<{ ok: boolean; affected: number; drafts?: EmailDraft[] }>(
        "/api/candidates/bulk",
        { candidate_ids: ids, action, ...extra }
      );
      if (action === "email" && res.drafts) {
        setEmailDrafts(res.drafts);
      } else {
        toast.success(
          action === "delete"
            ? `Deleted ${res.affected} candidate${res.affected === 1 ? "" : "s"}`
            : `Updated ${res.affected} application${res.affected === 1 ? "" : "s"}`
        );
        setSelected(new Set());
        load();
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Bulk action failed");
    } finally {
      setBulkBusy(false);
      setConfirmDelete(false);
    }
  };

  const exportCsv = () => {
    const rows = (candidates || []).filter((c) => selected.has(c.id));
    const header = ["Name", "Title", "Employer", "Location", "Years", "Email", "Phone", "Skills", "Tags"];
    const csv = [
      header.join(","),
      ...rows.map((c) =>
        [
          c.name, c.current_title, c.current_employer, c.location,
          c.years_experience, c.email, c.phone,
          c.skills.join("; "), c.tags.join("; "),
        ]
          .map((v) => `"${String(v).replace(/"/g, '""')}"`)
          .join(",")
      ),
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "candidates_export.csv";
    a.click();
    URL.revokeObjectURL(url);
    toast.success(`Exported ${rows.length} candidate${rows.length === 1 ? "" : "s"} to CSV`);
  };

  const allSkills = Array.from(
    new Set((candidates || []).flatMap((c) => c.skills))
  ).sort();

  const visible = aiFilter
    ? (candidates || []).filter((c) => aiFilter.results.some((r) => r.id === c.id))
    : candidates;

  return (
    <div className="space-y-5">
      {/* Upload zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          uploadFiles(Array.from(e.dataTransfer.files));
        }}
        className={cn(
          "flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed py-8 transition-all",
          dragOver ? "border-primary bg-primary/5 scale-[1.005]" : "border-border"
        )}
      >
        <input
          ref={fileRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => {
            uploadFiles(Array.from(e.target.files || []));
            e.target.value = "";
          }}
        />
        {uploading ? (
          <>
            <Spinner className="h-6 w-6 text-primary" />
            <p className="text-sm font-medium">Parsing resumes with AI…</p>
            <p className="text-xs text-muted-foreground">Extracting skills, experience, education, and links</p>
          </>
        ) : (
          <>
            <div className="flex h-11 w-11 items-center justify-center rounded-full bg-primary/10">
              <FileUp className="h-5 w-5 text-primary" />
            </div>
            <div className="text-center">
              <p className="text-sm font-medium">
                Drop CVs here to add candidates{" "}
                <button onClick={() => fileRef.current?.click()} className="text-primary underline-offset-2 hover:underline">
                  or browse
                </button>
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                PDF · DOCX · TXT — multiple files supported, parsed automatically
              </p>
            </div>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Briefcase className="h-3.5 w-3.5" />
              Attach to job:
              <Select value={jobTarget} onValueChange={setJobTarget}>
                <SelectTrigger className="h-7 w-56 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">Talent pool only</SelectItem>
                  {jobs.map((j) => (
                    <SelectItem key={j.id} value={String(j.id)}>{j.title}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </>
        )}
      </div>

      {/* Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") aiSearch();
            }}
            placeholder='Search, or try AI: "senior Python engineers in Berlin"'
            aria-label="Search candidates"
            className="h-9 w-full rounded-lg border border-border bg-background pl-9 pr-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <Button variant="outline" onClick={aiSearch} disabled={aiSearching || !q.trim()}>
          {aiSearching ? <Spinner /> : <Sparkles className="h-4 w-4" />}
          AI Search
        </Button>
        <Select value={skill} onValueChange={setSkill}>
          <SelectTrigger className="w-44">
            <SelectValue placeholder="Filter by skill" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All skills</SelectItem>
            {allSkills.map((s) => (
              <SelectItem key={s} value={s}>{s}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* AI search filter chips */}
      {aiFilter && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-primary/25 bg-primary/5 px-4 py-2.5 text-xs">
          <Sparkles className="h-3.5 w-3.5 text-primary" />
          <span className="font-medium">AI filters:</span>
          {aiFilter.filters.skills.map((s) => <Badge key={s} variant="secondary">{s}</Badge>)}
          {aiFilter.filters.location && <Badge variant="secondary">📍 {aiFilter.filters.location}</Badge>}
          {aiFilter.filters.seniority && <Badge variant="secondary">{aiFilter.filters.seniority}</Badge>}
          {aiFilter.filters.min_years > 0 && <Badge variant="secondary">{aiFilter.filters.min_years}+ yrs</Badge>}
          <span className="text-muted-foreground">· {aiFilter.count} match{aiFilter.count === 1 ? "" : "es"}</span>
          <button
            onClick={clearAiSearch}
            className="ml-auto flex items-center gap-1 text-muted-foreground transition-colors hover:text-foreground"
          >
            <X className="h-3.5 w-3.5" /> Clear
          </button>
        </div>
      )}

      {/* Grid */}
      {visible === null ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[...Array(6)].map((_, i) => <Skeleton key={i} className="h-44" />)}
        </div>
      ) : visible.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No candidates found"
          description={q || skill !== "all" || aiFilter ? "Try adjusting your search or filters." : "Upload CVs above to build your talent pool."}
          action={
            <Button onClick={() => fileRef.current?.click()}>
              <Upload className="h-4 w-4" /> Upload CVs
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          <AnimatePresence>
            {visible.map((c, i) => {
              const isSelected = selected.has(c.id);
              return (
                <motion.div
                  key={c.id}
                  layout
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.97 }}
                  transition={{ delay: Math.min(i * 0.03, 0.25), duration: 0.3 }}
                  className="relative"
                >
                  <button
                    onClick={(e) => {
                      e.preventDefault();
                      toggleSelect(c.id);
                    }}
                    aria-label={isSelected ? `Deselect ${c.name}` : `Select ${c.name}`}
                    aria-pressed={isSelected}
                    className={cn(
                      "absolute right-3 top-3 z-10 rounded-md p-1 transition-colors",
                      isSelected ? "text-primary" : "text-muted-foreground/50 hover:text-foreground"
                    )}
                  >
                    {isSelected ? <CheckSquare className="h-4 w-4" /> : <Square className="h-4 w-4" />}
                  </button>
                  <Link href={`/candidates/${c.id}`}>
                    <Card
                      className={cn(
                        "h-full cursor-pointer transition-all hover:-translate-y-0.5 hover:shadow-md",
                        isSelected && "border-primary/50 bg-primary/[0.03]"
                      )}
                    >
                      <CardContent className="p-5">
                        <div className="flex items-start gap-3 pr-6">
                          <Avatar name={c.name} color={avatarColor(c.name)} size="lg" />
                          <div className="min-w-0 flex-1">
                            <h3 className="truncate text-sm font-semibold">{c.name}</h3>
                            <p className="truncate text-xs text-muted-foreground">
                              {c.current_title || "Unknown role"}
                              {c.current_employer && ` · ${c.current_employer}`}
                            </p>
                            <p className="mt-1 flex items-center gap-1 text-[11px] text-muted-foreground">
                              <MapPin className="h-3 w-3" />
                              {c.location || "Unknown"} · {c.years_experience.toFixed(0)} yrs
                            </p>
                          </div>
                        </div>
                        {c.tags.length > 0 && (
                          <div className="mt-2.5 flex flex-wrap gap-1">
                            {c.tags.map((t) => (
                              <Badge key={t} className="bg-primary/10 text-[10px] text-primary hover:bg-primary/15">{t}</Badge>
                            ))}
                          </div>
                        )}
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {c.skills.slice(0, 5).map((s) => (
                            <Badge key={s} variant="secondary">{s}</Badge>
                          ))}
                          {c.skills.length > 5 && <Badge variant="outline">+{c.skills.length - 5}</Badge>}
                        </div>
                        <p className="mt-3 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">
                          {c.ai_summary}
                        </p>
                        <p className="mt-2 text-[10px] text-muted-foreground">Added {timeAgo(c.created_at)}</p>
                      </CardContent>
                    </Card>
                  </Link>
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}

      {/* Bulk action bar */}
      <AnimatePresence>
        {selected.size > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 24 }}
            className="fixed bottom-5 left-1/2 z-40 flex w-[min(56rem,calc(100vw-2rem))] -translate-x-1/2 flex-wrap items-center gap-2 rounded-2xl border border-border bg-card/95 p-3 shadow-2xl backdrop-blur"
            role="toolbar"
            aria-label="Bulk actions"
          >
            <Badge variant="secondary" className="mr-1">{selected.size} selected</Badge>
            <Button size="sm" variant="outline" disabled={bulkBusy} onClick={() => bulk("reject")}>
              <X className="h-3.5 w-3.5" /> Reject
            </Button>
            <div className="flex items-center gap-1">
              <Select value={moveStage} onValueChange={setMoveStage}>
                <SelectTrigger className="h-8 w-32 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {STAGES.filter((s) => s !== "Rejected").map((s) => (
                    <SelectItem key={s} value={s}>{s}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button size="sm" variant="outline" disabled={bulkBusy} onClick={() => bulk("move", { stage: moveStage })}>
                <Check className="h-3.5 w-3.5" /> Move
              </Button>
            </div>
            <Button size="sm" variant="outline" disabled={bulkBusy} onClick={() => bulk("email", { email_kind: "invitation" })}>
              <Mail className="h-3.5 w-3.5" /> Email drafts
            </Button>
            <Button size="sm" variant="outline" onClick={exportCsv}>
              <Download className="h-3.5 w-3.5" /> Export CSV
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="text-rose-500 hover:text-rose-600"
              disabled={bulkBusy}
              onClick={() => setConfirmDelete(true)}
            >
              <Trash2 className="h-3.5 w-3.5" /> Delete
            </Button>
            <button
              onClick={() => setSelected(new Set())}
              aria-label="Clear selection"
              className="ml-auto text-muted-foreground transition-colors hover:text-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Email drafts dialog */}
      <Dialog open={emailDrafts !== null} onOpenChange={(o) => !o && setEmailDrafts(null)}>
        <DialogContent className="max-h-[80vh] max-w-lg overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Email drafts ({emailDrafts?.length ?? 0})</DialogTitle>
            <DialogDescription>
              AI-generated drafts for the selected candidates. Copy into your mail client.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            {(emailDrafts ?? []).map((d) => (
              <div key={d.candidate_id} className="rounded-xl border border-border p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-semibold">{d.name} <span className="font-normal text-muted-foreground">· {d.email || "no email"}</span></p>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      navigator.clipboard.writeText(`Subject: ${d.subject}\n\n${d.body}`);
                      toast.success(`Copied draft for ${d.name}`);
                    }}
                  >
                    Copy
                  </Button>
                </div>
                <p className="mt-1 text-xs font-medium">{d.subject}</p>
                <pre className="mt-1 whitespace-pre-wrap font-sans text-[11px] leading-relaxed text-muted-foreground">{d.body}</pre>
              </div>
            ))}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEmailDrafts(null)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Bulk delete confirm */}
      <Dialog open={confirmDelete} onOpenChange={setConfirmDelete}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>Delete {selected.size} candidate{selected.size === 1 ? "" : "s"}?</DialogTitle>
            <DialogDescription>
              This permanently removes the selected candidates and all their applications.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmDelete(false)}>Cancel</Button>
            <Button variant="destructive" disabled={bulkBusy} onClick={() => bulk("delete")}>
              {bulkBusy && <Spinner />} Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
