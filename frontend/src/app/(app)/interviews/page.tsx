"use client";

import { motion } from "framer-motion";
import {
  CalendarClock,
  ClipboardCheck,
  MessagesSquare,
  Plus,
  RefreshCw,
  Save,
  Sparkles,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Avatar,
  EmptyState,
  Label,
  Skeleton,
  Spinner,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Application, Interview } from "@/lib/types";
import { avatarColor, cn, formatDate, formatDateTime } from "@/lib/utils";

const DECISIONS = ["Pending", "Advance", "Hold", "Reject", "Hire"];
const DECISION_VARIANT: Record<string, "secondary" | "success" | "warning" | "danger" | "info"> = {
  Pending: "secondary",
  Advance: "info",
  Hold: "warning",
  Reject: "danger",
  Hire: "success",
};

export default function InterviewsPage() {
  const [interviews, setInterviews] = useState<Interview[] | null>(null);
  const [selected, setSelected] = useState<Interview | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [apps, setApps] = useState<Application[]>([]);
  const [newAppId, setNewAppId] = useState("");
  const [newKind, setNewKind] = useState("Technical");
  const [newWhen, setNewWhen] = useState("");
  const [newInterviewer, setNewInterviewer] = useState("");
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [summarizing, setSummarizing] = useState(false);
  const [summary, setSummary] = useState<string>("");
  const [calDay, setCalDay] = useState<string>("");

  const load = useCallback(async () => {
    try {
      const list = await api.get<Interview[]>("/api/interviews");
      setInterviews(list);
      setSelected((cur) => (cur ? list.find((i) => i.id === cur.id) || list[0] || null : list[0] || null));
    } catch {
      toast.error("Failed to load interviews");
      setInterviews([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const openCreate = async () => {
    setCreateOpen(true);
    try {
      const a = await api.get<Application[]>("/api/applications");
      setApps(a.filter((x) => x.stage !== "Rejected"));
    } catch {
      toast.error("Failed to load applications");
    }
  };

  const create = async () => {
    if (!newAppId) {
      toast.error("Pick a candidate first");
      return;
    }
    setCreating(true);
    try {
      const app = apps.find((a) => a.id === Number(newAppId));
      const iv = await api.post<Interview>("/api/interviews", {
        application_id: Number(newAppId),
        title: `${newKind} interview — ${app?.candidate_name?.split(" ")[0] ?? ""}`,
        kind: newKind,
        interviewer: newInterviewer,
        scheduled_at: newWhen ? new Date(newWhen).toISOString() : null,
      });
      toast.success("Interview created with an AI question kit");
      setCreateOpen(false);
      setNewAppId("");
      setNewWhen("");
      setNewInterviewer("");
      await load();
      setSelected(iv);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to create interview");
    } finally {
      setCreating(false);
    }
  };

  const saveSelected = async (patch: Partial<Interview>) => {
    if (!selected) return;
    setSaving(true);
    try {
      const updated = await api.patch<Interview>(`/api/interviews/${selected.id}`, patch);
      setSelected(updated);
      setInterviews((cur) => cur?.map((i) => (i.id === updated.id ? updated : i)) ?? null);
      toast.success("Saved");
    } catch {
      toast.error("Failed to save");
    } finally {
      setSaving(false);
    }
  };

  const aiSummary = async () => {
    if (!selected) return;
    setSummarizing(true);
    try {
      const res = await api.post<{ summary: string }>(`/api/interviews/${selected.id}/ai-summary`);
      setSummary(res.summary);
    } catch {
      toast.error("Failed to generate summary");
    } finally {
      setSummarizing(false);
    }
  };

  const regenerate = async () => {
    if (!selected) return;
    setRegenerating(true);
    try {
      const updated = await api.post<Interview>(`/api/interviews/${selected.id}/regenerate`);
      setSelected(updated);
      toast.success("Question kit regenerated");
    } catch {
      toast.error("Failed to regenerate");
    } finally {
      setRegenerating(false);
    }
  };

  const days = Array.from(
    new Set(
      (interviews ?? [])
        .map((i) => i.scheduled_at?.slice(0, 10))
        .filter((d): d is string => Boolean(d))
    )
  ).sort();
  const visible = calDay
    ? (interviews ?? []).filter((i) => i.scheduled_at?.startsWith(calDay))
    : interviews ?? [];

  if (interviews === null) {
    return (
      <div className="grid gap-4 lg:grid-cols-3">
        <Skeleton className="h-96" />
        <Skeleton className="h-96 lg:col-span-2" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          {interviews.length} interview{interviews.length === 1 ? "" : "s"} · AI generates a full
          question kit and rubric for every session
        </p>
        <Button onClick={openCreate}>
          <Plus className="h-4 w-4" /> New interview
        </Button>
      </div>

      {days.length > 1 && interviews.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            onClick={() => setCalDay("")}
            className={cn(
              "rounded-full border px-3 py-1 text-[11px] transition-colors",
              calDay === ""
                ? "border-primary/50 bg-primary/10 font-medium text-primary"
                : "border-border bg-card text-muted-foreground hover:border-primary/30"
            )}
          >
            All days
          </button>
          {days.map((d) => (
            <button
              key={d}
              onClick={() => setCalDay(d)}
              className={cn(
                "rounded-full border px-3 py-1 text-[11px] transition-colors",
                calDay === d
                  ? "border-primary/50 bg-primary/10 font-medium text-primary"
                  : "border-border bg-card text-muted-foreground hover:border-primary/30"
              )}
            >
              {formatDate(d)}
            </button>
          ))}
        </div>
      )}

      {interviews.length === 0 ? (
        <EmptyState
          icon={MessagesSquare}
          title="No interviews yet"
          description="Create an interview for any candidate in your pipeline — AI prepares the questions."
          action={<Button onClick={openCreate}><Plus className="h-4 w-4" /> New interview</Button>}
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-3">
          {/* List */}
          <div className="space-y-2">
            {visible.length === 0 && (
              <p className="rounded-xl border border-dashed border-border p-4 text-center text-[11px] text-muted-foreground">
                No interviews on this day
              </p>
            )}
            {visible.map((iv) => (
              <button
                key={iv.id}
                onClick={() => {
                  setSelected(iv);
                  setSummary("");
                }}
                className={cn(
                  "w-full rounded-xl border p-3.5 text-left transition-all",
                  selected?.id === iv.id
                    ? "border-primary/50 bg-primary/5 shadow-sm"
                    : "border-border bg-card hover:border-primary/30"
                )}
              >
                <div className="flex items-center gap-3">
                  <Avatar name={iv.candidate_name} color={avatarColor(iv.candidate_name)} size="sm" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-medium">{iv.candidate_name}</p>
                    <p className="truncate text-[10px] text-muted-foreground">{iv.job_title}</p>
                  </div>
                  <Badge variant={DECISION_VARIANT[iv.decision]}>{iv.decision}</Badge>
                </div>
                <div className="mt-2 flex items-center gap-2 text-[10px] text-muted-foreground">
                  <CalendarClock className="h-3 w-3" />
                  {formatDateTime(iv.scheduled_at)} · {iv.kind}
                  {typeof iv.score === "number" && (
                    <span className="ml-auto font-semibold text-foreground">{iv.score}/10</span>
                  )}
                </div>
              </button>
            ))}
          </div>

          {/* Detail */}
          {selected && (
            <motion.div
              key={selected.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4 lg:col-span-2"
            >
              <Card>
                <CardHeader className="flex-row items-center justify-between space-y-0">
                  <div>
                    <CardTitle>{selected.title}</CardTitle>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {selected.candidate_name} · {selected.job_title}
                      {selected.interviewer && ` · Interviewer: ${selected.interviewer}`}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={aiSummary} disabled={summarizing}>
                      {summarizing ? <Spinner /> : <Sparkles className="h-3.5 w-3.5" />}
                      AI Summary
                    </Button>
                    <Button variant="outline" size="sm" onClick={regenerate} disabled={regenerating}>
                      {regenerating ? <Spinner /> : <RefreshCw className="h-3.5 w-3.5" />}
                      Regenerate kit
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <Tabs defaultValue="technical">
                    <TabsList>
                      <TabsTrigger value="technical">Technical</TabsTrigger>
                      <TabsTrigger value="behavioural">Behavioural</TabsTrigger>
                      <TabsTrigger value="scenario">Scenario</TabsTrigger>
                      <TabsTrigger value="rubric">Rubric</TabsTrigger>
                    </TabsList>
                    {(
                      [
                        ["technical", selected.technical_questions],
                        ["behavioural", selected.behavioural_questions],
                        ["scenario", selected.scenario_questions],
                      ] as const
                    ).map(([key, questions]) => (
                      <TabsContent key={key} value={key}>
                        <ol className="space-y-2.5">
                          {questions.map((q, i) => (
                            <li key={i} className="flex gap-3 rounded-lg border border-border p-3 text-xs leading-relaxed">
                              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary/10 text-[10px] font-semibold text-primary">
                                {i + 1}
                              </span>
                              {q}
                            </li>
                          ))}
                        </ol>
                      </TabsContent>
                    ))}
                    <TabsContent value="rubric">
                      <div className="space-y-2.5">
                        {selected.rubric.map((r, i) => (
                          <div key={i} className="flex items-center gap-3 rounded-lg border border-border p-3">
                            <div className="min-w-0 flex-1">
                              <p className="text-xs font-medium">{r.criterion}</p>
                              <p className="text-[11px] text-muted-foreground">{r.description}</p>
                            </div>
                            <Badge variant="purple">{r.weight}%</Badge>
                          </div>
                        ))}
                      </div>
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>

              {summary && (
                <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
                  <Card className="border-primary/30 bg-primary/5">
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Sparkles className="h-4 w-4 text-primary" /> AI Summary
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="whitespace-pre-wrap text-xs leading-relaxed">
                        {summary.replace(/\*\*/g, "")}
                      </p>
                    </CardContent>
                  </Card>
                </motion.div>
              )}

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ClipboardCheck className="h-4 w-4 text-primary" /> Evaluation
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-1.5">
                    <Label>Interview notes</Label>
                    <Textarea
                      key={selected.id}
                      rows={5}
                      defaultValue={selected.notes}
                      placeholder="Capture answers, signals, and observations during the interview…"
                      onBlur={(e) => {
                        if (e.target.value !== selected.notes) saveSelected({ notes: e.target.value });
                      }}
                    />
                  </div>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="space-y-1.5">
                      <Label>Score (0–10)</Label>
                      <Input
                        key={`score-${selected.id}`}
                        type="number"
                        min={0}
                        max={10}
                        step={0.5}
                        defaultValue={selected.score ?? ""}
                        onBlur={(e) => {
                          const v = e.target.value === "" ? null : Number(e.target.value);
                          if (v !== selected.score) saveSelected({ score: v } as Partial<Interview>);
                        }}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label>Decision</Label>
                      <Select
                        value={selected.decision}
                        onValueChange={(v) => saveSelected({ decision: v })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {DECISIONS.map((d) => (
                            <SelectItem key={d} value={d}>{d}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-1.5">
                      <Label>Status</Label>
                      <Select
                        value={selected.status}
                        onValueChange={(v) => saveSelected({ status: v })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {["Scheduled", "Completed", "Cancelled"].map((s) => (
                            <SelectItem key={s} value={s}>{s}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                    {saving ? <Spinner className="h-3 w-3" /> : <Save className="h-3 w-3" />}
                    {saving ? "Saving…" : "Changes save automatically"}
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}
        </div>
      )}

      {/* Create dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" /> New interview
            </DialogTitle>
            <DialogDescription>
              AI will generate technical, behavioural, and scenario questions plus a scoring rubric.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label>Candidate · Job</Label>
              <Select value={newAppId} onValueChange={setNewAppId}>
                <SelectTrigger>
                  <SelectValue placeholder="Pick from pipeline" />
                </SelectTrigger>
                <SelectContent>
                  {apps.map((a) => (
                    <SelectItem key={a.id} value={String(a.id)}>
                      {a.candidate_name} — {a.job_title}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Interview type</Label>
                <Select value={newKind} onValueChange={setNewKind}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {["Technical", "Behavioural", "Scenario", "Screening"].map((k) => (
                      <SelectItem key={k} value={k}>{k}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label>Interviewer</Label>
                <Input
                  value={newInterviewer}
                  onChange={(e) => setNewInterviewer(e.target.value)}
                  placeholder="e.g. Elena Fischer"
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <Label>Scheduled for</Label>
              <Input type="datetime-local" value={newWhen} onChange={(e) => setNewWhen(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button onClick={create} disabled={creating}>
              {creating ? <Spinner /> : <Sparkles className="h-4 w-4" />}
              Create with AI kit
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
