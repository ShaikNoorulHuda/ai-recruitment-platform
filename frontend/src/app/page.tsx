"use client";

import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  Bot,
  Check,
  ChevronDown,
  FileText,
  Kanban,
  MessagesSquare,
  Moon,
  ScanSearch,
  Sparkles,
  Sun,
  Trophy,
  Users,
  Wand2,
} from "lucide-react";
import Link from "next/link";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { hasToken } from "@/lib/api";
import { cn } from "@/lib/utils";

/* ------------------------------------------------------------------ */
/* Content                                                             */
/* ------------------------------------------------------------------ */

const FEATURES = [
  {
    icon: Wand2,
    title: "AI Job Description Writer",
    body: "Turn one sentence into a complete, structured job spec — responsibilities, requirements, salary band and screening questions included.",
  },
  {
    icon: ScanSearch,
    title: "Instant CV Parsing",
    body: "Drop a PDF, DOCX or TXT and get a structured candidate profile in seconds: skills, experience, education, projects and languages.",
  },
  {
    icon: Trophy,
    title: "AI Candidate Ranking",
    body: "Every applicant is scored against the job across skills, experience and education, so your shortlist builds itself.",
  },
  {
    icon: Kanban,
    title: "Drag-and-Drop Pipeline",
    body: "A live kanban of your entire funnel. Move candidates between stages and let scores, tasks and activity update automatically.",
  },
  {
    icon: MessagesSquare,
    title: "Interview Toolkit",
    body: "AI generates a full question kit — technical, behavioural, scenario — plus a scoring rubric for every scheduled interview.",
  },
  {
    icon: Bot,
    title: "AI Recruiter Chat",
    body: "Ask anything about your live pipeline: compare candidates, summarise applicants, draft outreach — grounded in your real data.",
  },
];

const METRICS = [
  { value: "72%", label: "less time screening CVs" },
  { value: "3.4×", label: "faster shortlist to interview" },
  { value: "91%", label: "of users hire within 30 days" },
  { value: "12k+", label: "candidates ranked monthly" },
];

const PRICING = [
  {
    name: "Starter",
    price: "€0",
    period: "forever",
    tagline: "For solo founders making their first hires.",
    features: ["1 active job", "25 candidates / month", "AI job descriptions", "CV parsing", "Email support"],
    cta: "Start free",
    highlight: false,
  },
  {
    name: "Growth",
    price: "€49",
    period: "per user / month",
    tagline: "For teams hiring every month.",
    features: [
      "Unlimited jobs & candidates",
      "AI ranking & match scores",
      "Pipeline automation",
      "Interview kits & rubrics",
      "AI Recruiter Chat",
      "Analytics dashboard",
      "Priority support",
    ],
    cta: "Start 14-day trial",
    highlight: true,
  },
  {
    name: "Enterprise",
    price: "Custom",
    period: "annual billing",
    tagline: "For organisations with compliance needs.",
    features: [
      "Everything in Growth",
      "SSO / SAML",
      "Custom AI models & prompts",
      "ATS & HRIS integrations",
      "Audit logs & data residency",
      "Dedicated success manager",
    ],
    cta: "Talk to sales",
    highlight: false,
  },
];

const TESTIMONIALS = [
  {
    quote:
      "We replaced three tools with TalentOS. The AI ranking alone cut our screening time from days to an afternoon — and the shortlists are genuinely better.",
    name: "Elena Fischer",
    role: "Head of Talent, Nordwind Technologies",
  },
  {
    quote:
      "The interview kits are the feature I didn't know I needed. Every hiring manager walks in prepared, and our candidate feedback scores went up immediately.",
    name: "Marcus Webb",
    role: "Engineering Director, Fjord Labs",
  },
  {
    quote:
      "As a 40-person startup we can't afford a recruiting team. TalentOS is our recruiting team. We made five hires last quarter without an agency.",
    name: "Priya Raghavan",
    role: "Co-founder & COO, Statline",
  },
];

const FAQS = [
  {
    q: "How does the AI candidate ranking work?",
    a: "Each candidate's parsed profile is compared against the job's requirements across skills coverage, seniority and experience, and education. You get a transparent per-dimension score, not a black-box number — and you can re-run the analysis any time the job spec changes.",
  },
  {
    q: "Which CV formats can I upload?",
    a: "PDF, DOCX and plain text, in any common layout. Parsing takes a few seconds per file and multiple files can be uploaded at once. Every parsed field stays editable, so you're never stuck with a bad extraction.",
  },
  {
    q: "Can I bring my own AI provider key?",
    a: "Yes. On the Growth plan you can plug in your own API key under Settings → API Keys, and all generation runs against your account with your data-retention terms.",
  },
  {
    q: "Is my candidate data secure?",
    a: "Candidate data is encrypted in transit and at rest, is never used to train models, and can be deleted permanently at any time. Enterprise plans add SSO, audit logs and regional data residency.",
  },
  {
    q: "Do you integrate with our existing ATS?",
    a: "TalentOS works standalone out of the box. On Enterprise we offer two-way sync with common ATS and HRIS platforms, plus a REST API for custom workflows.",
  },
];

/* ------------------------------------------------------------------ */
/* Small pieces                                                        */
/* ------------------------------------------------------------------ */

function SectionHeading({ eyebrow, title, sub }: { eyebrow: string; title: string; sub?: string }) {
  return (
    <div className="mx-auto max-w-2xl text-center">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">{eyebrow}</p>
      <h2 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">{title}</h2>
      {sub && <p className="mt-4 text-sm leading-relaxed text-muted-foreground sm:text-base">{sub}</p>}
    </div>
  );
}

function FaqItem({ q, a }: { q: string; a: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-xl border border-border bg-card">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-xl"
      >
        {q}
        <ChevronDown
          className={cn("h-4 w-4 shrink-0 text-muted-foreground transition-transform", open && "rotate-180")}
        />
      </button>
      {open && <p className="px-5 pb-4 text-sm leading-relaxed text-muted-foreground">{a}</p>}
    </div>
  );
}

/* Abstract product preview built from primitives — no images needed. */
function ProductPreview() {
  return (
    <div
      aria-hidden="true"
      className="relative mx-auto mt-16 w-full max-w-4xl overflow-hidden rounded-2xl border border-border bg-card shadow-2xl shadow-primary/10"
    >
      <div className="flex items-center gap-1.5 border-b border-border px-4 py-3">
        <span className="h-2.5 w-2.5 rounded-full bg-rose-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-amber-400/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
        <span className="ml-3 h-4 w-48 rounded bg-muted" />
      </div>
      <div className="grid grid-cols-[150px_1fr] max-sm:grid-cols-1">
        <div className="hidden space-y-2 border-r border-border p-4 sm:block">
          {[Users, FileText, Trophy, Kanban, BarChart3].map((I, i) => (
            <div key={i} className={cn("flex items-center gap-2 rounded-md px-2 py-1.5", i === 2 && "bg-primary/10")}>
              <I className={cn("h-3.5 w-3.5", i === 2 ? "text-primary" : "text-muted-foreground/60")} />
              <span className={cn("h-2 rounded bg-muted", i === 2 ? "w-16 bg-primary/30" : "w-14")} />
            </div>
          ))}
        </div>
        <div className="space-y-4 p-5">
          <div className="grid grid-cols-3 gap-3">
            {["87%", "94%", "3.4×"].map((v, i) => (
              <div key={i} className="rounded-xl border border-border p-3">
                <p className="text-lg font-bold text-primary">{v}</p>
                <div className="mt-1.5 h-2 w-16 rounded bg-muted" />
              </div>
            ))}
          </div>
          <div className="space-y-2.5 rounded-xl border border-border p-4">
            {[92, 86, 74, 61].map((w, i) => (
              <div key={i} className="flex items-center gap-3">
                <span className="h-6 w-6 shrink-0 rounded-full bg-gradient-to-br from-indigo-400 to-violet-500" />
                <div className="h-2 w-24 rounded bg-muted max-sm:w-14" />
                <div className="ml-auto h-1.5 w-1/3 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500"
                    style={{ width: `${w}%` }}
                  />
                </div>
                <span className="w-8 text-right text-[11px] font-semibold text-primary">{w}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
/* ------------------------------------------------------------------ */
/* Page                                                                */
/* ------------------------------------------------------------------ */

export default function LandingPage() {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  const [authed, setAuthed] = useState(false);

  useEffect(() => {
    setMounted(true);
    setAuthed(hasToken());
  }, []);

  const appHref = authed ? "/dashboard" : "/login";

  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <header className="sticky top-0 z-40 border-b border-border bg-background/80 backdrop-blur-md">
        <nav
          aria-label="Main"
          className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6"
        >
          <Link href="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 shadow-sm">
              <Sparkles className="h-4 w-4 text-white" />
            </span>
            <span className="text-sm font-bold tracking-tight">TalentOS AI</span>
          </Link>
          <div className="ml-auto hidden items-center gap-6 text-[13px] font-medium text-muted-foreground md:flex">
            <a href="#features" className="transition-colors hover:text-foreground">Features</a>
            <a href="#pricing" className="transition-colors hover:text-foreground">Pricing</a>
            <a href="#testimonials" className="transition-colors hover:text-foreground">Customers</a>
            <a href="#faq" className="transition-colors hover:text-foreground">FAQ</a>
          </div>
          <div className="ml-auto flex items-center gap-2 md:ml-0">
            <button
              onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
              aria-label="Toggle theme"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              {mounted && resolvedTheme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {authed ? (
              <Button asChild size="sm">
                <Link href="/dashboard">
                  Open dashboard <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </Button>
            ) : (
              <>
                <Button asChild variant="ghost" size="sm" className="max-sm:hidden">
                  <Link href="/login">Sign in</Link>
                </Button>
                <Button asChild size="sm">
                  <Link href="/login">Get started</Link>
                </Button>
              </>
            )}
          </div>
        </nav>
      </header>

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden px-4 pb-24 pt-20 sm:px-6 sm:pt-28">
          <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
            <div className="aurora-blob absolute -top-24 left-1/4 h-72 w-72 rounded-full bg-indigo-500/25" />
            <div className="aurora-blob absolute right-1/4 top-10 h-80 w-80 rounded-full bg-violet-500/20 [animation-delay:-5s]" />
          </div>
          <div className="mx-auto max-w-3xl text-center">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
            >
              <p className="mx-auto inline-flex items-center gap-2 rounded-full border border-border bg-card px-3.5 py-1.5 text-xs font-medium text-muted-foreground shadow-sm">
                <Sparkles className="h-3.5 w-3.5 text-primary" />
                The AI Operating System for Modern Recruitment
              </p>
              <h1 className="mt-6 text-4xl font-bold leading-[1.08] tracking-tight sm:text-6xl">
                Hire better people,{" "}
                <span className="bg-gradient-to-r from-indigo-500 to-violet-500 bg-clip-text text-transparent">
                  10× faster
                </span>
              </h1>
              <p className="mx-auto mt-6 max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
                TalentOS writes your job specs, parses every CV, ranks every candidate and preps every
                interview — so your team spends time with people, not paperwork.
              </p>
              <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
                <Button asChild size="lg">
                  <Link href={appHref}>
                    {authed ? "Open dashboard" : "Try the live demo"} <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button asChild variant="outline" size="lg">
                  <a href="#pricing">View pricing</a>
                </Button>
              </div>
              <p className="mt-4 text-xs text-muted-foreground">
                Free forever for your first job · No credit card required
              </p>
            </motion.div>
          </div>
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.15 }}
          >
            <ProductPreview />
          </motion.div>
        </section>

        {/* Metrics */}
        <section aria-label="Key metrics" className="border-y border-border bg-card/50 px-4 py-12 sm:px-6">
          <div className="mx-auto grid max-w-5xl grid-cols-2 gap-8 text-center md:grid-cols-4">
            {METRICS.map((m) => (
              <div key={m.label}>
                <p className="text-3xl font-bold tracking-tight text-primary">{m.value}</p>
                <p className="mt-1 text-xs text-muted-foreground">{m.label}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Features */}
        <section id="features" className="scroll-mt-20 px-4 py-24 sm:px-6">
          <SectionHeading
            eyebrow="Features"
            title="Everything between job spec and offer letter"
            sub="One workspace that covers the entire hiring loop, with AI doing the repetitive 80%."
          />
          <div className="mx-auto mt-14 grid max-w-6xl gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 14 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-60px" }}
                transition={{ duration: 0.35, delay: (i % 3) * 0.07 }}
                className="rounded-2xl border border-border bg-card p-6 transition-shadow hover:shadow-lg hover:shadow-primary/5"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                  <f.icon className="h-5 w-5 text-primary" />
                </div>
                <h3 className="mt-4 text-sm font-semibold">{f.title}</h3>
                <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">{f.body}</p>
              </motion.div>
            ))}
          </div>
        </section>

        {/* Pricing */}
        <section id="pricing" className="scroll-mt-20 border-t border-border bg-card/30 px-4 py-24 sm:px-6">
          <SectionHeading
            eyebrow="Pricing"
            title="Simple pricing that scales with your hiring"
            sub="Start free. Upgrade when the pipeline fills up. Cancel any time."
          />
          <div className="mx-auto mt-14 grid max-w-5xl gap-6 lg:grid-cols-3">
            {PRICING.map((tier) => (
              <div
                key={tier.name}
                className={cn(
                  "relative flex flex-col rounded-2xl border bg-card p-7",
                  tier.highlight
                    ? "border-primary shadow-xl shadow-primary/10 lg:-my-3 lg:py-10"
                    : "border-border"
                )}
              >
                {tier.highlight && (
                  <span className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-primary px-3 py-1 text-[10px] font-semibold uppercase tracking-wide text-primary-foreground">
                    Most popular
                  </span>
                )}
                <h3 className="text-sm font-semibold">{tier.name}</h3>
                <p className="mt-1 text-xs text-muted-foreground">{tier.tagline}</p>
                <p className="mt-5 flex items-baseline gap-1.5">
                  <span className="text-4xl font-bold tracking-tight">{tier.price}</span>
                  <span className="text-xs text-muted-foreground">{tier.period}</span>
                </p>
                <ul className="mt-6 flex-1 space-y-2.5">
                  {tier.features.map((f) => (
                    <li key={f} className="flex items-start gap-2.5 text-[13px]">
                      <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      {f}
                    </li>
                  ))}
                </ul>
                <Button asChild variant={tier.highlight ? "default" : "outline"} className="mt-7 w-full">
                  <Link href={appHref}>{tier.cta}</Link>
                </Button>
              </div>
            ))}
          </div>
        </section>

        {/* Testimonials */}
        <section id="testimonials" className="scroll-mt-20 px-4 py-24 sm:px-6">
          <SectionHeading
            eyebrow="Customers"
            title="Teams that stopped drowning in CVs"
          />
          <div className="mx-auto mt-14 grid max-w-6xl gap-5 md:grid-cols-3">
            {TESTIMONIALS.map((t) => (
              <figure key={t.name} className="flex flex-col rounded-2xl border border-border bg-card p-7">
                <div aria-hidden="true" className="flex gap-0.5 text-amber-400">
                  {"★★★★★".split("").map((s, i) => (
                    <span key={i} className="text-sm">{s}</span>
                  ))}
                </div>
                <blockquote className="mt-4 flex-1 text-sm leading-relaxed text-foreground/90">
                  “{t.quote}”
                </blockquote>
                <figcaption className="mt-6 flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-indigo-400 to-violet-500 text-xs font-semibold text-white">
                    {t.name.split(" ").map((w) => w[0]).join("")}
                  </span>
                  <span>
                    <span className="block text-xs font-semibold">{t.name}</span>
                    <span className="block text-[11px] text-muted-foreground">{t.role}</span>
                  </span>
                </figcaption>
              </figure>
            ))}
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="scroll-mt-20 border-t border-border bg-card/30 px-4 py-24 sm:px-6">
          <SectionHeading eyebrow="FAQ" title="Frequently asked questions" />
          <div className="mx-auto mt-12 max-w-2xl space-y-3">
            {FAQS.map((f) => (
              <FaqItem key={f.q} {...f} />
            ))}
          </div>
        </section>

        {/* CTA */}
        <section className="px-4 py-24 sm:px-6">
          <div className="relative mx-auto max-w-4xl overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-600 to-violet-600 px-6 py-16 text-center shadow-2xl shadow-primary/20 sm:px-16">
            <div aria-hidden="true" className="pointer-events-none absolute inset-0 opacity-20 [background:radial-gradient(circle_at_30%_20%,white,transparent_45%)]" />
            <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Your next great hire is already in your inbox
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-indigo-100">
              Stop skimming CVs. Let TalentOS surface the right people, prep the interviews and keep
              your pipeline moving — starting today, for free.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <Button asChild size="lg" variant="secondary" className="bg-white text-indigo-700 hover:bg-white/90">
                <Link href={appHref}>
                  {authed ? "Open dashboard" : "Try the live demo"} <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-border px-4 py-10 sm:px-6">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 sm:flex-row">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600">
              <Sparkles className="h-3.5 w-3.5 text-white" />
            </span>
            <span className="text-xs font-semibold">TalentOS AI</span>
          </div>
          <nav aria-label="Footer" className="flex gap-5 text-xs text-muted-foreground">
            <a href="#features" className="transition-colors hover:text-foreground">Features</a>
            <a href="#pricing" className="transition-colors hover:text-foreground">Pricing</a>
            <a href="#faq" className="transition-colors hover:text-foreground">FAQ</a>
            <Link href="/login" className="transition-colors hover:text-foreground">Sign in</Link>
          </nav>
          <p className="text-[11px] text-muted-foreground">
            © {new Date().getFullYear()} TalentOS AI. Demo product.
          </p>
        </div>
      </footer>
    </div>
  );
}
