const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("talentos_token") || sessionStorage.getItem("talentos_token");
}

export function setToken(token: string, remember: boolean) {
  if (remember) localStorage.setItem("talentos_token", token);
  else sessionStorage.setItem("talentos_token", token);
}

export function clearToken() {
  localStorage.removeItem("talentos_token");
  sessionStorage.removeItem("talentos_token");
}

export function hasToken() {
  return !!getToken();
}

async function handle<T>(res: Response): Promise<T> {
  if (res.status === 401 && typeof window !== "undefined") {
    clearToken();
    if (!window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

function headers(): HeadersInit {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  const t = getToken();
  if (t) h["Authorization"] = `Bearer ${t}`;
  return h;
}

export const api = {
  get: <T>(path: string) =>
    fetch(`${API_BASE}${path}`, { headers: headers() }).then((r) => handle<T>(r)),
  post: <T>(path: string, body?: unknown) =>
    fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: headers(),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }).then((r) => handle<T>(r)),
  patch: <T>(path: string, body: unknown) =>
    fetch(`${API_BASE}${path}`, {
      method: "PATCH",
      headers: headers(),
      body: JSON.stringify(body),
    }).then((r) => handle<T>(r)),
  delete: <T>(path: string) =>
    fetch(`${API_BASE}${path}`, { method: "DELETE", headers: headers() }).then((r) =>
      handle<T>(r)
    ),
  /** Download a file (e.g. PDF report) and trigger a browser save. */
  download: async (path: string, fallbackName: string) => {
    const h: Record<string, string> = {};
    const t = getToken();
    if (t) h["Authorization"] = `Bearer ${t}`;
    const res = await fetch(`${API_BASE}${path}`, { headers: h });
    if (!res.ok) throw new ApiError(res.status, res.statusText);
    const blob = await res.blob();
    const cd = res.headers.get("Content-Disposition") || "";
    const m = /filename="?([^";]+)"?/.exec(cd);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = m?.[1] || fallbackName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  upload: <T>(path: string, files: File[], field = "files") => {
    const fd = new FormData();
    files.forEach((f) => fd.append(field, f));
    const h: Record<string, string> = {};
    const t = getToken();
    if (t) h["Authorization"] = `Bearer ${t}`;
    return fetch(`${API_BASE}${path}`, { method: "POST", headers: h, body: fd }).then((r) =>
      handle<T>(r)
    );
  },
};
