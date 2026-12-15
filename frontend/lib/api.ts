/**
 * Single place the frontend talks to the LearnIQ API.
 * Pages should call these functions instead of using fetch() directly.
 *
 * NEXT_PUBLIC_API_URL is public (it is baked into the browser bundle).
 * It must be the API origin plus /api, never a secret.
 */

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export type HealthResponse = {
  status: string;
  database: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
};

export type UserResponse = {
  id: number;
  name: string;
  email: string;
  role: string;
  has_completed_assessment: boolean;
};

type ErrorBody = {
  detail?: string;
};

// ---------------------------------------------------------------------------
// Internal helpers
// ---------------------------------------------------------------------------

function getApiBaseUrl(): string {
  const url = process.env.NEXT_PUBLIC_API_URL;
  if (!url) {
    throw new Error(
      "NEXT_PUBLIC_API_URL is not set. Copy frontend/.env.local.example to frontend/.env.local.",
    );
  }
  return url.replace(/\/$/, "");
}

/** Pull the human-readable error message out of an API error response. */
async function extractErrorMessage(
  response: Response,
  fallback: string,
): Promise<string> {
  const body = (await response.json().catch(() => ({}))) as ErrorBody;
  return body.detail ?? fallback;
}

// ---------------------------------------------------------------------------
// Token storage (localStorage)
// ---------------------------------------------------------------------------

const TOKEN_KEY = "learniq_token";

/** Save the JWT to localStorage after a successful login or signup. */
export function saveToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

/** Read the stored JWT, or null if none exists. */
export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

/** Remove the token (call this on logout). */
export function removeToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

// ---------------------------------------------------------------------------
// Auth API calls
// ---------------------------------------------------------------------------

export async function signup(
  name: string,
  email: string,
  password: string,
): Promise<TokenResponse> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password }),
  });

  if (!response.ok) {
    const message = await extractErrorMessage(response, "Signup failed.");
    throw new Error(message);
  }

  return (await response.json()) as TokenResponse;
}

export async function login(
  email: string,
  password: string,
): Promise<TokenResponse> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  if (!response.ok) {
    const message = await extractErrorMessage(response, "Login failed.");
    throw new Error(message);
  }

  return (await response.json()) as TokenResponse;
}

export async function getMe(token: string): Promise<UserResponse> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });

  if (response.status === 401) {
    // Signal to callers that the token is gone or expired.
    throw new Error("UNAUTHORIZED");
  }

  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to load profile.");
    throw new Error(message);
  }

  return (await response.json()) as UserResponse;
}

// ---------------------------------------------------------------------------
// Content types
// ---------------------------------------------------------------------------

export type SegmentOut = {
  id: number;
  title: string;
  youtube_id: string;
  start_sec: number;
  end_sec: number | null;
  order_index: number;
};

export type ConceptListItem = {
  id: number;
  name: string;
  slug: string;
  order_index: number;
  description: string | null;
  prerequisite_ids: number[];
  is_locked: boolean;
};

export type ConceptDetail = {
  id: number;
  name: string;
  slug: string;
  order_index: number;
  description: string | null;
  prerequisite_ids: number[];
  segments: SegmentOut[];
  question_count: number;
  is_locked: boolean;
};

// ---------------------------------------------------------------------------
// Quiz + mastery types
// ---------------------------------------------------------------------------

export type QuizQuestionOut = {
  id: number;
  question_text: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  difficulty: string;
};

export type AnswerSubmit = {
  question_id: number;
  selected_option: string; // "a" | "b" | "c" | "d"
};

export type AnswerResult = {
  question_id: number;
  question_text: string;
  selected_option: string;
  correct_option: string;
  is_correct: boolean;
  explanation: string | null;
};

export type MasteryOut = {
  concept_id: number;
  score: number;
  status: string; // "weak" | "average" | "strong"
};

export type QuizResult = {
  score: number;
  total: number;
  answers: AnswerResult[];
  mastery_before: MasteryOut | null;
  mastery_after: MasteryOut;
};

export type ConceptMasteryItem = {
  concept_id: number;
  concept_slug: string;
  concept_name: string;
  score: number | null;
  status: string | null; // "weak" | "average" | "strong" | null
  is_locked: boolean;
};

// ---------------------------------------------------------------------------
// Content API calls
// ---------------------------------------------------------------------------

export async function getConcepts(token: string): Promise<ConceptListItem[]> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/concepts`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });

  if (response.status === 401) throw new Error("UNAUTHORIZED");

  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to load concepts.");
    throw new Error(message);
  }

  return (await response.json()) as ConceptListItem[];
}

export async function getConceptBySlug(
  slug: string,
  token: string,
): Promise<ConceptDetail> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/concepts/${encodeURIComponent(slug)}`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });

  if (response.status === 401) throw new Error("UNAUTHORIZED");

  if (response.status === 404) throw new Error("NOT_FOUND");

  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to load concept.");
    throw new Error(message);
  }

  return (await response.json()) as ConceptDetail;
}

// ---------------------------------------------------------------------------
// Quiz + mastery API calls
// ---------------------------------------------------------------------------

export async function getConceptQuiz(
  slug: string,
  token: string,
): Promise<QuizQuestionOut[]> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(
    `${baseUrl}/concepts/${encodeURIComponent(slug)}/quiz`,
    { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" },
  );
  if (response.status === 401) throw new Error("UNAUTHORIZED");
  if (response.status === 403) {
    const message = await extractErrorMessage(response, "This concept is locked.");
    throw new Error(`LOCKED:${message}`);
  }
  if (response.status === 404) throw new Error("NOT_FOUND");
  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to load quiz.");
    throw new Error(message);
  }
  return (await response.json()) as QuizQuestionOut[];
}

export async function submitQuiz(
  slug: string,
  answers: AnswerSubmit[],
  token: string,
): Promise<QuizResult> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(
    `${baseUrl}/concepts/${encodeURIComponent(slug)}/quiz/submit`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ answers }),
    },
  );
  if (response.status === 401) throw new Error("UNAUTHORIZED");
  if (response.status === 403) {
    const message = await extractErrorMessage(response, "This concept is locked.");
    throw new Error(`LOCKED:${message}`);
  }
  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to submit quiz.");
    throw new Error(message);
  }
  return (await response.json()) as QuizResult;
}

export async function getMastery(token: string): Promise<ConceptMasteryItem[]> {
  const baseUrl = getApiBaseUrl();
  const response = await fetch(`${baseUrl}/mastery`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (response.status === 401) throw new Error("UNAUTHORIZED");
  if (!response.ok) {
    const message = await extractErrorMessage(response, "Failed to load mastery.");
    throw new Error(message);
  }
  return (await response.json()) as ConceptMasteryItem[];
}

// ---------------------------------------------------------------------------
// Health (unchanged from Phase 1)
// ---------------------------------------------------------------------------

export async function getHealth(): Promise<HealthResponse> {
  const baseUrl = getApiBaseUrl();
  let response: Response;

  try {
    response = await fetch(`${baseUrl}/health`, { cache: "no-store" });
  } catch {
    throw new Error(
      `Could not reach the API at ${baseUrl}/health. Start the backend and try again.`,
    );
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as ErrorBody;
    throw new Error(body.detail ?? "API health check failed.");
  }

  return (await response.json()) as HealthResponse;
}
