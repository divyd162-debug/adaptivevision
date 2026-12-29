export type PhysicalUnitRelationship = "same" | "different" | "unknown";
export type ProductModelRelationship = "same" | "different" | "unknown";
export type VisualRelationship = "similar" | "not_similar" | "unknown";
export type AssessmentQuality = "sufficient" | "insufficient_image_quality";
export type RetrievalSource = "retrieval" | "manual";

export const EVIDENCE_CODES = [
  "distinct_serial_or_identifier",
  "distinct_physical_markings",
  "unique_damage_or_wear",
  "viewpoint_consistency",
  "manufacturing_detail",
  "packaging_or_label_evidence",
  "insufficient_reference_evidence",
  "other",
] as const;

export type EvidenceCode = (typeof EVIDENCE_CODES)[number];

export const EVIDENCE_CODE_LABELS: Record<EvidenceCode, string> = {
  distinct_serial_or_identifier: "Distinct serial or identifier",
  distinct_physical_markings: "Distinct physical markings",
  unique_damage_or_wear: "Unique damage or wear",
  viewpoint_consistency: "Viewpoint consistency",
  manufacturing_detail: "Manufacturing detail",
  packaging_or_label_evidence: "Packaging or label evidence",
  insufficient_reference_evidence: "Insufficient reference evidence",
  other: "Other (explain in note/rationale)",
};

export const UPLOAD_LIMITS = {
  maxFileBytes: 25 * 1024 * 1024,
  maxWidth: 10_000,
  maxHeight: 10_000,
  maxPixels: 25_000_000,
  allowedExtensions: [".jpg", ".jpeg", ".png", ".webp"] as const,
  allowedMimeHints: ["image/jpeg", "image/png", "image/webp"] as const,
} as const;

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
  };
}

export interface HealthResponse {
  status: string;
  schema_version: string;
  config_schema_version: string;
  bind_host: string;
  bind_port: number;
}

export interface CreateCollectionRequest {
  name: string;
  description?: string | null;
}

export interface CollectionResponse {
  collection_id: string;
  name: string;
  description: string | null;
  schema_version: string;
  created_at: string;
}

export interface CollectionListResponse {
  items: CollectionResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface AssetResponse {
  asset_id: string;
  collection_id: string;
  content_sha256: string;
  original_filename: string;
  detected_format: string;
  width: number;
  height: number;
  file_size_bytes: number;
  exif_orientation: number | null;
  exact_duplicate_candidate: boolean;
  exact_duplicate_candidate_count: number;
  created_at: string;
}

export interface AssetListResponse {
  items: AssetResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface IndexStatusResponse {
  collection_id: string;
  status: "ready" | "missing" | "stale" | string;
  generation_id: string | null;
  manifest_sha256: string | null;
  asset_count: number | null;
  current_asset_count: number;
  vector_dim: number | null;
  vector_dtype: string | null;
  canonical_pixel_hash_version: string | null;
  alpha_composite_policy: string | null;
  icc_color_policy: string | null;
  phash_version: string | null;
  dhash_version: string | null;
  dinov2_model_revision: string | null;
  dinov2_checkpoint_sha256: string | null;
  rank_fusion_version: string | null;
  created_at: string | null;
  activated_at: string | null;
}

export interface SearchRequest {
  query_asset_id: string;
  top_k_per_channel: number;
  top_k_final: number;
  block_size?: number;
  include_fusion: boolean;
}

export interface RetrievalCandidateResponse {
  asset_id: string;
  retrieval_reasons: string[];
  exact_raw_sha256_match: boolean;
  exact_raw_sha256_rank: number | null;
  canonical_pixel_sha256_match: boolean;
  canonical_pixel_sha256_rank: number | null;
  phash_distance: number | null;
  phash_rank: number | null;
  dhash_distance: number | null;
  dhash_rank: number | null;
  dinov2_cosine: number | null;
  dinov2_rank: number | null;
  rrf_score: number | null;
  fusion_rank: number | null;
}

export interface SearchResponse {
  collection_id: string;
  query_asset_id: string;
  generation_id: string;
  rank_fusion_version: string | null;
  score_disclosure: string;
  candidates: RetrievalCandidateResponse[];
}

export interface RetrievalSnapshotInput {
  generation_id: string;
  query_asset_id: string;
  candidate_asset_id: string;
  retrieval_schema_version: string;
  retrieval_reasons: string[];
  exact_raw_sha256_match: boolean;
  exact_raw_sha256_rank: number | null;
  canonical_pixel_sha256_match: boolean;
  canonical_pixel_sha256_rank: number | null;
  phash_distance: number | null;
  phash_rank: number | null;
  dhash_distance: number | null;
  dhash_rank: number | null;
  dinov2_cosine: number | null;
  dinov2_rank: number | null;
  rank_fusion_version: string | null;
  rrf_score: number | null;
  fusion_rank: number | null;
}

export interface CreateReviewRequest {
  collection_id: string;
  presented_query_asset_id: string;
  presented_candidate_asset_id: string;
  physical_unit_relationship: PhysicalUnitRelationship;
  product_model_relationship: ProductModelRelationship;
  visual_relationship: VisualRelationship;
  assessment_quality: AssessmentQuality;
  evidence_codes: string[];
  evidence_note: string | null;
  rationale: string | null;
  reviewer_label: string | null;
  retrieval_source: RetrievalSource;
  retrieval_snapshot: RetrievalSnapshotInput | null;
  supersedes_event_id: string | null;
  idempotency_key: string | null;
}

export interface ReviewEventResponse {
  event_id: string;
  collection_id: string;
  pair_key: string;
  asset_id_a: string;
  asset_id_b: string;
  presented_query_asset_id: string;
  presented_candidate_asset_id: string;
  index_generation_id: string | null;
  retrieval_source: RetrievalSource | string;
  retrieval_snapshot: Record<string, unknown> | null;
  physical_unit_relationship: PhysicalUnitRelationship | string;
  product_model_relationship: ProductModelRelationship | string;
  visual_relationship: VisualRelationship | string;
  assessment_quality: AssessmentQuality | string;
  evidence_codes: string[];
  evidence_note: string | null;
  rationale: string | null;
  reviewer_label: string | null;
  supersedes_event_id: string | null;
  schema_version: string;
  created_at: string;
  replayed: boolean;
  is_current?: boolean | null;
}

export interface PairReviewResponse {
  pair_key: string;
  collection_id: string;
  asset_id_a: string;
  asset_id_b: string;
  current_event: ReviewEventResponse;
  history: ReviewEventResponse[];
}

export interface ReviewListResponse {
  items: ReviewEventResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface AuditExportResult {
  jsonlText: string;
  filename: string;
  contentSha256: string;
  recordCount: number;
}

export interface DerivedReviewLabels {
  badges: string[];
}

export function deriveDisplayLabels(dims: {
  physical_unit_relationship: string;
  product_model_relationship: string;
  visual_relationship: string;
  assessment_quality: string;
}): DerivedReviewLabels {
  const badges: string[] = [];
  if (dims.assessment_quality === "insufficient_image_quality") {
    badges.push("Insufficient image quality — indeterminate");
    return { badges };
  }
  if (
    dims.physical_unit_relationship === "different" &&
    dims.product_model_relationship === "same"
  ) {
    badges.push("Same product model, different physical units");
  }
  if (
    dims.visual_relationship === "similar" &&
    dims.physical_unit_relationship === "unknown" &&
    dims.product_model_relationship === "unknown"
  ) {
    badges.push("Visually similar only");
  }
  return { badges };
}

export function assetContentUrl(assetId: string): string {
  return `/api/v1/assets/${encodeURIComponent(assetId)}/content`;
}

export function shortHash(value: string | null | undefined, length = 12): string {
  if (!value) {
    return "—";
  }
  return value.length <= length ? value : `${value.slice(0, length)}…`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toISOString().replace("T", " ").replace(/\.\d+Z$/, " UTC");
}
