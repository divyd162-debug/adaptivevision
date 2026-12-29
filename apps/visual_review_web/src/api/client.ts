import type {
  ApiErrorEnvelope,
  AssetListResponse,
  AssetResponse,
  AuditExportResult,
  CollectionListResponse,
  CollectionResponse,
  CreateCollectionRequest,
  CreateReviewRequest,
  HealthResponse,
  IndexStatusResponse,
  PairReviewResponse,
  ReviewEventResponse,
  ReviewListResponse,
  SearchRequest,
  SearchResponse,
} from "./types";

const API_BASE = "/api/v1";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function isErrorEnvelope(value: unknown): value is ApiErrorEnvelope {
  if (typeof value !== "object" || value === null || !("error" in value)) {
    return false;
  }
  const inner = (value as { error: unknown }).error;
  return (
    typeof inner === "object" &&
    inner !== null &&
    "code" in inner &&
    typeof (inner as { code: unknown }).code === "string" &&
    "message" in inner &&
    typeof (inner as { message: unknown }).message === "string"
  );
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  try {
    const body: unknown = await response.json();
    if (isErrorEnvelope(body)) {
      return new ApiError(response.status, body.error.code, body.error.message);
    }
  } catch {
    // Non-JSON error body; fall through to generic sanitized error.
  }
  return new ApiError(
    response.status,
    `HTTP_${response.status}`,
    `Request failed with status ${response.status}`,
  );
}

async function requestJson<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...(init?.body && !(init.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return (await response.json()) as T;
}

export const apiClient = {
  getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/healthz", { signal });
  },

  listCollections(
    limit = 50,
    offset = 0,
    signal?: AbortSignal,
  ): Promise<CollectionListResponse> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return requestJson<CollectionListResponse>(`/collections?${qs.toString()}`, {
      signal,
    });
  },

  createCollection(
    payload: CreateCollectionRequest,
    signal?: AbortSignal,
  ): Promise<CollectionResponse> {
    return requestJson<CollectionResponse>("/collections", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  },

  getCollection(
    collectionId: string,
    signal?: AbortSignal,
  ): Promise<CollectionResponse> {
    return requestJson<CollectionResponse>(
      `/collections/${encodeURIComponent(collectionId)}`,
      { signal },
    );
  },

  listAssets(
    collectionId: string,
    limit = 50,
    offset = 0,
    signal?: AbortSignal,
  ): Promise<AssetListResponse> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return requestJson<AssetListResponse>(
      `/collections/${encodeURIComponent(collectionId)}/assets?${qs.toString()}`,
      { signal },
    );
  },

  getAsset(assetId: string, signal?: AbortSignal): Promise<AssetResponse> {
    return requestJson<AssetResponse>(`/assets/${encodeURIComponent(assetId)}`, {
      signal,
    });
  },

  uploadAsset(
    collectionId: string,
    file: File,
    signal?: AbortSignal,
  ): Promise<AssetResponse> {
    // Only file bytes + browser filename metadata are sent; never any filesystem path.
    const formData = new FormData();
    formData.append("file", file, file.name);
    return requestJson<AssetResponse>(
      `/collections/${encodeURIComponent(collectionId)}/assets`,
      {
        method: "POST",
        body: formData,
        signal,
      },
    );
  },

  getIndexStatus(
    collectionId: string,
    signal?: AbortSignal,
  ): Promise<IndexStatusResponse> {
    return requestJson<IndexStatusResponse>(
      `/collections/${encodeURIComponent(collectionId)}/index`,
      { signal },
    );
  },

  searchCollection(
    collectionId: string,
    payload: SearchRequest,
    signal?: AbortSignal,
  ): Promise<SearchResponse> {
    return requestJson<SearchResponse>(
      `/collections/${encodeURIComponent(collectionId)}/search`,
      {
        method: "POST",
        body: JSON.stringify(payload),
        signal,
      },
    );
  },

  submitReview(
    payload: CreateReviewRequest,
    signal?: AbortSignal,
  ): Promise<ReviewEventResponse> {
    return requestJson<ReviewEventResponse>("/reviews", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  },

  getPairReview(
    pairKey: string,
    signal?: AbortSignal,
  ): Promise<PairReviewResponse> {
    return requestJson<PairReviewResponse>(
      `/reviews/pairs/${encodeURIComponent(pairKey)}`,
      { signal },
    );
  },

  async lookupPairReview(
    collectionId: string,
    assetId1: string,
    assetId2: string,
    signal?: AbortSignal,
  ): Promise<PairReviewResponse | null> {
    const qs = new URLSearchParams({
      asset_id_1: assetId1,
      asset_id_2: assetId2,
    });
    try {
      return await requestJson<PairReviewResponse>(
        `/collections/${encodeURIComponent(collectionId)}/reviews/lookup?${qs.toString()}`,
        { signal },
      );
    } catch (err) {
      if (err instanceof ApiError && err.status === 404 && err.code === "REVIEW_NOT_FOUND") {
        return null;
      }
      throw err;
    }
  },

  listCurrentReviews(
    collectionId: string,
    limit = 50,
    offset = 0,
    signal?: AbortSignal,
  ): Promise<ReviewListResponse> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return requestJson<ReviewListResponse>(
      `/collections/${encodeURIComponent(collectionId)}/reviews?${qs.toString()}`,
      { signal },
    );
  },

  listReviewEvents(
    collectionId: string,
    limit = 50,
    offset = 0,
    signal?: AbortSignal,
  ): Promise<ReviewListResponse> {
    const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return requestJson<ReviewListResponse>(
      `/collections/${encodeURIComponent(collectionId)}/review-events?${qs.toString()}`,
      { signal },
    );
  },

  async exportCollectionReviews(
    collectionId: string,
    signal?: AbortSignal,
  ): Promise<AuditExportResult> {
    const response = await fetch(
      `${API_BASE}/collections/${encodeURIComponent(collectionId)}/reviews/export`,
      {
        method: "GET",
        credentials: "same-origin",
        headers: { Accept: "application/x-ndjson" },
        signal,
      },
    );
    if (!response.ok) {
      throw await parseErrorResponse(response);
    }
    const jsonlText = await response.text();
    const contentSha256 = response.headers.get("X-Export-Content-Sha256") ?? "";
    const countRaw = response.headers.get("X-Export-Record-Count") ?? "0";
    const recordCount = Number.parseInt(countRaw, 10);
    const disposition = response.headers.get("Content-Disposition") ?? "";
    const filenameMatch = /filename="([^"]+)"/.exec(disposition);
    const filename =
      filenameMatch?.[1] ?? `review-audit-${collectionId.slice(0, 8)}.jsonl`;
    return {
      jsonlText,
      filename,
      contentSha256,
      recordCount: Number.isNaN(recordCount) ? 0 : recordCount,
    };
  },
};
