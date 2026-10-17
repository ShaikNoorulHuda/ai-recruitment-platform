"use client";

import { CheckCheck, Eye, Mail, PenLine, Send, Sparkles } from "lucide-react";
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
import { EmptyState, Label, Skeleton, Spinner } from "@/components/ui/misc";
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
import type { Candidate, EmailItem, EmailTemplateItem } from "@/lib/types";
import { cn, timeAgo } from "@/lib/utils";

const STATUS_STYLES: Record<string, string> = {
  Draft: "bg-muted text-muted-foreground",
  Sent: "bg-sky-500/15 text-sky-600 dark:text-sky-400",
  Opened: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
};

export default function EmailsPage() {
  const [templates, setTemplates] = useState<EmailTemplateItem[]>([]);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [history, setHistory] = useState<EmailItem[] | null>(null);
  const [statusFilter, setStatusFilter] = useState("all");

  // compose state
  const [candidateId, setCandidateId] = useState("");
  const [templateKind, setTemplateKind] = useState("");
  const [draft, setDraft] = useState<EmailItem | null>(null);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<EmailItem | null>(null);

  const loadHistory = useCallback(() => {
    const params = statusFilter !== "all" ? `?status=${statusFilter}` : "";
    api.get<EmailItem[]>(`/api/emails${params}`).then(setHistory).catch(() => setHistory([]));
  }, [statusFilter]);

  useEffect(() => {
    api.get<EmailTemplateItem[]>("/api/email-templates").then(setTemplates).catch(() => {});
    api.get<Candidate[]>("/api/candidates?limit=500").then(setCandidates).catch(() => {});
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const compose = async () => {
    if (!candidateId || !templateKind) return;
    setBusy(true);
    try {
      const d = await api.post<EmailItem>("/api/emails/compose", {
        candidate_id: Number(candidateId),
        template_kind: templateKind,
      });
      setDraft(d);
      toast.success("Draft generated — review before sending");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Compose failed");
    } finally {
      setBusy(false);
    }
  };

  // Real sending happens through the user's own email account: we open Gmail
  // (or the default mail app) with recipient, subject, and body pre-filled,
  // then record the email as Sent in the app's history.
  const openInGmail = (to: string, subject: string, body: string) => {
    const url =
      "https://mail.google.com/mail/?view=cm&fs=1" +
      `&to=${encodeURIComponent(to)}` +
      `&su=${encodeURIComponent(subject)}` +
      `&body=${encodeURIComponent(body)}`;
    window.open(url, "_blank", "noopener");
  };

  const openInMailApp = (to: string, subject: string, body: string) => {
    window.location.href =
      `mailto:${encodeURIComponent(to)}` +
      `?subject=${encodeURIComponent(subject)}` +
      `&body=${encodeURIComponent(body)}`;
  };

  const send = async (via: "gmail" | "mailapp") => {
    if (!draft) return;
    setBusy(true);
    try {
      await api.patch(`/api/emails/${draft.id}`, { subject: draft.subject, body: draft.body });
      if (via === "gmail") openInGmail(draft.to_email || "", draft.subject, draft.body);
      else openInMailApp(draft.to_email || "", draft.subject, draft.body);
      await api.post(`/api/emails/${draft.id}/send`);
      toast.success("Email opened in your mail — press Send there to deliver it");
      setDraft(null);
      loadHistory();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Send failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="grid gap-4 lg:grid-cols-[380px_1fr]">
        {/* Composer */}
        <Card className="h-fit">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <PenLine className="h-4 w-4 text-primary" /> Compose
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1.5">
              <Label>Candidate</Label>
              <Select value={candidateId} onValueChange={setCandidateId}>
                <SelectTrigger><SelectValue placeholder="Select candidate" /></SelectTrigger>
                <SelectContent className="max-h-64">
                  {candidates.slice(0, 100).map((c) => (
                    <SelectItem key={c.id} value={String(c.id)}>{c.name} — {c.current_title}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Template</Label>
              <Select value={templateKind} onValueChange={setTemplateKind}>
                <SelectTrigger><SelectValue placeholder="Select template" /></SelectTrigger>
                <SelectContent>
                  {templates.map((t) => (
                    <SelectItem key={t.kind} value={t.kind}>{t.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button className="w-full" onClick={compose} disabled={busy || !candidateId || !templateKind}>
              {busy && !draft ? <Spinner /> : <Sparkles className="h-4 w-4" />}
              Generate personalized draft
            </Button>

            {draft && (
              <div className="space-y-3 rounded-xl border border-primary/25 bg-primary/[0.03] p-3">
                <div className="space-y-1.5">
                  <Label>Subject</Label>
                  <input
                    value={draft.subject}
                    onChange={(e) => setDraft({ ...draft, subject: e.target.value })}
                    aria-label="Email subject"
                    className="h-9 w-full rounded-lg border border-border bg-background px-3 text-xs focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Body</Label>
                  <Textarea
                    value={draft.body}
                    onChange={(e) => setDraft({ ...draft, body: e.target.value })}
                    rows={9}
                    className="text-xs"
                  />
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" onClick={() => send("gmail")} disabled={busy}>
                    {busy ? <Spinner /> : <Send className="h-3.5 w-3.5" />} Send via Gmail
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => send("mailapp")} disabled={busy}>
                    <Mail className="h-3.5 w-3.5" /> Email app
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => setDraft(null)}>Discard</Button>
                </div>
                <p className="text-[10px] leading-relaxed text-muted-foreground">
                  Opens your own email with everything pre-filled — press Send there.
                  Check the recipient address first: demo candidates have made-up emails.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* History */}
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle className="flex items-center gap-2">
              <Mail className="h-4 w-4 text-primary" /> Email History
            </CardTitle>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                <SelectItem value="Draft">Draft</SelectItem>
                <SelectItem value="Sent">Sent</SelectItem>
                <SelectItem value="Opened">Opened</SelectItem>
              </SelectContent>
            </Select>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {history === null && [...Array(6)].map((_, i) => <Skeleton key={i} className="h-14" />)}
            {history !== null && history.length === 0 && (
              <EmptyState icon={Mail} title="No emails yet" description="Compose your first personalized email on the left." />
            )}
            {(history ?? []).map((m) => (
              <button
                key={m.id}
                onClick={() => setPreview(m)}
                className="flex w-full items-center gap-3 rounded-xl border border-border p-3 text-left transition-colors hover:border-primary/40"
              >
                <span className={cn("flex h-8 w-8 shrink-0 items-center justify-center rounded-lg", m.status === "Opened" ? "bg-emerald-500/10" : "bg-primary/10")}>
                  {m.status === "Opened" ? <CheckCheck className="h-4 w-4 text-emerald-500" /> : <Mail className="h-4 w-4 text-primary" />}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-xs font-medium">{m.subject}</span>
                  <span className="block truncate text-[11px] text-muted-foreground">
                    to {m.to_email || "unknown"} · {m.template_kind.replace("_", " ")}
                  </span>
                </span>
                <Badge className={STATUS_STYLES[m.status] ?? ""}>{m.status}</Badge>
                <span className="w-16 text-right text-[10px] text-muted-foreground">
                  {m.created_at ? timeAgo(m.created_at) : ""}
                </span>
              </button>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Preview dialog */}
      <Dialog open={preview !== null} onOpenChange={(o) => !o && setPreview(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Eye className="h-4 w-4 text-primary" /> {preview?.subject}
            </DialogTitle>
            <DialogDescription>
              To {preview?.to_email || "unknown"} · {preview?.status}
              {preview?.sent_at ? ` · sent ${timeAgo(preview.sent_at)}` : ""}
            </DialogDescription>
          </DialogHeader>
          <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded-xl bg-muted/40 p-4 font-sans text-xs leading-relaxed">
            {preview?.body}
          </pre>
          <DialogFooter>
            <Button
              onClick={() => preview && openInGmail(preview.to_email || "", preview.subject, preview.body)}
            >
              <Send className="h-3.5 w-3.5" /> Open in Gmail
            </Button>
            <Button variant="outline" onClick={() => setPreview(null)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
