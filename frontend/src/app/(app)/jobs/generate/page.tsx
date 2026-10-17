"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Check,
  FileText,
  FileUp,
  Pencil,
  Sparkles,
  Upload,
  Wand2,
  X,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label, Spinner, Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/misc";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { GeneratedJD, Job } from "@/lib/types";
import { cn } from "@/lib/utils";

const EXAMPLES = [
  "We need a Data Engineer.",
  "Hiring a senior frontend engineer with React and TypeScript for our Berlin office, hybrid.",
  "Looking for a junior DevOps engineer to help with Kubernetes and CI/CD.",
];

export default function GenerateJDPage() {
  const router = useRouter();
  const [prompt, setPrompt] = useState("");
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<GeneratedJD | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [creating, setCreating] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const generate = async (text?: string) => {
    const p = (text ?? prompt).trim();
    if (!p) {
      toast.error("Describe the role first");
      return;
    }
    setGenerating(true);
    try {
      const jd = await api.post<GeneratedJD>("/api/jobs/generate", { prompt: p });
      setResult(jd);
      toast.success("Job description generated");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const generateFromFile = async (file: File) => {
    setGenerating(true);
    try {
      const jd = await api.upload<GeneratedJD>("/api/jobs/generate-from-file", [file], "file");
      setResult(jd);
      toast.success(`Generated from ${file.name}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not parse file");
    } finally {
      setGenerating(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) generateFromFile(file);
  };

  const createJob = async () => {
    if (!result) return;
    setCreating(true);
    try {
      const job = await api.post<Job>("/api/jobs", {
        title: result.title,
        department: result.department,
        seniority: result.seniority,
        employment_type: result.employment_type,
        status: "Open",
        location: "Remote",
        work_mode: "Remote",
        salary_min: result.salary_min || 0,
        salary_max: result.salary_max || 0,
        summary: result.summary,
        responsibilities: result.responsibilities,
        required_skills: result.required_skills,
        preferred_skills: result.preferred_skills,
        soft_skills: result.soft_skills,
        keywords: result.keywords,
        interview_questions: result.interview_questions,
        salary_suggestion: result.salary_suggestion,
      });
      toast.success("Job created!");
      router.push(`/jobs/${job.id}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to create job");
      setCreating(false);
    }
  };

  const editList = (key: keyof GeneratedJD, index: number, value: string) => {
    if (!result) return;
    const list = [...(result[key] as string[])];
    list[index] = value;
    setResult({ ...result, [key]: list });
  };

  const removeItem = (key: keyof GeneratedJD, index: number) => {
    if (!result) return;
    const list = (result[key] as string[]).filter((_, i) => i !== index);
    setResult({ ...result, [key]: list });
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="text-center">
        <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/20">
          <Wand2 className="h-6 w-6 text-white" />
        </div>
        <h1 className="text-xl font-bold tracking-tight">AI Job Description Generator</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Type one sentence, paste a JD, or drop a PDF — get a complete, editable job spec.
        </p>
      </motion.div>

      <Tabs defaultValue="prompt">
        <TabsList className="mx-auto flex w-fit">
          <TabsTrigger value="prompt"><Pencil className="mr-1.5 h-3 w-3" /> Describe</TabsTrigger>
          <TabsTrigger value="paste"><FileText className="mr-1.5 h-3 w-3" /> Paste JD</TabsTrigger>
          <TabsTrigger value="upload"><FileUp className="mr-1.5 h-3 w-3" /> Upload file</TabsTrigger>
        </TabsList>

        <TabsContent value="prompt">
          <Card>
            <CardContent className="space-y-3 p-5">
              <Textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={3}
                placeholder='e.g. "We need a Data Engineer."'
                className="text-sm"
              />
              <div className="flex flex-wrap gap-2">
                {EXAMPLES.map((ex) => (
                  <button
                    key={ex}
                    onClick={() => setPrompt(ex)}
                    className="rounded-full border border-border px-3 py-1 text-[11px] text-muted-foreground transition-colors hover:border-primary/50 hover:text-foreground"
                  >
                    {ex}
                  </button>
                ))}
              </div>
              <Button onClick={() => generate()} disabled={generating} className="w-full">
                {generating ? <Spinner /> : <Sparkles className="h-4 w-4" />}
                {generating ? "Generating…" : "Generate job description"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="paste">
          <Card>
            <CardContent className="space-y-3 p-5">
              <Textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={8}
                placeholder="Paste an existing job description here and AI will structure and improve it…"
                className="text-sm"
              />
              <Button onClick={() => generate()} disabled={generating} className="w-full">
                {generating ? <Spinner /> : <Sparkles className="h-4 w-4" />}
                {generating ? "Analyzing…" : "Structure & improve"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="upload">
          <div
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            onClick={() => fileRef.current?.click()}
            className={cn(
              "flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed py-14 transition-all",
              dragOver ? "border-primary bg-primary/5 scale-[1.01]" : "border-border hover:border-primary/40"
            )}
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx,.txt"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) generateFromFile(f);
                e.target.value = "";
              }}
            />
            {generating ? (
              <>
                <Spinner className="h-6 w-6 text-primary" />
                <p className="text-sm font-medium">Reading your file…</p>
              </>
            ) : (
              <>
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                  <Upload className="h-5 w-5 text-primary" />
                </div>
                <div className="text-center">
                  <p className="text-sm font-medium">Drop a JD file here, or click to browse</p>
                  <p className="mt-1 text-xs text-muted-foreground">PDF, DOCX, or TXT</p>
                </div>
              </>
            )}
          </div>
        </TabsContent>
      </Tabs>

      {/* Result */}
      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="space-y-4"
          >
            <Card className="border-primary/25">
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-primary" /> Generated Job Spec
                  <Badge variant="purple">{result.seniority}</Badge>
                  <Badge variant="secondary">{result.department}</Badge>
                </CardTitle>
                <Button onClick={createJob} disabled={creating}>
                  {creating ? <Spinner /> : <Check className="h-4 w-4" />}
                  Create this job
                </Button>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label>Title</Label>
                    <Input
                      value={result.title}
                      onChange={(e) => setResult({ ...result, title: e.target.value })}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label>Salary suggestion</Label>
                    <Input
                      value={result.salary_suggestion}
                      onChange={(e) => setResult({ ...result, salary_suggestion: e.target.value })}
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label>Summary</Label>
                  <Textarea
                    value={result.summary}
                    rows={3}
                    onChange={(e) => setResult({ ...result, summary: e.target.value })}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label>Responsibilities</Label>
                  <div className="space-y-2">
                    {result.responsibilities.map((r, i) => (
                      <div key={i} className="group flex items-center gap-2">
                        <Input value={r} onChange={(e) => editList("responsibilities", i, e.target.value)} />
                        <button
                          onClick={() => removeItem("responsibilities", i)}
                          className="text-muted-foreground opacity-0 transition-opacity hover:text-rose-500 group-hover:opacity-100"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  {(["required_skills", "preferred_skills", "soft_skills"] as const).map((key) => (
                    <div key={key} className="space-y-1.5">
                      <Label className="capitalize">{key.replace("_", " ")}</Label>
                      <div className="flex flex-wrap gap-1.5 rounded-lg border border-border p-2.5">
                        {(result[key] as string[]).map((s, i) => (
                          <Badge
                            key={`${s}-${i}`}
                            variant={key === "required_skills" ? "default" : "secondary"}
                            className="group cursor-default"
                          >
                            {s}
                            <button onClick={() => removeItem(key, i)} className="opacity-40 hover:opacity-100">
                              <X className="h-2.5 w-2.5" />
                            </button>
                          </Badge>
                        ))}
                        {(result[key] as string[]).length === 0 && (
                          <span className="text-[11px] text-muted-foreground">None</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="space-y-1.5">
                  <Label>Interview questions</Label>
                  <div className="space-y-2">
                    {result.interview_questions.map((q, i) => (
                      <div key={i} className="group flex items-center gap-2">
                        <Input value={q} onChange={(e) => editList("interview_questions", i, e.target.value)} />
                        <button
                          onClick={() => removeItem("interview_questions", i)}
                          className="text-muted-foreground opacity-0 transition-opacity hover:text-rose-500 group-hover:opacity-100"
                        >
                          <X className="h-4 w-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label>Keywords</Label>
                  <div className="flex flex-wrap gap-1.5">
                    {result.keywords.map((k, i) => (
                      <Badge key={`${k}-${i}`} variant="outline">{k}</Badge>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
