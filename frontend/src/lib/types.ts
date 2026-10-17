export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  company: string;
  avatar_color: string;
  theme: string;
  notifications_email: boolean;
  notifications_app: boolean;
}

export interface Job {
  id: number;
  title: string;
  department: string;
  location: string;
  work_mode: string;
  employment_type: string;
  seniority: string;
  status: string;
  salary_min: number;
  salary_max: number;
  currency: string;
  hiring_manager: string;
  deadline: string | null;
  summary: string;
  responsibilities: string[];
  required_skills: string[];
  preferred_skills: string[];
  soft_skills: string[];
  keywords: string[];
  interview_questions: string[];
  salary_suggestion: string;
  description: string;
  created_at: string;
  applicant_count: number;
}

export interface GeneratedJD {
  title: string;
  department: string;
  seniority: string;
  employment_type: string;
  summary: string;
  responsibilities: string[];
  required_skills: string[];
  preferred_skills: string[];
  soft_skills: string[];
  salary_suggestion: string;
  salary_min: number;
  salary_max: number;
  interview_questions: string[];
  keywords: string[];
}

export interface ExperienceItem {
  title: string;
  company: string;
  start: string;
  end: string;
  description: string;
}

export interface EducationItem {
  degree: string;
  school: string;
  year: string;
}

export interface ProjectItem {
  name: string;
  description: string;
}

export interface Candidate {
  id: number;
  name: string;
  email: string;
  phone: string;
  location: string;
  current_title: string;
  current_employer: string;
  years_experience: number;
  skills: string[];
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  certificates: string[];
  languages: string[];
  github: string;
  linkedin: string;
  portfolio: string;
  visa_status: string;
  resume_filename: string;
  resume_text: string;
  ai_summary: string;
  strengths: string[];
  weaknesses: string[];
  recommended_interview: string;
  risk_analysis: string;
  source: string;
  tags: string[];
  created_at: string;
}

export interface Application {
  id: number;
  job_id: number;
  candidate_id: number;
  stage: string;
  match_score: number;
  skills_match: number;
  experience_match: number;
  education_match: number;
  match_explanation: string;
  created_at: string;
  candidate_name: string;
  candidate_title: string;
  job_title: string;
}

export interface RubricItem {
  criterion: string;
  description: string;
  weight: number;
}

export interface Interview {
  id: number;
  application_id: number;
  title: string;
  interviewer: string;
  scheduled_at: string | null;
  duration_minutes: number;
  kind: string;
  technical_questions: string[];
  behavioural_questions: string[];
  scenario_questions: string[];
  rubric: RubricItem[];
  notes: string;
  score: number | null;
  decision: string;
  status: string;
  candidate_name: string;
  job_title: string;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface Task {
  id: number;
  title: string;
  done: boolean;
  due_date: string | null;
  priority: string;
}

export interface Activity {
  id: number;
  kind: string;
  message: string;
  created_at: string;
}

export interface DashboardData {
  cards: {
    applications: number;
    new_applications_week: number;
    open_jobs: number;
    candidates: number;
    interviews_scheduled: number;
    avg_match_score: number;
    hires_in_progress: number;
    active_pipeline: number;
  };
  funnel: { stage: string; count: number }[];
  trend: { date: string; applications: number }[];
  upcoming_interviews: {
    id: number;
    title: string;
    kind: string;
    scheduled_at: string | null;
    candidate_name: string;
    job_title: string;
    interviewer: string;
  }[];
  insights: string[];
}

export interface AnalyticsData {
  funnel: { stage: string; count: number }[];
  avg_match_score: number;
  total_applications: number;
  avg_days_in_pipeline: number;
  candidates_by_skill: { skill: string; count: number }[];
  score_distribution: { bucket: string; count: number }[];
  job_stats: {
    id?: number;
    job: string;
    applications: number;
    avg_match: number;
    in_interview: number;
    offers: number;
  }[];
}

export const STAGES = ["Applied", "Screening", "Interview", "Final", "Offer", "Rejected"] as const;

// ---------- V1.1 ----------

export interface CompareRow {
  id: number;
  name: string;
  current_title: string;
  years_experience: number;
  skills: string[];
  education: EducationItem[];
  certificates: string[];
  projects: ProjectItem[];
  strengths: string[];
  weaknesses: string[];
  match_score: number;
  skills_match: number | null;
  experience_match: number | null;
  education_match: number | null;
  missing_skills: string[];
  recommended_salary: string;
  recommendation: string;
}

export interface CompareResult {
  job: { id: number; title: string } | null;
  candidates: CompareRow[];
  ai_summary: string;
}

export interface CareerTimelineItem {
  period: string;
  title: string;
  company: string;
  note: string;
}

export interface CandidateInsights {
  executive_summary: string;
  career_timeline: CareerTimelineItem[];
  promotion_pattern: string;
  leadership_score: number;
  technical_score: number;
  communication_score: number;
  learning_potential: number;
  career_stability: number;
  red_flags: string[];
  growth_prediction: string;
}

export interface TimelineEvent {
  kind: string;
  title: string;
  detail: string;
  timestamp: string | null;
}

export interface AppNotification {
  id: number;
  kind: string;
  title: string;
  body: string;
  link: string;
  read: boolean;
  priority?: string; // v2.0: normal | high
  created_at: string;
}

export interface EmailDraft {
  candidate_id: number;
  name: string;
  email: string;
  subject: string;
  body: string;
}

export interface NLSearchResult {
  filters: {
    skills: string[];
    location: string;
    min_years: number;
    max_years: number;
    seniority: string;
    keywords: string[];
  };
  results: {
    id: number;
    name: string;
    current_title: string;
    location: string;
    years_experience: number;
    skills: string[];
    tags: string[];
  }[];
  count: number;
}

export interface DashboardExtras {
  weekly: {
    applications_this_week: number;
    applications_last_week: number;
    interviews_scheduled_week: number;
    offers_week: number;
  };
  avg_time_to_hire_days: number;
  recommendation: {
    candidate_id: number;
    candidate_name: string;
    job_title: string;
    match_score: number;
    action: string;
    reason: string;
  } | null;
  recent_candidates: { id: number; name: string; title: string; created_at: string | null }[];
  recent_jobs: { id: number; title: string; status: string; created_at: string | null }[];
}

// ---------- V2.0 ----------

export interface CommentItem {
  id: number;
  author_name: string;
  author_role: string;
  body: string;
  mentions: string[];
  created_at: string;
}

export interface ApprovalItem {
  id: number;
  application_id: number;
  kind: string;
  status: string;
  requested_by: string;
  decided_by: string;
  note: string;
  candidate_id: number | null;
  candidate_name: string;
  job_title: string;
  match_score: number;
  stage: string;
  created_at: string | null;
  decided_at: string | null;
}

export interface EmailTemplateItem {
  id: number;
  kind: string;
  name: string;
  subject: string;
  body: string;
}

export interface EmailItem {
  id: number;
  candidate_id: number | null;
  to_email: string;
  template_kind: string;
  subject: string;
  body: string;
  status: string;
  sent_at: string | null;
  created_at: string | null;
}

export interface PoolItem {
  id: number;
  name: string;
  description: string;
  skills: string[];
  member_count: number;
  created_at: string | null;
}

export interface PoolMemberRow {
  member_id: number;
  id: number;
  name: string;
  current_title: string;
  location: string;
  years_experience: number;
  skills: string[];
  tags: string[];
}

export interface PoolRecommendation {
  id: number;
  name: string;
  current_title: string;
  years_experience: number;
  matched_skills: string[];
  score: number;
}

export interface DocumentMeta {
  id: number;
  name: string;
  kind: string;
  entity_type: string;
  entity_id: number | null;
  version: number;
  size: number;
  created_at: string | null;
}

export interface DocumentDetail extends Omit<DocumentMeta, "size"> {
  content: string;
  versions: { id: number; version: number; created_at: string | null }[];
}

export interface AdminUser {
  id: number;
  email: string;
  full_name: string;
  role: string;
  department: string;
  is_admin: boolean;
  active: boolean;
  avatar_color: string;
  created_at: string | null;
}

export interface UsageStats {
  users: number;
  active_users: number;
  candidates: number;
  jobs: number;
  applications: number;
  interviews: number;
  emails_sent: number;
  documents: number;
  ai_operations: number;
  audit_entries: number;
  storage_bytes: number;
}

export interface AuditEntry {
  id: number;
  user_email: string;
  action: string;
  detail: string;
  created_at: string | null;
}

export interface ExecAnalytics {
  kpis: {
    time_to_hire_days: number;
    time_to_fill_days: number;
    offer_acceptance_rate: number;
    interview_conversion_rate: number;
    applications_per_job: number;
    total_applications: number;
    open_jobs: number;
    recruiter_actions_week: number;
  };
  funnel: { stage: string; count: number }[];
  sources: { source: string; count: number }[];
  departments: { department: string; applications: number }[];
  locations: { location: string; count: number }[];
  languages: { language: string; count: number }[];
  top_skills: { skill: string; count: number }[];
  filters: { departments: string[]; locations: string[] };
}

export interface MatchBreakdown {
  overall_score: number;
  confidence: number;
  dimensions: { dimension: string; score: number; explanation: string }[];
  summary: string;
}

export interface SearchHit {
  type: string;
  id: number;
  title: string;
  subtitle: string;
  link: string;
}

export interface CopilotContext {
  interviews: { id: number; title: string; candidate: string; when: string; day: string }[];
  pending_approvals: number;
  email_drafts: number;
  new_candidates_48h: number;
}

export const CANDIDATE_TAGS = [
  "High Priority",
  "Graduate",
  "Urgent",
  "Visa Required",
  "Remote",
  "Excellent Communication",
  "Python Expert",
  "Data Engineer",
] as const;
