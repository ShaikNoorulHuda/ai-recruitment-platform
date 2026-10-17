"use client";

import {
  Activity as ActivityIcon,
  Database,
  Plus,
  ScrollText,
  ShieldAlert,
  ShieldCheck,
  Users,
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
import { Avatar, EmptyState, Label, Skeleton, Spinner, Switch } from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "@/components/ui/toast";
import { api, ApiError } from "@/lib/api";
import type { AdminUser, AuditEntry, UsageStats } from "@/lib/types";
import { timeAgo } from "@/lib/utils";
import { useAuth } from "@/store/auth";

// Canonical RBAC roles (see docs/PERMISSIONS.md). Legacy values like
// "HR Manager" still work — the backend maps them automatically.
const ROLES = ["HR Director", "Recruiter", "Hiring Manager", "Interviewer", "Read Only"];

export default function AdminPage() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [logs, setLogs] = useState<AuditEntry[] | null>(null);
  const [usage, setUsage] = useState<UsageStats | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role: "Recruiter", department: "" });

  const load = useCallback(() => {
    api.get<AdminUser[]>("/api/admin/users").then(setUsers).catch((e) => {
      if (e instanceof ApiError && e.status === 403) setForbidden(true);
      setUsers([]);
    });
    api.get<AuditEntry[]>("/api/admin/audit-logs?limit=50").then(setLogs).catch(() => setLogs([]));
    api.get<UsageStats>("/api/admin/usage").then(setUsage).catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const patchUser = async (u: AdminUser, patch: Partial<AdminUser>) => {
    setUsers((prev) => (prev ?? []).map((x) => (x.id === u.id ? { ...x, ...patch } : x)));
    try {
      await api.patch(`/api/admin/users/${u.id}`, patch);
      toast.success(`${u.full_name} updated`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Update failed");
      load();
    }
  };

  const createUser = async () => {
    setBusy(true);
    try {
      await api.post("/api/admin/users", form);
      toast.success(`User ${form.full_name} created`);
      setCreateOpen(false);
      setForm({ email: "", full_name: "", password: "", role: "Recruiter", department: "" });
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Create failed");
    } finally {
      setBusy(false);
    }
  };

  if (forbidden) {
    return (
      <EmptyState
        icon={ShieldAlert}
        title="Admin access required"
        description="Your account does not have administrator permissions. Ask a workspace admin to grant access."
      />
    );
  }

  const usageCards = usage
    ? ([
        ["Users", `${usage.active_users}/${usage.users}`, "active accounts"],
        ["Candidates", usage.candidates, "in talent pool"],
        ["Applications", usage.applications, `across ${usage.jobs} jobs`],
        ["Interviews", usage.interviews, "scheduled + completed"],
        ["Emails sent", usage.emails_sent, "via automation"],
        ["Documents", usage.documents, "in document center"],
        ["AI operations", usage.ai_operations, "logged"],
        ["Storage", `${(usage.storage_bytes / 1024 / 1024).toFixed(1)} MB`, "resumes + documents"],
      ] as const)
    : [];

  return (
    <div className="space-y-5">
      {/* Usage */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-4 w-4 text-primary" /> Usage Analytics
          </CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-4">
          {!usage && [...Array(8)].map((_, i) => <Skeleton key={i} className="h-12" />)}
          {usageCards.map(([label, value, sub]) => (
            <div key={label}>
              <p className="text-xl font-bold tracking-tight">{value}</p>
              <p className="text-[11px] font-medium">{label}</p>
              <p className="text-[10px] text-muted-foreground">{sub}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Users */}
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle className="flex items-center gap-2">
              <Users className="h-4 w-4 text-primary" /> Users & Roles
            </CardTitle>
            <Button size="sm" variant="outline" onClick={() => setCreateOpen(true)}>
              <Plus className="h-3.5 w-3.5" /> Add user
            </Button>
          </CardHeader>
          <CardContent className="space-y-2">
            {users === null && [...Array(4)].map((_, i) => <Skeleton key={i} className="h-16" />)}
            {(users ?? []).map((u) => (
              <div key={u.id} className="rounded-xl border border-border p-3">
                <div className="flex items-center gap-3">
                  <Avatar name={u.full_name} color={u.avatar_color} size="sm" />
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1.5 text-xs font-semibold">
                      {u.full_name}
                      {u.is_admin && (
                        <Badge className="bg-primary/10 text-[9px] text-primary"><ShieldCheck className="mr-0.5 h-2.5 w-2.5" />Admin</Badge>
                      )}
                      {!u.active && <Badge variant="outline" className="text-[9px]">Deactivated</Badge>}
                    </span>
                    <span className="block truncate text-[11px] text-muted-foreground">
                      {u.email}{u.department ? ` · ${u.department}` : ""}
                    </span>
                  </span>
                </div>
                <div className="mt-2.5 flex flex-wrap items-center gap-3">
                  <Select value={u.role} onValueChange={(role) => patchUser(u, { role })}>
                    <SelectTrigger className="h-7 w-40 text-xs"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {(ROLES.includes(u.role) ? ROLES : [u.role, ...ROLES]).map((r) => (
                        <SelectItem key={r} value={r}>{r}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <label className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                    <Switch
                      checked={u.is_admin}
                      onCheckedChange={(v) => patchUser(u, { is_admin: v })}
                      disabled={u.id === me?.id}
                      aria-label={`Admin access for ${u.full_name}`}
                    />
                    Admin
                  </label>
                  <label className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                    <Switch
                      checked={u.active}
                      onCheckedChange={(v) => patchUser(u, { active: v })}
                      disabled={u.id === me?.id}
                      aria-label={`Active status for ${u.full_name}`}
                    />
                    Active
                  </label>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        {/* Audit log */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ScrollText className="h-4 w-4 text-primary" /> Audit Log
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-1">
            {logs === null && [...Array(6)].map((_, i) => <Skeleton key={i} className="h-10" />)}
            {logs !== null && logs.length === 0 && (
              <EmptyState icon={ActivityIcon} title="No audit entries yet" />
            )}
            <div className="max-h-[28rem] space-y-1 overflow-y-auto">
              {(logs ?? []).map((l) => (
                <div key={l.id} className="flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-xs hover:bg-accent">
                  <Badge variant="secondary" className="shrink-0 font-mono text-[9px]">{l.action}</Badge>
                  <span className="min-w-0 flex-1 truncate text-muted-foreground">
                    {l.user_email}{l.detail ? ` — ${l.detail}` : ""}
                  </span>
                  <span className="shrink-0 text-[10px] text-muted-foreground">
                    {l.created_at ? timeAgo(l.created_at) : ""}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Create user */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>Add user</DialogTitle>
            <DialogDescription>Invite a recruiter or hiring manager to the workspace.</DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            <div className="space-y-1.5">
              <Label>Full name</Label>
              <Input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </div>
            <div className="space-y-1.5">
              <Label>Email</Label>
              <Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div className="space-y-1.5">
              <Label>Temporary password (min 8 chars)</Label>
              <Input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label>Role</Label>
                <Select value={form.role} onValueChange={(role) => setForm({ ...form, role })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {ROLES.map((r) => <SelectItem key={r} value={r}>{r}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label>Department</Label>
                <Input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button onClick={createUser} disabled={busy || !form.email || !form.full_name || form.password.length < 8}>
              {busy && <Spinner />} Create user
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
