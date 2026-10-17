"use client";

import {
  Download,
  FolderKanban,
  Plus,
  Search,
  Sparkles,
  Trash2,
  UserMinus,
  UserPlus,
  Users,
} from "lucide-react";
import Link from "next/link";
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
import { EmptyState, Label, Skeleton, Spinner } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { PoolItem, PoolMemberRow, PoolRecommendation } from "@/lib/types";
import { avatarColor, cn } from "@/lib/utils";
import { Avatar } from "@/components/ui/misc";

export default function PoolsPage() {
  const [pools, setPools] = useState<PoolItem[] | null>(null);
  const [selected, setSelected] = useState<PoolItem | null>(null);
  const [members, setMembers] = useState<PoolMemberRow[] | null>(null);
  const [recs, setRecs] = useState<PoolRecommendation[] | null>(null);
  const [memberQuery, setMemberQuery] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [newSkills, setNewSkills] = useState("");
  const [busy, setBusy] = useState(false);

  const loadPools = useCallback(() => {
    api.get<PoolItem[]>("/api/pools").then((p) => {
      setPools(p);
      setSelected((prev) => (prev ? p.find((x) => x.id === prev.id) ?? p[0] ?? null : p[0] ?? null));
    }).catch(() => setPools([]));
  }, []);

  useEffect(() => {
    loadPools();
  }, [loadPools]);

  const loadMembers = useCallback(() => {
    if (!selected) return;
    setMembers(null);
    setRecs(null);
    const q = memberQuery ? `?q=${encodeURIComponent(memberQuery)}` : "";
    api.get<PoolMemberRow[]>(`/api/pools/${selected.id}/members${q}`).then(setMembers).catch(() => setMembers([]));
    api.get<PoolRecommendation[]>(`/api/pools/${selected.id}/recommendations`).then(setRecs).catch(() => setRecs([]));
  }, [selected, memberQuery]);

  useEffect(() => {
    const t = setTimeout(loadMembers, memberQuery ? 250 : 0);
    return () => clearTimeout(t);
  }, [loadMembers, memberQuery]);

  const createPool = async () => {
    if (!newName.trim()) return;
    setBusy(true);
    try {
      await api.post("/api/pools", {
        name: newName.trim(),
        skills: newSkills.split(",").map((s) => s.trim()).filter(Boolean),
      });
      toast.success(`Pool "${newName.trim()}" created`);
      setCreateOpen(false);
      setNewName("");
      setNewSkills("");
      loadPools();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Create failed");
    } finally {
      setBusy(false);
    }
  };

  const removePool = async (p: PoolItem) => {
    try {
      await api.delete(`/api/pools/${p.id}`);
      toast.success(`Pool "${p.name}" deleted`);
      setSelected(null);
      loadPools();
    } catch {
      toast.error("Delete failed");
    }
  };

  const addRec = async (r: PoolRecommendation) => {
    if (!selected) return;
    try {
      await api.post(`/api/pools/${selected.id}/members`, { candidate_id: r.id });
      toast.success(`${r.name} added to ${selected.name}`);
      loadMembers();
      loadPools();
    } catch {
      toast.error("Add failed");
    }
  };

  const removeMember = async (m: PoolMemberRow) => {
    if (!selected) return;
    try {
      await api.delete(`/api/pools/${selected.id}/members/${m.id}`);
      toast.success(`${m.name} removed`);
      loadMembers();
      loadPools();
    } catch {
      toast.error("Remove failed");
    }
  };

  const exportCsv = async () => {
    if (!selected) return;
    try {
      await api.download(`/api/pools/${selected.id}/export`, "pool_export.csv");
      toast.success("Pool exported to CSV");
    } catch {
      toast.error("Export failed");
    }
  };

  return (
    <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
      {/* Pool list */}
      <Card className="h-fit">
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle className="flex items-center gap-2">
            <FolderKanban className="h-4 w-4 text-primary" /> Pools
          </CardTitle>
          <Button size="sm" variant="outline" onClick={() => setCreateOpen(true)} aria-label="Create pool">
            <Plus className="h-3.5 w-3.5" /> New
          </Button>
        </CardHeader>
        <CardContent className="space-y-1">
          {pools === null && [...Array(6)].map((_, i) => <Skeleton key={i} className="h-11" />)}
          {(pools ?? []).map((p) => (
            <button
              key={p.id}
              onClick={() => setSelected(p)}
              aria-pressed={selected?.id === p.id}
              className={cn(
                "flex w-full items-center gap-2.5 rounded-xl border px-3 py-2.5 text-left transition-colors",
                selected?.id === p.id ? "border-primary bg-primary/5" : "border-transparent hover:bg-accent"
              )}
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-xs font-medium">{p.name}</span>
                <span className="block truncate text-[10px] text-muted-foreground">
                  {p.skills.slice(0, 3).join(", ") || "No skill criteria"}
                </span>
              </span>
              <Badge variant="secondary">{p.member_count}</Badge>
            </button>
          ))}
        </CardContent>
      </Card>

      {/* Pool detail */}
      <div className="space-y-4">
        {selected ? (
          <>
            <Card>
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <div>
                  <CardTitle>{selected.name}</CardTitle>
                  <p className="mt-1 text-xs text-muted-foreground">{selected.description || "Reusable talent pool."}</p>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={exportCsv}>
                    <Download className="h-3.5 w-3.5" /> Export CSV
                  </Button>
                  <Button size="sm" variant="outline" className="text-rose-500 hover:text-rose-600" onClick={() => removePool(selected)} aria-label="Delete pool">
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <div className="relative mb-3">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                  <Input
                    value={memberQuery}
                    onChange={(e) => setMemberQuery(e.target.value)}
                    placeholder="Search pool membersâ€¦"
                    className="pl-9"
                  />
                </div>
                {members === null && <Skeleton className="h-40" />}
                {members !== null && members.length === 0 && (
                  <EmptyState icon={Users} title="No members yet" description="Add candidates from the AI recommendations below." />
                )}
                <div className="grid gap-2 sm:grid-cols-2">
                  {(members ?? []).map((m) => (
                    <div key={m.member_id} className="flex items-center gap-3 rounded-xl border border-border p-3">
                      <Avatar name={m.name} color={avatarColor(m.name)} size="sm" />
                      <span className="min-w-0 flex-1">
                        <Link href={`/candidates/${m.id}`} className="block truncate text-xs font-medium hover:text-primary">
                          {m.name}
                        </Link>
                        <span className="block truncate text-[10px] text-muted-foreground">
                          {m.current_title} Â· {m.years_experience.toFixed(0)} yrs
                        </span>
                      </span>
                      <button
                        onClick={() => removeMember(m)}
                        aria-label={`Remove ${m.name} from pool`}
                        className="text-muted-foreground transition-colors hover:text-rose-500"
                      >
                        <UserMinus className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className="border-primary/25 bg-gradient-to-b from-primary/[0.03] to-transparent">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-primary" /> AI Recommendations
                </CardTitle>
              </CardHeader>
              <CardContent>
                {recs === null && <Skeleton className="h-24" />}
                {recs !== null && recs.length === 0 && (
                  <p className="text-xs text-muted-foreground">No further matches found for this pool&apos;s criteria.</p>
                )}
                <div className="grid gap-2 sm:grid-cols-2">
                  {(recs ?? []).map((r) => (
                    <div key={r.id} className="flex items-center gap-3 rounded-xl border border-border bg-card p-3">
                      <Avatar name={r.name} color={avatarColor(r.name)} size="sm" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-xs font-medium">{r.name}</span>
                        <span className="block truncate text-[10px] text-muted-foreground">
                          {r.current_title} Â· matches {r.matched_skills.slice(0, 3).join(", ")}
                        </span>
                      </span>
                      <span className="text-xs font-bold text-primary">{r.score.toFixed(0)}%</span>
                      <Button size="sm" variant="outline" onClick={() => addRec(r)} aria-label={`Add ${r.name} to pool`}>
                        <UserPlus className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </>
        ) : (
          pools !== null && <EmptyState icon={FolderKanban} title="Create your first pool" action={<Button onClick={() => setCreateOpen(true)}><Plus className="h-4 w-4" /> New pool</Button>} />
        )}
      </div>

      {/* Create dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>New talent pool</DialogTitle>
            <DialogDescription>Group candidates for reuse across roles. AI recommends members from skill criteria.</DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1.5">
              <Label>Name</Label>
              <Input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="e.g. Python Developers" />
            </div>
            <div className="space-y-1.5">
              <Label>Skill criteria (comma-separated)</Label>
              <Input value={newSkills} onChange={(e) => setNewSkills(e.target.value)} placeholder="Python, FastAPI, SQL" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button onClick={createPool} disabled={busy || !newName.trim()}>
              {busy && <Spinner />} Create pool
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

