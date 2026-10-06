export type ApiErrorCode = "network" | "timeout" | "http";

export type ErrorContext =
  | "login"
  | "signup"
  | "guest"
  | "addRepo"
  | "demo"
  | "replay"
  | "autofix"
  | "applyFix"
  | "feedback"
  | "diff"
  | "trace"
  | "load"
  | "updateRepo"
  | "removeRepo"
  | "generic";

export class ApiError extends Error {
  readonly status: number;
  readonly code: ApiErrorCode;
  readonly detail: unknown;
  readonly fieldErrors: Record<string, string>;

  constructor(options: {
    status?: number;
    code: ApiErrorCode;
    detail?: unknown;
    fieldErrors?: Record<string, string>;
  }) {
    super(typeof options.detail === "string" ? options.detail : `Request failed (${options.code})`);
    this.name = "ApiError";
    this.status = options.status ?? 0;
    this.code = options.code;
    this.detail = options.detail;
    this.fieldErrors = options.fieldErrors ?? {};
  }
}

const FIELD_MESSAGES: Record<string, string> = {
  email: "Enter a valid email address.",
  password: "Enter your password.",
  github_owner: "Enter the GitHub owner or organization.",
  github_repo: "Enter the repository name.",
};

const FALLBACKS: Record<ErrorContext, string> = {
  login: "We couldn't sign you in. Please try again.",
  signup: "We couldn't create your account. Please try again.",
  guest: "We couldn't start a guest session. Please try again.",
  addRepo: "We couldn't connect this repository. Please try again.",
  demo: "The demo review didn't run. Please try again.",
  replay: "The replay didn't run. Please try again.",
  autofix: "We couldn't create the fix PR. Please try again.",
  applyFix: "We couldn't apply this fix. Please try again.",
  feedback: "Your feedback wasn't saved. Please try again.",
  diff: "We couldn't load the diff for this review.",
  trace: "We couldn't load the trace for this review.",
  load: "We couldn't load this page. Please try again.",
  updateRepo: "We couldn't update this repository. Please try again.",
  removeRepo: "We couldn't remove this repository. Please try again.",
  generic: "Something went wrong. Please try again.",
};

const OVERRIDES: Partial<Record<ErrorContext, Partial<Record<number, string>>>> = {
  login: { 401: "Incorrect email or password." },
  signup: { 409: "An account with this email already exists. Try signing in instead." },
  addRepo: {
    404: "We couldn't find that repository on GitHub. Check the owner and name.",
    409: "This repository is already connected.",
  },
  demo: { 503: "Demo reviews are turned off right now." },
  replay: { 409: "This review can't be replayed because its original input wasn't saved." },
  autofix: { 409: "A fix PR is already being created for this review." },
  feedback: { 409: "You've already given feedback on this finding." },
};

function fieldName(loc: unknown): string | null {
  if (!Array.isArray(loc) || loc.length === 0) return null;
  const last = loc[loc.length - 1];
  return typeof last === "string" ? last : null;
}

function fieldErrorsFrom(detail: unknown): Record<string, string> {
  if (!Array.isArray(detail)) return {};
  const errors: Record<string, string> = {};
  for (const item of detail) {
    if (typeof item !== "object" || item === null) continue;
    const field = fieldName((item as { loc?: unknown }).loc);
    if (field && !errors[field]) {
      errors[field] = FIELD_MESSAGES[field] ?? "This value isn't valid.";
    }
  }
  return errors;
}

export async function toApiError(res: Response): Promise<ApiError> {
  let detail: unknown;
  try {
    const body: unknown = await res.json();
    detail = typeof body === "object" && body !== null && "detail" in body ? (body as { detail: unknown }).detail : body;
  } catch {
    detail = undefined;
  }
  return new ApiError({ status: res.status, code: "http", detail, fieldErrors: fieldErrorsFrom(detail) });
}

export function toTransportError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;
  if (err instanceof DOMException && err.name === "AbortError") return new ApiError({ code: "timeout" });
  return new ApiError({ code: "network" });
}

function isReadable(detail: unknown): detail is string {
  return (
    typeof detail === "string" &&
    detail.length > 0 &&
    detail.length <= 160 &&
    !/[{}[\]=<>]|[A-Z]{2,}_[A-Z]/.test(detail)
  );
}

function sentence(text: string): string {
  const trimmed = text.trim();
  const capitalized = trimmed.charAt(0).toUpperCase() + trimmed.slice(1);
  return /[.!?]$/.test(capitalized) ? capitalized : `${capitalized}.`;
}

export function errorMessage(err: unknown, context: ErrorContext = "generic"): string {
  const fallback = FALLBACKS[context];
  if (!(err instanceof ApiError)) {
    if (err instanceof DOMException && err.name === "AbortError") return errorMessage(toTransportError(err), context);
    if (err instanceof TypeError) return errorMessage(toTransportError(err), context);
    return fallback;
  }
  if (err.code === "network") return "Can't reach Noto. Check your connection and try again.";
  if (err.code === "timeout") return "The server is taking too long to respond. It may be waking up, so try again in a moment.";

  const override = OVERRIDES[context]?.[err.status];
  if (override) return override;

  const fields = Object.values(err.fieldErrors);
  if (err.status === 422 && fields.length > 0) return fields.length === 1 ? fields[0] : "Some fields need your attention.";
  if (err.status === 401) return "Your session has expired. Please sign in again.";
  if (err.status === 403) return "You don't have access to this.";
  if (err.status === 404) return fallback;
  if (err.status === 429) return "Too many attempts. Wait a moment and try again.";
  if (err.status >= 500) return "Something went wrong on our side. Please try again.";
  if (isReadable(err.detail)) return sentence(err.detail);
  return fallback;
}

export function fieldErrors(err: unknown): Record<string, string> {
  return err instanceof ApiError ? err.fieldErrors : {};
}
