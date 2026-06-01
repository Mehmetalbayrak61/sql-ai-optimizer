import type {
  AnalyzeQueryRequest,
  AnalyzeQueryResponse,
  ConnectionSettings,
  ConnectionTestResponse,
  ExecuteQueryRequest,
  ExecuteQueryResponse,
  ExecutionPlanAnalysis,
  QueryHistoryItem,
  QueryHistoryListItem,
} from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
const QUERY_TIMEOUT_MS = 30_000;
const EXECUTION_PLAN_TIMEOUT_MS = 15_000;
const HISTORY_TIMEOUT_MS = 3_000;

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function analyzeQuery(payload: AnalyzeQueryRequest): Promise<AnalyzeQueryResponse> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), QUERY_TIMEOUT_MS);

  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/queries/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      let message = "The analysis request failed.";
      try {
        const errorBody = (await response.json()) as { detail?: string | Array<{ msg?: string }> };
        if (typeof errorBody.detail === "string") {
          message = errorBody.detail;
        } else if (Array.isArray(errorBody.detail) && errorBody.detail[0]?.msg) {
          message = errorBody.detail[0].msg;
        }
      } catch {
        message = response.statusText || message;
      }

      throw new ApiError(message, response.status);
    }

    return response.json() as Promise<AnalyzeQueryResponse>;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("SQL analysis timed out after 30 seconds.", 408);
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function analyzeExecutionPlan(file: File): Promise<ExecutionPlanAnalysis> {
  const formData = new FormData();
  formData.append("file", file);
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), EXECUTION_PLAN_TIMEOUT_MS);

  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/execution-plans/analyze`, {
      method: "POST",
      body: formData,
      signal: controller.signal,
    });

    if (!response.ok) {
      let message = "The execution plan could not be analyzed.";
      try {
        const errorBody = (await response.json()) as { detail?: string };
        if (typeof errorBody.detail === "string") {
          message = errorBody.detail;
        }
      } catch {
        message = response.statusText || message;
      }

      throw new ApiError(message, response.status);
    }

    return response.json() as Promise<ExecutionPlanAnalysis>;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("Execution plan analysis timed out after 15 seconds.", 408);
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function getHistory(): Promise<QueryHistoryListItem[]> {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/v1/history`, undefined, HISTORY_TIMEOUT_MS);
  if (!response.ok) {
    throw new ApiError("Unable to load query history.", response.status);
  }
  return response.json() as Promise<QueryHistoryListItem[]>;
}

export async function getHistoryItem(id: number): Promise<QueryHistoryItem> {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/v1/history/${id}`, undefined, HISTORY_TIMEOUT_MS);
  if (!response.ok) {
    throw new ApiError("Unable to reopen this analysis.", response.status);
  }
  return response.json() as Promise<QueryHistoryItem>;
}

export async function deleteHistoryItem(id: number): Promise<void> {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/v1/history/${id}`, { method: "DELETE" }, HISTORY_TIMEOUT_MS);
  if (!response.ok) {
    throw new ApiError("Unable to delete this history item.", response.status);
  }
}

export async function testConnection(settings: ConnectionSettings): Promise<ConnectionTestResponse> {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/v1/connections/test`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  }, 15_000);
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(body.detail || "Bağlantı testi başarısız.", response.status);
  }
  return response.json() as Promise<ConnectionTestResponse>;
}

export async function executeQuery(request: ExecuteQueryRequest): Promise<ExecuteQueryResponse> {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/v1/connections/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  }, 30_000);
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(body.detail || "Sorgu çalıştırma başarısız.", response.status);
  }
  return response.json() as Promise<ExecuteQueryResponse>;
}

async function fetchWithTimeout(url: string, init: RequestInit | undefined, timeoutMs: number): Promise<Response> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, {
      ...init,
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("Request timed out.", 408);
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}
