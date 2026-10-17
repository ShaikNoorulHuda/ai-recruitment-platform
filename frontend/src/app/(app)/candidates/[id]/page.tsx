"use client";

import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowLeft,
  Award,
  Bot,
  Briefcase,
  CalendarClock,
  Download,
  FileText,
  FolderGit2,
  Globe,
  GraduationCap,
  Languages,
  Link2,
  Mail,
  MapPin,
  MessagesSquare,
  Phone,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Tag,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  TrendingUp,
  User,
  X,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useState } from "react";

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
import { Avatar, EmptyState, Progress, Skeleton, Spinner, Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type {
  Application,
  Candidate,
  CandidateInsights,
  TimelineEvent,
} from "@/lib/types";
import { CANDIDATE_TAGS } from "@/lib/types";
import { avatarColor, scoreBg, scoreColor } from "@/lib/utils";

export default function CandidateProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [apps, setApps] = useState<Application[]>([]);
  const [notFound, setNotFound] = useState(false);
  const [reanalyzing, setReanalyzing] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [insights, setInsights] = useState<CandidateInsights | null>(null);
  const [journey, setJourney] = useState<TimelineEvent[] | null>(null);
  const [exporting, setExporting] = useState(false);
  const [tagPickerOpen, setTagPickerOpen] = useState(false);

  const load = useCallback(async () => {
    try {
      const [c, a] = await Promise.all([
        api.get<Candidate>(`/api/candidates/${id}`),
        api.get<Application[]>(`/api/applications?candidate_id=${id}`),
      ]);
      setCandidate(c);
      setApps(a);
    } catch {
      setNotFound(true);
    }
  }, [id]);

  useEffect(() => {
    load();
    api.get<CandidateInsights>(`/api/candidates/${id}/insights`).then(setInsights).catch(() => {});
    api.get<TimelineEvent[]>(`/api/candidates/${id}/timeline`).then(setJourney).catch(() => setJourney([]));
  }, [load, id]);

  const setTags = async (tags: string[]) => {
    if (!candidate) return;
    setCandidate({ ...candidate, tags });
    try {
      await api.patch<Candidate>(`/api/candidates/${id}`, { tags });
    } catch {
      toast.error("Failed to update tags");
      load();
    }
  };

  const exportPdf = async () => {
    setExporting(true);
    try {
      await api.download(`/api/reports/candidate/${id}`, "candidate_report.pdf");
      toast.success("Report downloaded");
    } catch {
      toast.error("Export failed");
    } finally {
      setExporting(false);
    }
  };

  const reanalyze = async () => {
    setReanalyzing(true);
    try {
      const c = await api.post<Candidate>(`/api/candidates/${id}/reanalyze`);
      setCandidate(c);
      toast.success("AI analysis refreshed");
    } catch {
      toast.error("Re-analysis failed");
    } finally {
      setReanalyzing(false);
    }
  };

  const remove = async () => {
    try {
      await api.delete(`/api/candidates/${id}`);
      toast.success("Candidate removed");
      router.push("/candidates");
    } catch {
      toast.error("Failed to remove candidate");
    }
  };

  if (notFound) {
    return (
      <EmptyState
        icon={User}
        title="Candidate not found"
        action={<Button asChild><Link href="/candidates"><ArrowLeft className="h-4 w-4" /> Back</Link></Button>}
      />
    );
  }

  if (!candidate) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-40" />
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-96 lg:col-span-2" />
          <Skeleton className="h-96" />
        </div>
      </div>
    );
  }

  const links = [
    { href: candidate.github, icon: FolderGit2, label: "GitHub" },
    { href: candidate.linkedin, icon: Link2, label: "LinkedIn" },
    { href: candidate.portfolio, icon: Globe, label: "Portfolio" },
  ].filter((l) => l.href);

  return (
    <div className="space-y-5">
      <Link href="/candidates" className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground">
        <ArrowLeft className="h-3.5 w-3.5" /> All candidates
      </Link>

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
        <Card>
          <CardContent className="p-6">
            <div className="flex flex-wrap items-start gap-5">
              <Avatar name={candidate.name} color={avatarColor(candidate.name)} size="xl" />
              <div className="min-w-0 flex-1">
                <h1 className="text-xl font-bold tracking-tight">{candidate.name}</h1>
                <p className="mt-0.5 text-sm text-muted-foreground">
                  {candidate.current_title || "Unknown role"}
                  {candidate.current_employer && ` at ${candidate.current_employer}`}
                </p>
                <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-muted-foreground">
                  {candidate.email && (
                    <a href={`mailto:${candidate.email}`} className="flex items-center gap-1 hover:text-foreground">
                      <Mail className="h-3.5 w-3.5" /> {candidate.email}
                    </a>
                  )}
                  {candidate.phone && (
                    <span className="flex items-center gap-1"><Phone className="h-3.5 w-3.5" /> {candidate.phone}</span>
                  )}
                  {candidate.location && (
                    <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {candidate.location}</span>
                  )}
                  <span className="flex items-center gap-1"><Briefcase className="h-3.5 w-3.5" /> {candidate.years_experience.toFixed(0)} yrs experience</span>
                  {candidate.visa_status && (
                    <span className="flex items-center gap-1"><ShieldCheck className="h-3.5 w-3.5" /> {candidate.visa_status}</span>
                  )}
                </div>
                {links.length > 0 && (
                  <div className="mt-3 flex gap-2">
                    {links.map((l) => (
                      <a
                        key={l.label}
                        href={l.href}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center gap-1.5 rounded-lg border border-border px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                      >
                        <l.icon className="h-3.5 w-3.5" /> {l.label}
                      </a>
                    ))}
                  </div>
                )}
              </div>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={exportPdf} disabled={exporting}>
                  {exporting ? <Spinner /> : <Download className="h-3.5 w-3.5" />}
                  Export PDF
                </Button>
                <Button variant="outline" size="sm" onClick={reanalyze} disabled={reanalyzing}>
                  {reanalyzing ? <Spinner /> : <RefreshCw className="h-3.5 w-3.5" />}
                  Re-run AI
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="text-rose-500 hover:text-rose-600"
                  aria-label="Delete candidate"
                  onClick={() => setDeleteOpen(true)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap gap-1.5">
              {candidate.skills.map((s) => (
                <Badge key={s} variant="secondary">{s}</Badge>
              ))}
            </div>

            {/* Tags (v1.1) */}
            <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-border pt-3">
              <Tag className="h-3.5 w-3.5 text-muted-foreground" aria-hidden="true" />
              {candidate.tags.map((t) => (
                <Badge key={t} className="gap-1 bg-primary/10 text-primary hover:bg-primary/15">
                  {t}
                  <button
                    onClick={() => setTags(candidate.tags.filter((x) => x !== t))}
                    aria-label={`Remove tag ${t}`}
                    className="transition-colors hover:text-rose-500"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </Badge>
              ))}
              <div className="relative">
                <button
                  onClick={() => setTagPickerOpen((v) => !v)}
                  aria-label="Add tag"
                  aria-expanded={tagPickerOpen}
                  className="flex h-6 items-center gap-1 rounded-full border border-dashed border-border px-2 text-[11px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                >
                  <Plus className="h-3 w-3" /> Add tag
                </button>
                {tagPickerOpen && (
                  <div className="absolute left-0 top-8 z-30 w-52 rounded-xl border border-border bg-popover p-1.5 shadow-lg">
                    {CANDIDATE_TAGS.filter((t) => !candidate.tags.includes(t)).map((t) => (
                      <button
                        key={t}
                        onClick={() => {
                          setTags([...candidate.tags, t]);
                          setTagPickerOpen(false);
                        }}
                        className="block w-full rounded-lg px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-accent"
                      >
                        {t}
                      </button>
                    ))}
                    {CANDIDATE_TAGS.every((t) => candidate.tags.includes(t)) && (
                      <p className="px-2.5 py-1.5 text-xs text-muted-foreground">All tags applied</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Left: tabs for timeline / resume */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.08 }} className="lg:col-span-2">
          <Tabs defaultValue="timeline">
            <TabsList>
              <TabsTrigger value="timeline">Timeline</TabsTrigger>
              <TabsTrigger value="insights">AI Insights</TabsTrigger>
              <TabsTrigger value="journey">Journey</TabsTrigger>
              <TabsTrigger value="resume">Resume</TabsTrigger>
              <TabsTrigger value="pipeline">Pipeline ({apps.length})</TabsTrigger>
            </TabsList>

            <TabsContent value="timeline" className="space-y-4">
              {/* Experience */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2"><Briefcase className="h-4 w-4 text-primary" /> Experience</CardTitle>
                </CardHeader>
                <CardContent>
                  {candidate.experience.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No experience parsed from the resume.</p>
                  ) : (
                    <div className="relative space-y-5 before:absolute before:left-[5px] before:top-1 before:h-[calc(100%-8px)] before:w-px before:bg-border">
                      {candidate.experience.map((e, i) => (
                        <div key={i} className="relative pl-6">
                          <span className="absolute left-0 top-1 h-2.5 w-2.5 rounded-full border-2 border-primary bg-background" />
                          <p className="text-sm font-medium">{e.title}</p>
                          <p className="text-xs text-muted-foreground">
                            {e.company}{(e.start || e.end) && ` · ${e.start}${e.end ? ` – ${e.end}` : ""}`}
                          </p>
                          {e.description && (
                            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{e.description}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <div className="grid gap-4 sm:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2"><GraduationCap className="h-4 w-4 text-primary" /> Education</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {candidate.education.length === 0 && <p className="text-xs text-muted-foreground">None listed.</p>}
                    {candidate.education.map((e, i) => (
                      <div key={i}>
                        <p className="text-xs font-medium">{e.degree}</p>
                        <p className="text-[11px] text-muted-foreground">{e.school}{e.year && ` · ${e.year}`}</p>
                      </div>
                    ))}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2"><FolderGit2 className="h-4 w-4 text-primary" /> Projects</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {candidate.projects.length === 0 && <p className="text-xs text-muted-foreground">None listed.</p>}
                    {candidate.projects.map((p, i) => (
                      <div key={i}>
                        <p className="text-xs font-medium">{p.name}</p>
                        {p.description && <p className="text-[11px] text-muted-foreground">{p.description}</p>}
                      </div>
                    ))}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2"><Award className="h-4 w-4 text-primary" /> Certificates</CardTitle>
                  </CardHeader>
                  <CardContent>
                    {candidate.certificates.length === 0 && <p className="text-xs text-muted-foreground">None listed.</p>}
                    <ul className="space-y-1.5 text-xs text-muted-foreground">
                      {candidate.certificates.map((c, i) => <li key={i}>· {c}</li>)}
                    </ul>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2"><Languages className="h-4 w-4 text-primary" /> Languages</CardTitle>
                  </CardHeader>
                  <CardContent>
                    {candidate.languages.length === 0 && <p className="text-xs text-muted-foreground">None listed.</p>}
                    <div className="flex flex-wrap gap-1.5">
                      {candidate.languages.map((l) => <Badge key={l} variant="outline">{l}</Badge>)}
                    </div>
                  </CardContent>
                </Card>
              </div>
            </TabsContent>

            {/* V1.1: AI Insights */}
            <TabsContent value="insights" className="space-y-4">
              {!insights ? (
                <div className="space-y-4">
                  <Skeleton className="h-28" />
                  <Skeleton className="h-40" />
                </div>
              ) : (
                <>
                  <Card className="border-primary/25 bg-gradient-to-b from-primary/[0.04] to-transparent">
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Sparkles className="h-4 w-4 text-primary" /> Executive Summary
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-xs leading-relaxed">{insights.executive_summary}</p>
                      <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
                        <strong className="text-foreground">Promotion pattern:</strong> {insights.promotion_pattern}
                      </p>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle>Capability Scores</CardTitle>
                    </CardHeader>
                    <CardContent className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
                      {(
                        [
                          ["Technical", insights.technical_score],
                          ["Leadership", insights.leadership_score],
                          ["Communication", insights.communication_score],
                          ["Learning Potential", insights.learning_potential],
                          ["Career Stability", insights.career_stability],
                        ] as const
                      ).map(([label, v]) => (
                        <div key={label}>
                          <div className="mb-1 flex justify-between text-[11px]">
                            <span className="text-muted-foreground">{label}</span>
                            <span className={`font-semibold ${scoreColor(v)}`}>{v}</span>
                          </div>
                          <Progress value={v} barClassName={scoreBg(v)} />
                        </div>
                      ))}
                    </CardContent>
                  </Card>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <Card>
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <AlertTriangle className="h-4 w-4 text-rose-500" /> Red Flags
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        {insights.red_flags.length === 0 ? (
                          <p className="text-xs text-emerald-500">No red flags detected. ✅</p>
                        ) : (
                          <ul className="space-y-1.5 text-xs leading-relaxed text-muted-foreground">
                            {insights.red_flags.map((f, i) => (
                              <li key={i} className="flex gap-2"><span className="text-rose-500">!</span> {f}</li>
                            ))}
                          </ul>
                        )}
                      </CardContent>
                    </Card>
                    <Card>
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <TrendingUp className="h-4 w-4 text-emerald-500" /> Growth Prediction
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <p className="text-xs leading-relaxed text-muted-foreground">{insights.growth_prediction}</p>
                      </CardContent>
                    </Card>
                  </div>

                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Briefcase className="h-4 w-4 text-primary" /> Career Timeline
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      {insights.career_timeline.length === 0 ? (
                        <p className="text-xs text-muted-foreground">No timeline data available.</p>
                      ) : (
                        <div className="relative space-y-4 before:absolute before:left-[5px] before:top-1 before:h-[calc(100%-8px)] before:w-px before:bg-border">
                          {insights.career_timeline.map((t, i) => (
                            <div key={i} className="relative pl-6">
                              <span className="absolute left-0 top-1 h-2.5 w-2.5 rounded-full border-2 border-primary bg-background" />
                              <p className="text-xs font-medium">{t.title}{t.company && ` · ${t.company}`}</p>
                              <p className="text-[11px] text-muted-foreground">
                                {t.period}{t.note && ` · ${t.note}`}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </>
              )}
            </TabsContent>

            {/* V1.1: Journey (recruitment timeline) */}
            <TabsContent value="journey">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CalendarClock className="h-4 w-4 text-primary" /> Recruitment Journey
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {journey === null ? (
                    <Skeleton className="h-48" />
                  ) : journey.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No events yet.</p>
                  ) : (
                    <div className="relative space-y-5 before:absolute before:left-[9px] before:top-2 before:h-[calc(100%-16px)] before:w-px before:bg-border">
                      {journey.map((e, i) => {
                        const dotColor =
                          e.kind === "offer" ? "border-emerald-500" :
                          e.kind === "rejected" ? "border-rose-500" :
                          e.kind === "interview" ? "border-amber-500" :
                          "border-primary";
                        return (
                          <div key={i} className="relative pl-8">
                            <span className={`absolute left-0 top-1 h-[18px] w-[18px] rounded-full border-[3px] bg-background ${dotColor}`} />
                            <p className="text-sm font-medium">{e.title}</p>
                            <p className="text-xs text-muted-foreground">{e.detail}</p>
                            {e.timestamp && (
                              <p className="mt-0.5 text-[10px] text-muted-foreground">
                                {new Date(e.timestamp).toLocaleString(undefined, {
                                  day: "numeric", month: "short", year: "numeric",
                                  hour: "2-digit", minute: "2-digit",
                                })}
                              </p>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="resume">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-primary" />
                    {candidate.resume_filename || "Resume"}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {candidate.resume_text ? (
                    <pre className="max-h-[32rem] overflow-y-auto whitespace-pre-wrap rounded-lg bg-muted/50 p-4 font-mono text-[11px] leading-relaxed">
                      {candidate.resume_text}
                    </pre>
                  ) : (
                    <EmptyState
                      icon={FileText}
                      title="No resume text stored"
                      description="This candidate was added manually or seeded as demo data."
                    />
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="pipeline" className="space-y-2">
              {apps.length === 0 && (
                <EmptyState
                  icon={Briefcase}
                  title="Not in any pipeline"
                  description="Add this candidate to a job from the job details page."
                />
              )}
              {apps.map((a) => (
                <Card key={a.id}>
                  <CardContent className="flex items-center gap-4 p-4">
                    <div className="min-w-0 flex-1">
                      <Link href={`/jobs/${a.job_id}`} className="text-sm font-medium hover:text-primary">
                        {a.job_title}
                      </Link>
                      <p className="mt-0.5 text-[11px] text-muted-foreground">{a.match_explanation}</p>
                    </div>
                    <Badge variant="outline">{a.stage}</Badge>
                    <div className="w-32 shrink-0">
                      <div className="mb-1 flex justify-between text-[10px]">
                        <span className="text-muted-foreground">Match</span>
                        <span className={`font-semibold ${scoreColor(a.match_score)}`}>{a.match_score.toFixed(0)}%</span>
                      </div>
                      <Progress value={a.match_score} barClassName={scoreBg(a.match_score)} />
                    </div>
                  </CardContent>
                </Card>
              ))}
            </TabsContent>
          </Tabs>
        </motion.div>

        {/* Right: AI analysis */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.14 }} className="space-y-4">
          <Card className="border-primary/25 bg-gradient-to-b from-primary/[0.04] to-transparent">
            <CardHeader>
              <CardTitle className="flex items-center gap-2"><Bot className="h-4 w-4 text-primary" /> AI Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-xs leading-relaxed">{candidate.ai_summary || "Run AI analysis to generate a summary."}</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2"><ThumbsUp className="h-4 w-4 text-emerald-500" /> Strengths</CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-1.5 text-xs leading-relaxed text-muted-foreground">
                {candidate.strengths.map((s, i) => (
                  <li key={i} className="flex gap-2"><span className="text-emerald-500">+</span> {s}</li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2"><ThumbsDown className="h-4 w-4 text-amber-500" /> Watch-outs</CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-1.5 text-xs leading-relaxed text-muted-foreground">
                {candidate.weaknesses.map((s, i) => (
                  <li key={i} className="flex gap-2"><span className="text-amber-500">–</span> {s}</li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2"><MessagesSquare className="h-4 w-4 text-sky-500" /> Recommended Interview</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-xs leading-relaxed text-muted-foreground">{candidate.recommended_interview || "—"}</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-rose-500" /> Risk Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-xs leading-relaxed text-muted-foreground">{candidate.risk_analysis || "—"}</p>
            </CardContent>
          </Card>

          {apps.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-primary" /> Best Match</CardTitle>
              </CardHeader>
              <CardContent>
                {(() => {
                  const best = [...apps].sort((a, b) => b.match_score - a.match_score)[0];
                  return (
                    <div>
                      <p className="text-xs font-medium">{best.job_title}</p>
                      <div className="mt-2 space-y-2">
                        {[
                          ["Overall", best.match_score],
                          ["Skills", best.skills_match],
                          ["Experience", best.experience_match],
                          ["Education", best.education_match],
                        ].map(([label, v]) => (
                          <div key={label as string}>
                            <div className="mb-0.5 flex justify-between text-[10px]">
                              <span className="text-muted-foreground">{label}</span>
                              <span className={`font-semibold ${scoreColor(v as number)}`}>{(v as number).toFixed(0)}%</span>
                            </div>
                            <Progress value={v as number} barClassName={scoreBg(v as number)} />
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })()}
              </CardContent>
            </Card>
          )}
        </motion.div>
      </div>

      <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>Remove candidate?</DialogTitle>
            <DialogDescription>
              This permanently deletes <strong>{candidate.name}</strong> and their applications.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteOpen(false)}>Cancel</Button>
            <Button variant="destructive" onClick={remove}>Remove</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
