"use client";

import {
  Award,
  Briefcase,
  Download,
  FileSignature,
  FileText,
  History,
  NotebookPen,
  ScrollText,
  Search,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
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
import type { DocumentDetail, DocumentMeta } from "@/lib/types";
import { cn, timeAgo } from "@/lib/utils";

const KINDS = ["CV", "Job Description", "Offer Letter", "Interview Notes", "Contract", "Certificate"] as const;

const KIND_ICONS: Record<string, typeof FileText> = {
  CV: FileText,
  "Job Description": Briefcase,
  "Offer Letter": FileSignature,
  "Interview Notes": NotebookPen,
  Contract: ScrollText,
  Certificate: Award,
};

export default function DocumentsPage() {
  const [docs, setDocs] = useState<DocumentMeta[] | null>(null);
  const [kind, setKind] = useState("all");
  const [q, setQ] = useState("");
  const [preview, setPreview] = useState<DocumentDetail | null>(null);

  const load = useCallback(() => {
    const params = new URLSearchParams();
    if (kind !== "all") params.set("kind", kind);
    if (q) params.set("q", q);
    api.get<DocumentMeta[]>(`/api/documents?${params}`).then(setDocs).catch(() => setDocs([]));
  }, [kind, q]);

  useEffect(() => {
    const t = setTimeout(load, q ? 250 : 0);
    return () => clearTimeout(t);
  }, [load, q]);

  const open = async (d: DocumentMeta) => {
    try {
      setPreview(await api.get<DocumentDetail>(`/api/documents/${d.id}`));
    } catch {
      toast.error("Could not open document");
    }
  };

  const download = async (id: number, name: string) => {
    try {
      await api.download(`/api/documents/${id}/download`, `${name}.txt`);
      toast.success("Document downloaded");
    } catch {
      toast.error("Download failed");
    }
  };

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search documentsâ€¦" className="pl-9" />
        </div>
        <Select value={kind} onValueChange={setKind}>
          <SelectTrigger className="w-48"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All types</SelectItem>
            {KINDS.map((k) => <SelectItem key={k} value={k}>{k}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>

      {/* Grid */}
      {docs === null ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[...Array(9)].map((_, i) => <Skeleton key={i} className="h-24" />)}
        </div>
      ) : docs.length === 0 ? (
        <EmptyState icon={FileText} title="No documents found" description="Documents are created automatically from CVs, job descriptions and offers." />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {docs.map((d) => {
            const Icon = KIND_ICONS[d.kind] ?? FileText;
            return (
              <button
                key={d.id}
                onClick={() => open(d)}
                className="group flex items-start gap-3 rounded-xl border border-border bg-card p-4 text-left transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/10">
                  <Icon className="h-4 w-4 text-primary" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-xs font-semibold">{d.name}</span>
                  <span className="mt-0.5 flex items-center gap-2 text-[10px] text-muted-foreground">
                    <Badge variant="secondary" className="text-[9px]">{d.kind}</Badge>
                    {d.version > 1 && <span className={cn("flex items-center gap-0.5")}><History className="h-2.5 w-2.5" /> v{d.version}</span>}
                    <span>{(d.size / 1024).toFixed(1)} KB</span>
                  </span>
                  <span className="mt-1 block text-[10px] text-muted-foreground">
                    {d.created_at ? timeAgo(d.created_at) : ""}
                  </span>
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Preview */}
      <Dialog open={preview !== null} onOpenChange={(o) => !o && setPreview(null)}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-primary" /> {preview?.name}
            </DialogTitle>
            <DialogDescription>
              {preview?.kind} Â· version {preview?.version}
              {preview && preview.versions.length > 1 && ` Â· ${preview.versions.length} versions`}
            </DialogDescription>
          </DialogHeader>
          {preview && preview.versions.length > 1 && (
            <div className="flex flex-wrap gap-1.5">
              {preview.versions.map((v) => (
                <button
                  key={v.id}
                  onClick={() => api.get<DocumentDetail>(`/api/documents/${v.id}`).then(setPreview).catch(() => {})}
                  className={cn(
                    "rounded-full border px-2.5 py-1 text-[10px] transition-colors",
                    v.version === preview.version ? "border-primary bg-primary/10 text-primary" : "border-border text-muted-foreground hover:text-foreground"
                  )}
                >
                  v{v.version}{v.created_at ? ` Â· ${timeAgo(v.created_at)}` : ""}
                </button>
              ))}
            </div>
          )}
          <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded-xl bg-muted/40 p-4 font-mono text-[11px] leading-relaxed">
            {preview?.content || "Empty document."}
          </pre>
          <DialogFooter>
            <Button variant="outline" onClick={() => preview && download(preview.id, preview.name)}>
              <Download className="h-3.5 w-3.5" /> Download
            </Button>
            <Button variant="outline" onClick={() => setPreview(null)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
