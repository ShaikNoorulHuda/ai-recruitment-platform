"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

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
import { Label, Spinner } from "@/components/ui/misc";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Job } from "@/lib/types";

const schema = z.object({
  title: z.string().min(2, "Title is required"),
  department: z.string().min(1),
  location: z.string().min(1, "Location is required"),
  work_mode: z.string(),
  employment_type: z.string(),
  seniority: z.string(),
  status: z.string(),
  salary_min: z.coerce.number().min(0),
  salary_max: z.coerce.number().min(0),
  currency: z.string(),
  hiring_manager: z.string(),
  deadline: z.string(),
  summary: z.string(),
  required_skills: z.string(),
  preferred_skills: z.string(),
});

type FormValues = z.infer<typeof schema>;

function csv(list: string[]) {
  return list.join(", ");
}

function parseCsv(s: string) {
  return s
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
}

export function JobFormDialog({
  open,
  onOpenChange,
  job,
  onSaved,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  job: Job | null;
  onSaved: (j: Job) => void;
}) {
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema) as never,
    defaultValues: {
      title: "",
      department: "Engineering",
      location: "",
      work_mode: "Remote",
      employment_type: "Full-time",
      seniority: "Mid",
      status: "Open",
      salary_min: 0,
      salary_max: 0,
      currency: "USD",
      hiring_manager: "",
      deadline: "",
      summary: "",
      required_skills: "",
      preferred_skills: "",
    },
  });

  useEffect(() => {
    if (open) {
      reset(
        job
          ? {
              title: job.title,
              department: job.department,
              location: job.location,
              work_mode: job.work_mode,
              employment_type: job.employment_type,
              seniority: job.seniority,
              status: job.status,
              salary_min: job.salary_min,
              salary_max: job.salary_max,
              currency: job.currency,
              hiring_manager: job.hiring_manager,
              deadline: job.deadline ? job.deadline.slice(0, 10) : "",
              summary: job.summary,
              required_skills: csv(job.required_skills),
              preferred_skills: csv(job.preferred_skills),
            }
          : undefined
      );
    }
  }, [open, job, reset]);

  const onSubmit = async (v: FormValues) => {
    const payload = {
      ...v,
      deadline: v.deadline ? new Date(v.deadline).toISOString() : null,
      required_skills: parseCsv(v.required_skills),
      preferred_skills: parseCsv(v.preferred_skills),
    };
    try {
      const saved = job
        ? await api.patch<Job>(`/api/jobs/${job.id}`, payload)
        : await api.post<Job>("/api/jobs", payload);
      toast.success(job ? "Job updated" : "Job created");
      onSaved(saved);
      onOpenChange(false);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to save job");
    }
  };

  const selects: {
    field: keyof FormValues;
    label: string;
    options: string[];
  }[] = [
    { field: "department", label: "Department", options: ["Engineering", "Data", "Product", "Design", "Infrastructure", "Marketing", "Sales", "People"] },
    { field: "work_mode", label: "Work mode", options: ["Remote", "Hybrid", "Onsite"] },
    { field: "seniority", label: "Seniority", options: ["Junior", "Mid", "Senior", "Lead", "Principal"] },
    { field: "employment_type", label: "Employment", options: ["Full-time", "Part-time", "Contract", "Internship"] },
    { field: "status", label: "Status", options: ["Open", "Draft", "Closed", "Archived"] },
    { field: "currency", label: "Currency", options: ["USD", "EUR", "GBP", "CHF", "PLN"] },
  ];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{job ? "Edit Job" : "Create Job"}</DialogTitle>
          <DialogDescription>
            {job ? "Update the role details below." : "Define the role. You can also use the AI Job Writer to draft it for you."}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5 sm:col-span-2">
              <Label>Job title *</Label>
              <Input placeholder="e.g. Senior Data Engineer" {...register("title")} />
              {errors.title && <p className="text-xs text-rose-500">{errors.title.message}</p>}
            </div>

            {selects.map((s) => (
              <div key={s.field} className="space-y-1.5">
                <Label>{s.label}</Label>
                <Select
                  value={String(watch(s.field) ?? "")}
                  onValueChange={(v) => setValue(s.field, v as never)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {s.options.map((o) => (
                      <SelectItem key={o} value={o}>
                        {o}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            ))}

            <div className="space-y-1.5">
              <Label>Location *</Label>
              <Input placeholder="e.g. Berlin, Germany" {...register("location")} />
              {errors.location && <p className="text-xs text-rose-500">{errors.location.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label>Hiring manager</Label>
              <Input placeholder="e.g. Elena Fischer" {...register("hiring_manager")} />
            </div>
            <div className="space-y-1.5">
              <Label>Salary min</Label>
              <Input type="number" {...register("salary_min")} />
            </div>
            <div className="space-y-1.5">
              <Label>Salary max</Label>
              <Input type="number" {...register("salary_max")} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label>Hiring deadline</Label>
              <Input type="date" {...register("deadline")} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label>Summary</Label>
              <Textarea rows={3} placeholder="What is this role about?" {...register("summary")} />
            </div>
            <div className="space-y-1.5">
              <Label>Required skills (comma-separated)</Label>
              <Textarea rows={2} placeholder="Python, SQL, Airflow" {...register("required_skills")} />
            </div>
            <div className="space-y-1.5">
              <Label>Preferred skills (comma-separated)</Label>
              <Textarea rows={2} placeholder="dbt, Snowflake" {...register("preferred_skills")} />
            </div>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting && <Spinner />}
              {job ? "Save changes" : "Create job"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
