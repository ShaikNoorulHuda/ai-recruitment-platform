"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Bot, Send, Sparkles, Trash2, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/misc";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";
import { cn } from "@/lib/utils";

const SUGGESTIONS = [
  "Who is my strongest Data Engineer?",
  "Which candidates need follow-up?",
  "Find missing skills for the Machine Learning Engineer job",
  "Generate an offer letter for Ingrid Johansson",
  "Generate an interview invitation for Amira Hassan",
  "Summarize this job: Product Manager - Growth",
];

/** Minimal markdown renderer: bold, lists, tables, line breaks. */
function renderMarkdown(text: string): string {
  const esc = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  const lines = esc.split("\n");
  const out: string[] = [];
  let listTag: "ul" | "ol" | null = null;
  let tableBuf: string[] = [];

  const flushTable = () => {
    if (!tableBuf.length) return;
    const rows = tableBuf.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r));
    const html = rows
      .map((r, i) => {
        const cells = r.split("|").slice(1, -1).map((c) => c.trim());
        const tag = i === 0 ? "th" : "td";
        return `<tr>${cells.map((c) => `<${tag}>${c}</${tag}>`).join("")}</tr>`;
      })
      .join("");
    out.push(`<table>${html}</table>`);
    tableBuf = [];
  };

  for (const line of lines) {
    if (/^\s*\|.*\|\s*$/.test(line)) {
      tableBuf.push(line);
      continue;
    }
    flushTable();
    const withBold = line.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    const isUl = /^\s*[-•]\s+/.test(withBold);
    const isOl = /^\s*\d+\.\s+/.test(withBold);
    if (isUl || isOl) {
      const tag = isUl ? "ul" : "ol";
      if (listTag !== tag) {
        if (listTag) out.push(`</${listTag}>`);
        out.push(`<${tag}>`);
        listTag = tag;
      }
      out.push(`<li>${withBold.replace(/^\s*(?:[-•]|\d+\.)\s+/, "")}</li>`);
    } else {
      if (listTag) {
        out.push(`</${listTag}>`);
        listTag = null;
      }
      if (withBold.trim()) out.push(`<p>${withBold}</p>`);
    }
  }
  if (listTag) out.push(`</${listTag}>`);
  flushTable();
  return out.join("");
}

export function ChatPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open && !loaded) {
      api
        .get<ChatMessage[]>("/api/chat")
        .then((m) => {
          setMessages(m);
          setLoaded(true);
        })
        .catch(() => setLoaded(true));
    }
  }, [open, loaded]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  const send = async (text?: string) => {
    const message = (text ?? input).trim();
    if (!message || sending) return;
    setInput("");
    setSending(true);
    const optimistic: ChatMessage = {
      id: -Date.now(),
      role: "user",
      content: message,
      created_at: new Date().toISOString(),
    };
    setMessages((m) => [...m, optimistic]);
    try {
      const pair = await api.post<ChatMessage[]>("/api/chat", { message });
      setMessages((m) => [...m.filter((x) => x.id !== optimistic.id), ...pair]);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to send");
      setMessages((m) => m.filter((x) => x.id !== optimistic.id));
      setInput(message);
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

  return (
    <AnimatePresence>
      {open && (
        <motion.aside
          initial={{ x: 400, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: 400, opacity: 0 }}
          transition={{ type: "tween", duration: 0.22, ease: "easeOut" }}
          className="fixed inset-y-0 right-0 z-40 flex w-full max-w-sm flex-col border-l border-border bg-card shadow-2xl"
        >
          <div className="flex items-center gap-2.5 border-b border-border px-4 py-3.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600">
              <Bot className="h-4 w-4 text-white" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold leading-none">AI Recruiter</p>
              <p className="mt-0.5 text-[10px] text-muted-foreground">
                Grounded in your live pipeline
              </p>
            </div>
            <button
              onClick={clear}
              title="Clear conversation"
              aria-label="Clear conversation"
              className="text-muted-foreground transition-colors hover:text-foreground"
            >
              <Trash2 className="h-4 w-4" />
            </button>
            <button
              onClick={onClose}
              aria-label="Close chat"
              className="text-muted-foreground hover:text-foreground"
            >
              ✕
            </button>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
            {messages.length === 0 && (
              <div className="mt-6 space-y-3">
                <div className="flex flex-col items-center gap-2 text-center">
                  <Sparkles className="h-6 w-6 text-primary" />
                  <p className="text-sm font-medium">Ask me anything about your pipeline</p>
                  <p className="text-xs text-muted-foreground">
                    I can rank candidates, draft emails, and compare profiles.
                  </p>
                </div>
                <div className="space-y-2">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      onClick={() => send(s)}
                      className="w-full rounded-lg border border-border bg-background px-3 py-2 text-left text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={cn("flex gap-2.5", m.role === "user" && "flex-row-reverse")}
              >
                <div
                  className={cn(
                    "flex h-7 w-7 shrink-0 items-center justify-center rounded-lg",
                    m.role === "assistant"
                      ? "bg-gradient-to-br from-indigo-500 to-violet-600 text-white"
                      : "bg-muted text-muted-foreground"
                  )}
                >
                  {m.role === "assistant" ? <Bot className="h-3.5 w-3.5" /> : <User className="h-3.5 w-3.5" />}
                </div>
                <div
                  className={cn(
                    "chat-md max-w-[85%] rounded-xl px-3 py-2 text-xs leading-relaxed",
                    m.role === "assistant"
                      ? "bg-muted/60"
                      : "bg-primary text-primary-foreground"
                  )}
                  dangerouslySetInnerHTML={{ __html: renderMarkdown(m.content) }}
                />
              </div>
            ))}

            {sending && (
              <div className="flex gap-2.5">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 text-white">
                  <Bot className="h-3.5 w-3.5" />
                </div>
                <div className="flex items-center gap-1.5 rounded-xl bg-muted/60 px-3 py-2.5">
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:0ms]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:150ms]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:300ms]" />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="border-t border-border p-3">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                send();
              }}
              className="flex items-center gap-2"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask the AI recruiter…"
                className="h-9 flex-1 rounded-lg border border-border bg-background px-3 text-xs focus:outline-none focus:ring-2 focus:ring-ring"
              />
              <Button type="submit" size="icon" aria-label="Send message" disabled={sending || !input.trim()}>
                {sending ? <Spinner /> : <Send className="h-4 w-4" />}
              </Button>
            </form>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
