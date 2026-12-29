import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useParams, useSearchParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import { loadSnapshotFromSession } from "../api/snapshot";
import {
  assetContentUrl,
  deriveDisplayLabels,
  formatBytes,
  formatUtcTimestamp,
  shortHash,
  type AssetResponse,
  type PairReviewResponse,
  type RetrievalSnapshotInput,
  type ReviewEventResponse,
} from "../api/types";
import { OntologyForm, type OntologyFormValues } from "../components/OntologyForm";
import { ReviewRelationBadges } from "../components/StatusBadge";

interface CompareLocationState {
  retrievalSnapshot?: RetrievalSnapshotInput;
}

const ZOOM_PRESETS = [0.5, 1, 1.5, 2, 3] as const;

function makeIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `vr-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function ComparePage() {
  const { collectionId = "" } = useParams<{ collectionId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const location = useLocation();

  const [assets, setAssets] = useState<AssetResponse[]>([]);
  const [queryId, setQueryId] = useState(searchParams.get("query") ?? "");
  const [candidateId, setCandidateId] = useState(searchParams.get("candidate") ?? "");
  const [leftAsset, setLeftAsset] = useState<AssetResponse | null>(null);
  const [rightAsset, setRightAsset] = useState<AssetResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [syncZoom, setSyncZoom] = useState(true);
  const [leftZoom, setLeftZoom] = useState(1);
  const [rightZoom, setRightZoom] = useState(1);

  const [pairReview, setPairReview] = useState<PairReviewResponse | null>(null);
  const [correcting, setCorrecting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [lastCreatedEvent, setLastCreatedEvent] = useState<ReviewEventResponse | null>(
    null,
  );
  const attemptKeyRef = useRef<string>(makeIdempotencyKey());

  const snapshot = useMemo<RetrievalSnapshotInput | null>(() => {
    if (!queryId || !candidateId) return null;
    const stateSnap = (location.state as CompareLocationState | null)?.retrievalSnapshot;
    if (
      stateSnap &&
      stateSnap.query_asset_id === queryId &&
      stateSnap.candidate_asset_id === candidateId
    ) {
      return stateSnap;
    }
    return loadSnapshotFromSession(collectionId, queryId, candidateId);
  }, [candidateId, collectionId, location.state, queryId]);

  const loadAssets = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setLoadError(null);
      try {
        const list = await apiClient.listAssets(collectionId, 200, 0, signal);
        setAssets(list.items);
        if (!queryId && list.items[0]) {
          setQueryId(list.items[0].asset_id);
        }
        if (!candidateId && list.items[1]) {
          setCandidateId(list.items[1].asset_id);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setLoadError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load collection assets.",
        );
      } finally {
        setLoading(false);
      }
    },
    [candidateId, collectionId, queryId],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadAssets(controller.signal);
    return () => controller.abort();
  }, [loadAssets]);

  const loadPairDetails = useCallback(
    async (qId: string, cId: string, signal?: AbortSignal) => {
      if (!qId || !cId || qId === cId) {
        setLeftAsset(null);
        setRightAsset(null);
        setPairReview(null);
        return;
      }
      try {
        const [a, b, currentList] = await Promise.all([
          apiClient.getAsset(qId, signal),
          apiClient.getAsset(cId, signal),
          apiClient.listCurrentReviews(collectionId, 200, 0, signal),
        ]);
        setLeftAsset(a);
        setRightAsset(b);
        const [sortedA, sortedB] = qId < cId ? [qId, cId] : [cId, qId];
        const match = currentList.items.find(
          (ev) => ev.asset_id_a === sortedA && ev.asset_id_b === sortedB,
        );
        if (match) {
          const full = await apiClient.getPairReview(match.pair_key, signal);
          setPairReview(full);
        } else {
          setPairReview(null);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setLoadError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load pair comparison metadata.",
        );
      }
    },
    [collectionId],
  );

  useEffect(() => {
    const controller = new AbortController();
    setLastCreatedEvent(null);
    setCorrecting(false);
    setSubmitError(null);
    attemptKeyRef.current = makeIdempotencyKey();
    void loadPairDetails(queryId, candidateId, controller.signal);
    return () => controller.abort();
  }, [candidateId, loadPairDetails, queryId]);

  function updateZoom(side: "left" | "right", value: number) {
    if (syncZoom) {
      setLeftZoom(value);
      setRightZoom(value);
    } else if (side === "left") {
      setLeftZoom(value);
    } else {
      setRightZoom(value);
    }
  }

  function handleSelectPair(nextQuery: string, nextCandidate: string) {
    setQueryId(nextQuery);
    setCandidateId(nextCandidate);
    if (nextQuery && nextCandidate) {
      setSearchParams({ query: nextQuery, candidate: nextCandidate });
    }
  }

  async function handleSubmitReview(values: OntologyFormValues) {
    if (!queryId || !candidateId) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const supersedesId = correcting
        ? (pairReview?.current_event.event_id ?? null)
        : null;
      const created = await apiClient.submitReview({
        collection_id: collectionId,
        presented_query_asset_id: queryId,
        presented_candidate_asset_id: candidateId,
        physical_unit_relationship: values.physical_unit_relationship,
        product_model_relationship: values.product_model_relationship,
        visual_relationship: values.visual_relationship,
        assessment_quality: values.assessment_quality,
        evidence_codes: values.evidence_codes,
        evidence_note: values.evidence_note.trim() || null,
        rationale: values.rationale.trim() || null,
        reviewer_label: values.reviewer_label.trim() || null,
        retrieval_source: snapshot ? "retrieval" : "manual",
        retrieval_snapshot: snapshot,
        supersedes_event_id: supersedesId,
        idempotency_key: attemptKeyRef.current,
      });
      setLastCreatedEvent(created);
      setCorrecting(false);
      attemptKeyRef.current = makeIdempotencyKey();
      const updated = await apiClient.getPairReview(created.pair_key);
      setPairReview(updated);
    } catch (err) {
      setSubmitError(
        err instanceof ApiError
          ? `${err.code}: ${err.message}`
          : "Failed to record review event.",
      );
      if (err instanceof ApiError && err.code !== "INTERNAL_ERROR") {
        attemptKeyRef.current = makeIdempotencyKey();
      }
    } finally {
      setSubmitting(false);
    }
  }

  const sameAsset = Boolean(queryId && candidateId && queryId === candidateId);
  const currentEvent = pairReview?.current_event ?? null;
  const currentDerived = currentEvent ? deriveDisplayLabels(currentEvent) : null;

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/collections/${encodeURIComponent(collectionId)}`}>Collection</Link>
        <span aria-hidden="true">/</span>
        <span>Pairwise comparison &amp; review</span>
      </nav>

      <div className="page-header">
        <div>
          <h1>Pairwise comparison &amp; review</h1>
          <p>
            Inspect two images side-by-side and record an immutable{" "}
            <code>VR-ADR-018</code> human review assertion. Prior reviews are never
            overwritten or deleted.
          </p>
        </div>
        <div className="btn-row">
          <Link
            className="btn"
            to={`/collections/${encodeURIComponent(collectionId)}/search`}
          >
            Back to search
          </Link>
          <Link
            className="btn"
            to={`/collections/${encodeURIComponent(collectionId)}/history`}
          >
            Review history
          </Link>
        </div>
      </div>

      {loadError ? (
        <div className="banner banner-err" role="alert">
          <strong>Load error:</strong> {loadError}
        </div>
      ) : null}

      <div className="card">
        <div className="split-2">
          <div className="form-row">
            <label htmlFor="compare-left-select">Query / Left image</label>
            <select
              id="compare-left-select"
              value={queryId}
              onChange={(e) => handleSelectPair(e.target.value, candidateId)}
              disabled={loading}
            >
              <option value="">Select asset…</option>
              {assets.map((a) => (
                <option key={a.asset_id} value={a.asset_id}>
                  {a.original_filename} ({shortHash(a.asset_id, 8)})
                </option>
              ))}
            </select>
          </div>
          <div className="form-row">
            <label htmlFor="compare-right-select">Candidate / Right image</label>
            <select
              id="compare-right-select"
              value={candidateId}
              onChange={(e) => handleSelectPair(queryId, e.target.value)}
              disabled={loading}
            >
              <option value="">Select asset…</option>
              {assets.map((a) => (
                <option key={a.asset_id} value={a.asset_id}>
                  {a.original_filename} ({shortHash(a.asset_id, 8)})
                </option>
              ))}
            </select>
          </div>
        </div>
        {sameAsset ? (
          <div className="banner banner-err" role="alert" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
            Self-pair reviews are not allowed. Choose two distinct assets.
          </div>
        ) : null}
      </div>

      {!sameAsset && leftAsset && rightAsset ? (
        <>
          <div className="card">
            <div className="card-header">
              <h2>Side-by-side viewport</h2>
              <div className="btn-row">
                <label className="radio-option" style={{ margin: 0 }}>
                  <input
                    type="checkbox"
                    checked={syncZoom}
                    onChange={(e) => setSyncZoom(e.target.checked)}
                  />
                  <span>Sync zoom</span>
                </label>
                {ZOOM_PRESETS.map((z) => (
                  <button
                    key={z}
                    type="button"
                    className={`btn btn-sm ${leftZoom === z && rightZoom === z ? "btn-primary" : ""}`}
                    onClick={() => {
                      setLeftZoom(z);
                      setRightZoom(z);
                    }}
                  >
                    {z === 1 ? "Fit (100%)" : `${Math.round(z * 100)}%`}
                  </button>
                ))}
              </div>
            </div>

            <div className="compare-grid">
              {[
                { side: "left" as const, title: "Query / Left", asset: leftAsset, zoom: leftZoom },
                { side: "right" as const, title: "Candidate / Right", asset: rightAsset, zoom: rightZoom },
              ].map(({ side, title, asset, zoom }) => (
                <section className="compare-pane" key={side} aria-label={`${title} image pane`}>
                  <div className="compare-pane-header">
                    <div>
                      <strong>{title}:</strong>{" "}
                      <span className="mono">{asset.original_filename}</span>
                    </div>
                    <div className="btn-row">
                      <label htmlFor={`zoom-${side}`} className="form-hint">
                        Zoom {Math.round(zoom * 100)}%
                      </label>
                      <input
                        id={`zoom-${side}`}
                        type="range"
                        min={0.5}
                        max={3}
                        step={0.25}
                        value={zoom}
                        onChange={(e) => updateZoom(side, Number.parseFloat(e.target.value))}
                        style={{ width: "90px" }}
                      />
                    </div>
                  </div>
                  <div className="compare-viewport">
                    <img
                      src={assetContentUrl(asset.asset_id)}
                      alt={`${title}: ${asset.original_filename}`}
                      style={{
                        maxWidth: zoom <= 1 ? "100%" : "none",
                        maxHeight: zoom <= 1 ? "100%" : "none",
                        transform: zoom === 1 ? undefined : `scale(${zoom})`,
                      }}
                    />
                  </div>
                  <div className="compare-meta-grid">
                    <div>
                      <span className="form-hint">Asset ID: </span>
                      <span className="mono">{shortHash(asset.asset_id, 13)}</span>
                    </div>
                    <div>
                      <span className="form-hint">SHA-256: </span>
                      <span className="mono">{shortHash(asset.content_sha256, 14)}</span>
                    </div>
                    <div>
                      <span className="form-hint">Format / Size: </span>
                      <span className="mono">
                        {asset.detected_format} · {formatBytes(asset.file_size_bytes)}
                      </span>
                    </div>
                    <div>
                      <span className="form-hint">Dimensions: </span>
                      <span className="mono">
                        {asset.width}×{asset.height}
                        {asset.exif_orientation !== null
                          ? ` · EXIF orient ${asset.exif_orientation}`
                          : ""}
                      </span>
                    </div>
                  </div>
                </section>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h2>Retrieval evidence context</h2>
              <span className={`badge ${snapshot ? "badge-info" : "badge-neutral"}`}>
                Source: {snapshot ? "retrieval snapshot" : "manual pair selection"}
              </span>
            </div>
            {snapshot ? (
              <>
                <p className="form-hint" style={{ marginTop: 0 }}>
                  Captured from index generation{" "}
                  <span className="mono">{shortHash(snapshot.generation_id, 16)}</span>.
                  Retrieval channels explain why this pair was surfaced — never treat
                  them as identity verdicts.
                </p>
                <div className="channel-metrics">
                  <span className="metric-chip">
                    Exact raw SHA: {snapshot.exact_raw_sha256_match ? "MATCH" : "no"}
                  </span>
                  <span className="metric-chip">
                    Canonical pixel SHA:{" "}
                    {snapshot.canonical_pixel_sha256_match ? "MATCH" : "no"}
                  </span>
                  <span className="metric-chip">
                    pHash dist: {snapshot.phash_distance ?? "—"} (rank #
                    {snapshot.phash_rank ?? "—"})
                  </span>
                  <span className="metric-chip">
                    dHash dist: {snapshot.dhash_distance ?? "—"} (rank #
                    {snapshot.dhash_rank ?? "—"})
                  </span>
                  <span className="metric-chip">
                    DINOv2 cosine:{" "}
                    {snapshot.dinov2_cosine !== null
                      ? snapshot.dinov2_cosine.toFixed(4)
                      : "—"}{" "}
                    (rank #{snapshot.dinov2_rank ?? "—"})
                  </span>
                  {snapshot.fusion_rank !== null ? (
                    <span className="metric-chip">
                      RRF display rank #{snapshot.fusion_rank} (
                      {snapshot.rrf_score !== null ? snapshot.rrf_score.toFixed(5) : "—"})
                    </span>
                  ) : null}
                </div>
              </>
            ) : (
              <p className="form-hint" style={{ margin: 0 }}>
                Manual pair review — no retrieval snapshot attached. Launch comparisons
                from Retrieval Search to preserve raw channel scores and generation ID.
              </p>
            )}
          </div>

          {lastCreatedEvent ? (
            <div className="banner banner-ok" role="status">
              <strong>
                {lastCreatedEvent.replayed
                  ? "Idempotent replay returned existing event:"
                  : "Immutable review event recorded:"}
              </strong>{" "}
              <span className="mono">{lastCreatedEvent.event_id}</span>
              <div className="form-hint" style={{ color: "inherit", marginTop: "4px" }}>
                Pair key: <span className="mono">{lastCreatedEvent.pair_key}</span> ·
                Recorded at {formatUtcTimestamp(lastCreatedEvent.created_at)}.
              </div>
            </div>
          ) : null}

          {currentEvent && !correcting ? (
            <div className="card">
              <div className="card-header">
                <div className="btn-row">
                  <h2>Current review</h2>
                  <span className="badge badge-ok">CURRENT</span>
                </div>
                <div className="btn-row">
                  <Link
                    className="btn btn-sm"
                    to={`/collections/${encodeURIComponent(collectionId)}/pairs/${encodeURIComponent(currentEvent.pair_key)}`}
                  >
                    View full pair history ({pairReview?.history.length ?? 1})
                  </Link>
                  <button
                    className="btn btn-primary btn-sm"
                    type="button"
                    onClick={() => {
                      setCorrecting(true);
                      setSubmitError(null);
                      attemptKeyRef.current = makeIdempotencyKey();
                    }}
                  >
                    Record correction (supersedes current)
                  </button>
                </div>
              </div>
              <ReviewRelationBadges
                physicalUnit={currentEvent.physical_unit_relationship}
                productModel={currentEvent.product_model_relationship}
                visual={currentEvent.visual_relationship}
                quality={currentEvent.assessment_quality}
              />
              {currentDerived && currentDerived.badges.length > 0 ? (
                <div className="btn-row" style={{ marginTop: "8px" }}>
                  {currentDerived.badges.map((b) => (
                    <span className="badge badge-info" key={b}>
                      {b}
                    </span>
                  ))}
                </div>
              ) : null}
              <dl className="kv-list">
                <dt>Event ID</dt>
                <dd className="mono">{currentEvent.event_id}</dd>
                <dt>Recorded at</dt>
                <dd>{formatUtcTimestamp(currentEvent.created_at)}</dd>
                <dt>Evidence codes</dt>
                <dd>
                  {currentEvent.evidence_codes.length > 0
                    ? currentEvent.evidence_codes.join(", ")
                    : "None"}
                </dd>
                <dt>Evidence note</dt>
                <dd>{currentEvent.evidence_note || "—"}</dd>
                <dt>Rationale</dt>
                <dd>{currentEvent.rationale || "—"}</dd>
                <dt>Local reviewer label</dt>
                <dd>
                  {currentEvent.reviewer_label
                    ? `${currentEvent.reviewer_label} (unverified local tag)`
                    : "—"}
                </dd>
              </dl>
              <p className="form-hint" style={{ margin: 0 }}>
                Human review assertions are auditable judgments — never edit-in-place or
                deletable, and not automatically verified ground truth.
              </p>
            </div>
          ) : (
            <div className="card">
              <div className="card-header">
                <h2>
                  {correcting
                    ? "Record superseding correction"
                    : "Record human review assertion (VR-ADR-018)"}
                </h2>
              </div>
              <OntologyForm
                initialSupersedeEventId={
                  correcting ? (currentEvent?.event_id ?? null) : null
                }
                submitting={submitting}
                serverError={submitError}
                onSubmitConfirmed={handleSubmitReview}
                onCancel={correcting ? () => setCorrecting(false) : undefined}
              />
            </div>
          )}

          {pairReview && pairReview.history.length > 0 ? (
            <div className="card">
              <div className="card-header">
                <h2>Pair history ({pairReview.history.length} event(s))</h2>
              </div>
              <div className="data-table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>State</th>
                      <th>Event ID</th>
                      <th>Dimensions</th>
                      <th>Rationale</th>
                      <th>Supersedes</th>
                      <th>Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pairReview.history.map((ev) => {
                      const isCurrent = ev.event_id === pairReview.current_event.event_id;
                      return (
                        <tr
                          key={ev.event_id}
                          className={isCurrent ? undefined : "row-superseded"}
                        >
                          <td>
                            <span
                              className={`badge ${isCurrent ? "badge-ok" : "badge-neutral"}`}
                            >
                              {isCurrent ? "CURRENT" : "SUPERSEDED"}
                            </span>
                          </td>
                          <td className="mono">{shortHash(ev.event_id, 13)}</td>
                          <td>
                            <ReviewRelationBadges
                              physicalUnit={ev.physical_unit_relationship}
                              productModel={ev.product_model_relationship}
                              visual={ev.visual_relationship}
                              quality={ev.assessment_quality}
                            />
                          </td>
                          <td>{ev.rationale || "—"}</td>
                          <td className="mono">
                            {ev.supersedes_event_id
                              ? shortHash(ev.supersedes_event_id, 13)
                              : "—"}
                          </td>
                          <td>{formatUtcTimestamp(ev.created_at)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
