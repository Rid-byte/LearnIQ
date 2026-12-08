/**
 * Single place the frontend talks to the LearnIQ API.
 * Pages should call these functions instead of using fetch() directly.
 *
 * NEXT_PUBLIC_API_URL is public (it is baked into the browser bundle).
 * It must be the API origin plus /api, never a secret.
 */

export type HealthResponse = {
  status: string;
  database: string;
};

type ErrorBody = {
  detail?: string;
};

function getApiBaseUrl(): string {
  const url = process.env.NEXT_PUBLIC_API_URL;
  if (!url) {
    throw new Error(
      "NEXT_PUBLIC_API_URL is not set. Copy frontend/.env.local.example to frontend/.env.local.",
    );
  }
  return url.replace(/\/$/, "");
}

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
