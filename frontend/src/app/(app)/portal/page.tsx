"use client";

import { motion } from "framer-motion";
import {
  CheckCircle2,
  ClipboardCheck,
  MessageSquareText,
  ShieldCheck,
  Star,
  ThumbsDown,
  ThumbsUp,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, EmptyState, Progress, Skeleton, Spinner } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { ApprovalItem, ExecAnalytics, Interview } from "@/lib/types";
import { avatarColor, cn, scoreBg, scoreColor, timeAgo } from "@/lib/utils";

export default function PortalPage() {
  const [approvals, setApprovals] = useState<ApprovalItem[] | null>(null);
  const [scorecards, setScorecards] = useState<Interview[] | null>(null);
  const [analytics, setAnalytics] = useState<ExecAnalytics | null>(null);
  const [deciding, setDeciding] = useState<number | null>(null);

  const load = useCallback(() => {
    api.get<ApprovalItem[]>("/api/approvals").then(setApprovals).catch(() => setApprovals([]));
    api
      .get<Interview[]>("/api/interviews")
      .then((all) => setScorecards(all.filter((i) => i.status === "Completed" && i.score !== null)))
      .catch(() => setScorecards([]));
    api.get<ExecAnalytics>("/api/analytics/executive").then(setAnalytics).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 30_000); // near-real-time refresh
    return () => clearInterval(t);
  }, [load]);

  const decide = async (a: ApprovalItem, status: "Approved" | "Rejected") => {
    setDeciding(a.id);
    try {
      await api.post(`/api/approvals/${a.id}/decide`, { status, note: "" });
      toast.success(`${a.candidate_name} ${status.toLowerCase()}`);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Decision failed");
    } finally {
      setDeciding(null);
    }
  };

  const pending = (approvals ?? []).filter((a) => a.status === "Pending");
  const decided = (approvals ?? []).filter((a) => a.status !== "Pending");

  return (
    <div className="space-y-5">
      {/* KPI strip */}
      {analytics ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {(
            [
              ["Pending approvals", pending.length, ClipboardCheck],
              ["Interview conversion", `${analytics.kpis.interview_conversion_rate}%`, TrendingUp],
              ["Time to hire", `${analytics.kpis.time_to_hire_days}d`, CheckCircle2],
              ["Offer acceptance", `${analytics.kpis.offer_acceptance_rate}%`, Star],
            ] as const
          ).map(([label, value, Icon], i) => (
            <motion.div key={label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
              <Card>
                <CardContent className="flex items-center gap-3 p-4">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/10">
                    <Icon className="h-4 w-4 text-primary" />
                  </span>
                  <div>
                    <p className="text-xl font-bold tracking-tight">{value}</p>
                    <p className="text-[11px] text-muted-foreground">{label}</p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-[74px]" />)}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Approval queue */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-primary" /> Approval Queue
              {pending.length > 0 && <Badge variant="secondary">{pending.length} waiting</Badge>}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {approvals === null && [...Array(3)].map((_, i) => <Skeleton key={i} className="h-20" />)}
            {approvals !== null && pending.length === 0 && (
              <EmptyState icon={CheckCircle2} title="Queue is clear" description="No approvals waiting for your decision." />
            )}
            {pending.map((a) => (
              <div key={a.id} className="rounded-xl border border-border p-4">
                <div className="flex items-center gap-3">
                  <Avatar name={a.candidate_name} color={avatarColor(a.candidate_name)} size="md" />
                  <div className="min-w-0 flex-1">
                    <Link href={a.candidate_id ? `/candidates/${a.candidate_id}` : "#"} className="text-sm font-semibold hover:text-primary">
                      {a.candidate_name}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {a.job_title} · {a.kind === "offer" ? "Offer approval" : "Advance approval"} · requested by {a.requested_by}
                    </p>
                  </div>
                  <span className={cn("text-sm font-bold", scoreColor(a.match_score))}>
                    {a.match_score.toFixed(0)}%
                  </span>
                </div>
                <div className="mt-3 flex gap-2">
                  <Button size="sm" disabled={deciding === a.id} onClick={() => decide(a, "Approved")}>
                    {deciding === a.id ? <Spinner /> : <ThumbsUp className="h-3.5 w-3.5" />} Approve
                  </Button>
                  <Button size="sm" variant="outline" className="text-rose-500 hover:text-rose-600" disabled={deciding === a.id} onClick={() => decide(a, "Rejected")}>
                    <ThumbsDown className="h-3.5 w-3.5" /> Reject
                  </Button>
                </div>
              </div>
            ))}
            {decided.length > 0 && (
              <div>
                <p className="mb-2 mt-4 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">Decision history</p>
                <div className="space-y-1.5">
                  {decided.slice(0, 6).map((a) => (
                    <div key={a.id} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-xs">
                      <Badge
                        className={cn(
                          a.status === "Approved"
                            ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400"
                            : "bg-rose-500/15 text-rose-600 dark:text-rose-400"
                        )}
                      >
                        {a.status}
                      </Badge>
                      <span className="font-medium">{a.candidate_name}</span>
                      <span className="text-muted-foreground">· {a.job_title}</span>
                      <span className="ml-auto text-[10px] text-muted-foreground">
                        {a.decided_by}{a.decided_at ? ` · ${timeAgo(a.decided_at)}` : ""}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Interview scorecards */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquareText className="h-4 w-4 text-primary" /> Interview Scorecards
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {scorecards === null && [...Array(3)].map((_, i) => <Skeleton key={i} className="h-16" />)}
            {scorecards !== null && scorecards.length === 0 && (
              <EmptyState icon={MessageSquareText} title="No completed interviews yet" />
            )}
            {(scorecards ?? []).slice(0, 8).map((iv) => (
              <div key={iv.id} className="rounded-xl border border-border p-3.5">
                <div className="flex items-center gap-3">
                  <Avatar name={iv.candidate_name} color={avatarColor(iv.candidate_name)} size="sm" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-semibold">{iv.candidate_name}</p>
                    <p className="truncate text-[11px] text-muted-foreground">
                      {iv.title} · {iv.kind} · {iv.interviewer || "Unassigned"}
                    </p>
                  </div>
                  <Badge variant="outline">{iv.decision}</Badge>
                </div>
                <div className="mt-2.5">
                  <div className="mb-1 flex justify-between text-[10px]">
                    <span className="text-muted-foreground">Score</span>
                    <span className={cn("font-semibold", scoreColor((iv.score ?? 0) * 10))}>{iv.score}/10</span>
                  </div>
                  <Progress value={(iv.score ?? 0) * 10} barClassName={scoreBg((iv.score ?? 0) * 10)} />
                </div>
                {iv.notes && (
                  <p className="mt-2 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">{iv.notes}</p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
