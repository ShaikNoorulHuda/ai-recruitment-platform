"use client";

import { motion } from "framer-motion";
import {
  Bot,
  CalendarClock,
  CheckSquare,
  Mail,
  Send,
  Sparkles,
  Trash2,
  UserPlus,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, Skeleton, Spinner } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { ChatMessage, CopilotContext } from "@/lib/types";
import { cn } from "@/lib/utils";
import { useAuth } from "@/store/auth";

const SUGGESTIONS = [
  "Who is my strongest backend engineer?",
  "Compare the top five candidates for Senior Data Engineer",
  "Who should I interview tomorrow?",
  "Summarize today's activity",
  "Which candidates need follow-up?",
  "Write interview feedback for Amira Hassan",
  "Generate an offer letter for Ingrid Johansson",
  "Generate a rejection email for Rajesh Kumar",
];

/** Markdown: bold, inline code, code blocks, lists, tables, line breaks. */
function renderMarkdown(text: string): string {
  const esc = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const blocks = esc.split(/```/);
  const parts = blocks.map((b, i) => {
    if (i % 2 === 1) {
      const body = b.replace(/^[a-z]*\n/, "");
      return `<pre class="copilot-code">${body}</pre>`;
    }
    let s = b
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
    // tables
    const lines = s.split("\n");
    const out: string[] = [];
    let inTable = false;
    for (const line of lines) {
      if (/^\|.*\|$/.test(line.trim())) {
        if (/^\|[\s|:-]+\|$/.test(line.trim())) continue;
        const cells = line.trim().slice(1, -1).split("|").map((c) => c.trim());
        if (!inTable) {
          out.push("<table><tr>" + cells.map((c) => `<th>${c}</th>`).join("") + "</tr>");
          inTable = true;
        } else {
          out.push("<tr>" + cells.map((c) => `<td>${c}</td>`).join("") + "</tr>");
        }
      } else {
        if (inTable) {
          out.push("</table>");
          inTable = false;
        }
        if (/^- /.test(line)) out.push(`<li>${line.slice(2)}</li>`);
        else out.push(line);
      }
    }
    if (inTable) out.push("</table>");
    s = out.join("\n");
    s = s.replace(/(<li>[\s\S]*?<\/li>)(\n(?!<li>))/g, "<ul>$1</ul>$2");
    return s.replace(/\n{2,}/g, "<br/><br/>").replace(/\n(?!<)/g, "<br/>");
  });
  return parts.join("");
}

export default function CopilotPage() {
  const { user } = useAuth();
  const [messages, setMessages] = useState<ChatMessage[] | null>(null);
  const [context, setContext] = useState<CopilotContext | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const load = useCallback(() => {
    api.get<ChatMessage[]>("/api/chat").then(setMessages).catch(() => setMessages([]));
    api.get<CopilotContext>("/api/copilot/context").then(setContext).catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const send = async (text?: string) => {
    const message = (text ?? input).trim();
    if (!message || sending) return;
    setInput("");
    setSending(true);
    setMessages((prev) => [
      ...(prev ?? []),
      { id: -Date.now(), role: "user", content: message, created_at: new Date().toISOString() },
    ]);
    try {
      const updated = await api.post<ChatMessage[]>("/api/chat", { message });
      setMessages(updated);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Copilot request failed");
    } finally {
      setSending(false);
    }
  };

  const clear = async () => {
    try {
      await api.delete("/api/chat");
      setMessages([]);
      toast.success("Conversation cleared");
    } catch {
      toast.error("Failed to clear conversation");
    }
  };

  const ctxCards = context
    ? [
        {
          icon: CalendarClock,
          label: "Interviews next 48h",
          value: context.interviews.length,
          prompt: "Who should I interview tomorrow?",
        },
        {
          icon: CheckSquare,
          label: "Pending approvals",
          value: context.pending_approvals,
          prompt: "Give me a pipeline overview",
        },
        {
          icon: Mail,
          label: "Email drafts waiting",
          value: context.email_drafts,
          prompt: "Which candidates need follow-up?",
        },
        {
          icon: UserPlus,
          label: "New candidates (48h)",
          value: context.new_candidates_48h,
          prompt: "Summarize today's activity",
        },
      ]
    : [];

  return (
    <div className="mx-auto grid h-[calc(100vh-7.5rem)] max-w-6xl gap-4 lg:grid-cols-[1fr_280px]">
      {/* Chat column */}
      <Card className="flex min-h-0 flex-col">
        <CardHeader className="flex-row items-center justify-between space-y-0 border-b border-border py-3.5">
          <CardTitle className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600">
              <Bot className="h-4 w-4 text-white" />
            </span>
            Recruiter Copilot
            <Badge variant="secondary" className="text-[10px]">grounded in your live data</Badge>
          </CardTitle>
          <Button variant="ghost" size="sm" onClick={clear} aria-label="Clear conversation">
            <Trash2 className="h-3.5 w-3.5" /> Clear
          </Button>
        </CardHeader>

        <CardContent className="flex min-h-0 flex-1 flex-col p-0">
          <div className="min-h-0 flex-1 space-y-4 overflow-y-auto px-5 py-4">
            {messages === null && (
              <div className="space-y-3">
                <Skeleton className="h-16 w-2/3" />
                <Skeleton className="ml-auto h-10 w-1/2" />
                <Skeleton className="h-24 w-3/4" />
              </div>
            )}
            {messages?.length === 0 && (
              <div className="flex h-full flex-col items-center justify-center gap-3 text-center">
                <Sparkles className="h-7 w-7 text-primary" />
                <p className="text-sm font-medium">Ask anything about your hiring pipeline</p>
                <p className="max-w-sm text-xs text-muted-foreground">
                  The copilot knows your jobs, candidates, stages, interviews and notes — try a suggestion on the right.
                </p>
              </div>
            )}
            {messages?.map((m) => (
              <div key={m.id} className={cn("flex gap-3", m.role === "user" && "flex-row-reverse")}>
                {m.role === "assistant" ? (
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600">
                    <Bot className="h-3.5 w-3.5 text-white" />
                  </span>
                ) : (
                  <Avatar name={user?.full_name || "You"} color={user?.avatar_color} size="sm" />
                )}
                <div
                  className={cn(
                    "chat-md max-w-[85%] rounded-2xl px-4 py-2.5 text-[13px] leading-relaxed",
                    m.role === "user"
                      ? "rounded-tr-sm bg-primary text-primary-foreground"
                      : "rounded-tl-sm border border-border bg-card"
                  )}
                  dangerouslySetInnerHTML={{ __html: renderMarkdown(m.content) }}
                />
              </div>
            ))}
            {sending && (
              <div className="flex items-center gap-3">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600">
                  <Bot className="h-3.5 w-3.5 text-white" />
                </span>
                <div className="flex gap-1 rounded-2xl border border-border bg-card px-4 py-3">
                  {[0, 1, 2].map((i) => (
                    <motion.span
                      key={i}
                      animate={{ opacity: [0.3, 1, 0.3] }}
                      transition={{ repeat: Infinity, duration: 1.1, delay: i * 0.18 }}
                      className="h-1.5 w-1.5 rounded-full bg-muted-foreground"
                    />
                  ))}
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
            className="flex items-center gap-2 border-t border-border p-3"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask the copilot… e.g. “Who is my strongest backend engineer?”"
              aria-label="Copilot message"
              className="h-10 flex-1 rounded-xl border border-border bg-background px-4 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
            <Button type="submit" size="icon" className="h-10 w-10" aria-label="Send message" disabled={sending || !input.trim()}>
              {sending ? <Spinner /> : <Send className="h-4 w-4" />}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Context sidebar */}
      <div className="hidden min-h-0 flex-col gap-4 overflow-y-auto lg:flex">
        <Card>
          <CardHeader>
            <CardTitle className="text-xs">Today at a glance</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {!context && [...Array(4)].map((_, i) => <Skeleton key={i} className="h-10" />)}
            {ctxCards.map((c) => (
              <button
                key={c.label}
                onClick={() => send(c.prompt)}
                className="flex w-full items-center gap-3 rounded-xl border border-border p-2.5 text-left transition-colors hover:border-primary/40"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10">
                  <c.icon className="h-4 w-4 text-primary" />
                </span>
                <span className="flex-1 text-xs">{c.label}</span>
                <span className="text-lg font-bold text-primary">{c.value}</span>
              </button>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-xs">Suggested prompts</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1.5">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                disabled={sending}
                className="w-full rounded-lg border border-border bg-background px-3 py-2 text-left text-[11px] leading-snug text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground disabled:opacity-50"
              >
                {s}
              </button>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
