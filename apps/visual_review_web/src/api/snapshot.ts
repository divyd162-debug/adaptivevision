import type {
  RetrievalCandidateResponse,
  RetrievalSnapshotInput,
  SearchResponse,
} from "./types";

export const RETRIEVAL_SCHEMA_VERSION = "retrieval_v1";

export function buildRetrievalSnapshot(
  search: SearchResponse,
  candidate: RetrievalCandidateResponse,
): RetrievalSnapshotInput {
  return {
    generation_id: search.generation_id,
    query_asset_id: search.query_asset_id,
    candidate_asset_id: candidate.asset_id,
    retrieval_schema_version: RETRIEVAL_SCHEMA_VERSION,
    retrieval_reasons: [...candidate.retrieval_reasons],
    exact_raw_sha256_match: candidate.exact_raw_sha256_match,
    exact_raw_sha256_rank: candidate.exact_raw_sha256_rank,
    canonical_pixel_sha256_match: candidate.canonical_pixel_sha256_match,
    canonical_pixel_sha256_rank: candidate.canonical_pixel_sha256_rank,
    phash_distance: candidate.phash_distance,
    phash_rank: candidate.phash_rank,
    dhash_distance: candidate.dhash_distance,
    dhash_rank: candidate.dhash_rank,
    dinov2_cosine: candidate.dinov2_cosine,
    dinov2_rank: candidate.dinov2_rank,
    rank_fusion_version: search.rank_fusion_version,
    rrf_score: candidate.rrf_score,
    fusion_rank: candidate.fusion_rank,
  };
}

function storageKey(collectionId: string, queryId: string, candidateId: string): string {
  return `av_vr_snap:${collectionId}:${queryId}:${candidateId}`;
}

export function saveSnapshotToSession(
  collectionId: string,
  snapshot: RetrievalSnapshotInput,
): void {
  try {
    sessionStorage.setItem(
      storageKey(collectionId, snapshot.query_asset_id, snapshot.candidate_asset_id),
      JSON.stringify(snapshot),
    );
  } catch {
    // Session storage may be unavailable or full; navigation state still carries snapshot.
  }
}

export function loadSnapshotFromSession(
  collectionId: string,
  queryId: string,
  candidateId: string,
): RetrievalSnapshotInput | null {
  try {
    const raw = sessionStorage.getItem(storageKey(collectionId, queryId, candidateId));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as RetrievalSnapshotInput;
    if (
      parsed &&
      parsed.query_asset_id === queryId &&
      parsed.candidate_asset_id === candidateId &&
      typeof parsed.generation_id === "string"
    ) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}
