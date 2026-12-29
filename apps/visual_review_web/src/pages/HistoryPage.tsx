import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import {
  deriveDisplayLabels,
  formatUtcTimestamp,
  shortHash,
  type PairReviewResponse,
  type ReviewEventResponse,
} from "../api/types";
import { ReviewRelationBadges } from "../components/StatusBadge";

const PAGE_SIZE = 25;

export function HistoryPage() {
  const { collectionId = "", pairKey } = useParams<{
    collectionId: string;
    pairKey?: string;
  }>();

  const [tab, setTab] = useState<"current" | "events">("current");
  const [currentItems, setCurrentItems] = useState<ReviewEventResponse[]>([]);
  const [currentIds, setCurrentIds] = useState<Set<string>>(new Set());
  const [currentTotal, setCurrentTotal] = useState(0);
  const [currentOffset, setCurrentOffset] = useState(0);

  const [eventItems, setEventItems] = useState<ReviewEventResponse[]>([]);
  const [eventTotal, setEventTotal] = useState(0);
  const [eventOffset, setEventOffset] = useState(0);

  const [pairDetail, setPairDetail] = useState<PairReviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPair = useCallback(
    async (key: string, signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const detail = await apiClient.getPairReview(key, signal);
        setPairDetail(detail);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load pair review history.",
        );
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  const loadCollectionHistory = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const [cur, evs, curIndex] = await Promise.all([
          apiClient.listCurrentReviews(collectionId, PAGE_SIZE, currentOffset, signal),
          apiClient.listReviewEvents(collectionId, PAGE_SIZE, eventOffset, signal),
          apiClient.listCurrentReviews(collectionId, 200, 0, signal),
        ]);
        setCurrentItems(cur.items);
        setCurrentTotal(cur.total);
        setCurrentIds(new Set(curIndex.items.map((e) => e.event_id)));
        setEventItems(evs.items);
        setEventTotal(evs.total);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load collection review history.",
        );
      } finally {
        setLoading(false);
      }
    },
    [collectionId, currentOffset, eventOffset],
  );

  useEffect(() => {
    const controller = new AbortController();
    if (pairKey) {
      void loadPair(pairKey, controller.signal);
    } else {
      void loadCollectionHistory(controller.signal);
    }
    return () => controller.abort();
  }, [loadCollectionHistory, loadPair, pairKey]);

  const encodedId = encodeURIComponent(collectionId);

  if (pairKey) {
    return (
      <div>
        <nav className="breadcrumb" aria-label="Breadcrumb">
          <Link to="/">Collections</Link>
          <span aria-hidden="true">/</span>
          <Link to={`/collections/${encodedId}`}>Collection</Link>
          <span aria-hidden="true">/</span>
          <Link to={`/collections/${encodedId}/history`}>History</Link>
          <span aria-hidden="true">/</span>
          <span className="mono">{shortHash(pairKey, 12)}</span>
        </nav>

        <div className="page-header">
          <div>
            <h1>Pair review history</h1>
            <p className="mono">pair_key: {pairKey}</p>
          </div>
          {pairDetail ? (
            <Link
              className="btn btn-primary"
              to={`/collections/${encodedId}/compare?query=${encodeURIComponent(pairDetail.current_event.presented_query_asset_id)}&candidate=${encodeURIComponent(pairDetail.current_event.presented_candidate_asset_id)}`}
            >
              Open in Compare / Record correction
            </Link>
          ) : null}
        </div>

        {error ? (
          <div className="banner banner-err" role="alert">
            <strong>Error:</strong> {error}
          </div>
        ) : null}

        {loading ? (
          <p className="form-hint">Loading immutable pair history…</p>
        ) : pairDetail ? (
          <div className="card">
            <div className="card-header">
              <h2>Supersession timeline ({pairDetail.history.length} event(s))</h2>
              <span className="mono form-hint">
                Assets: {shortHash(pairDetail.asset_id_a, 8)} ↔{" "}
                {shortHash(pairDetail.asset_id_b, 8)}
              </span>
            </div>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>State</th>
                    <th>Event ID</th>
                    <th>Dimensions &amp; derived</th>
                    <th>Evidence &amp; rationale</th>
                    <th>Source / gen</th>
                    <th>Reviewer &amp; chain</th>
                  </tr>
                </thead>
                <tbody>
                  {pairDetail.history.map((ev) => {
                    const isCurrent = ev.event_id === pairDetail.current_event.event_id;
                    const derived = deriveDisplayLabels(ev);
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
                          <div className="form-hint" style={{ marginTop: "4px" }}>
                            {formatUtcTimestamp(ev.created_at)}
                          </div>
                        </td>
                        <td className="mono">{ev.event_id}</td>
                        <td>
                          <ReviewRelationBadges
                            physicalUnit={ev.physical_unit_relationship}
                            productModel={ev.product_model_relationship}
                            visual={ev.visual_relationship}
                            quality={ev.assessment_quality}
                          />
                          {derived.badges.length > 0 ? (
                            <div className="btn-row" style={{ marginTop: "4px" }}>
                              {derived.badges.map((b) => (
                                <span className="badge badge-info" key={b}>
                                  {b}
                                </span>
                              ))}
                            </div>
                          ) : null}
                        </td>
                        <td>
                          <div>
                            <strong>Evidence:</strong>{" "}
                            {ev.evidence_codes.length > 0
                              ? ev.evidence_codes.join(", ")
                              : "None"}
                          </div>
                          {ev.evidence_note ? (
                            <div className="form-hint">Note: {ev.evidence_note}</div>
                          ) : null}
                          <div style={{ marginTop: "4px" }}>
                            <strong>Rationale:</strong> {ev.rationale || "—"}
                          </div>
                        </td>
                        <td className="mono">
                          <div>{ev.retrieval_source}</div>
                          {ev.index_generation_id ? (
                            <div className="form-hint">
                              gen {shortHash(ev.index_generation_id, 12)}
                            </div>
                          ) : null}
                        </td>
                        <td className="mono">
                          <div>{ev.reviewer_label || "—"}</div>
                          <div className="form-hint">
                            supersedes:{" "}
                            {ev.supersedes_event_id
                              ? shortHash(ev.supersedes_event_id, 12)
                              : "none"}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  const activeRows = tab === "current" ? currentItems : eventItems;
  const activeTotal = tab === "current" ? currentTotal : eventTotal;
  const activeOffset = tab === "current" ? currentOffset : eventOffset;
  const setActiveOffset = tab === "current" ? setCurrentOffset : setEventOffset;
  const currentLookupComplete = currentTotal <= 200;

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/collections/${encodedId}`}>Collection</Link>
        <span aria-hidden="true">/</span>
        <span>Review history</span>
      </nav>

      <div className="page-header">
        <div>
          <h1>Review history</h1>
          <p>
            Immutable append-only pairwise review log. Corrections supersede prior events
            without modifying or deleting historical records.
          </p>
        </div>
        <Link className="btn" to={`/collections/${encodedId}/export`}>
          Audit export
        </Link>
      </div>

      {error ? (
        <div className="banner banner-err" role="alert">
          <strong>Error:</strong> {error}
        </div>
      ) : null}

      <div className="card">
        <div className="card-header">
          <div className="btn-row" role="tablist" aria-label="History views">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "current"}
              className={`btn btn-sm ${tab === "current" ? "btn-primary" : ""}`}
              onClick={() => setTab("current")}
            >
              Current pairs ({currentTotal})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "events"}
              className={`btn btn-sm ${tab === "events" ? "btn-primary" : ""}`}
              onClick={() => setTab("events")}
            >
              All immutable events ({eventTotal})
            </button>
          </div>
          <span className="form-hint">Page size {PAGE_SIZE}</span>
        </div>

        {loading ? (
          <p className="form-hint">Loading review records…</p>
        ) : activeRows.length === 0 ? (
          <div className="empty-state">
            <strong>No reviews recorded yet</strong>
            <p>
              Open Retrieval Search or Pairwise Comparison to record the first human
              review assertion.
            </p>
          </div>
        ) : (
          <>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>State</th>
                    <th>Pair</th>
                    <th>Dimensions</th>
                    <th>Evidence / Rationale</th>
                    <th>Supersedes</th>
                    <th>Created</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {activeRows.map((ev) => {
                    const isCurrent = tab === "current" || currentIds.has(ev.event_id);
                    const stateLabel = isCurrent
                      ? "CURRENT"
                      : currentLookupComplete
                        ? "SUPERSEDED"
                        : "HISTORICAL";
                    const derived = deriveDisplayLabels(ev);
                    return (
                      <tr
                        key={ev.event_id}
                        className={isCurrent ? undefined : "row-superseded"}
                      >
                        <td>
                          <span
                            className={`badge ${isCurrent ? "badge-ok" : "badge-neutral"}`}
                          >
                            {stateLabel}
                          </span>
                        </td>
                        <td className="mono">
                          <div>{shortHash(ev.pair_key, 12)}</div>
                          <div className="form-hint">
                            ev {shortHash(ev.event_id, 10)}
                          </div>
                        </td>
                        <td>
                          <ReviewRelationBadges
                            physicalUnit={ev.physical_unit_relationship}
                            productModel={ev.product_model_relationship}
                            visual={ev.visual_relationship}
                            quality={ev.assessment_quality}
                          />
                          {derived.badges.length > 0 ? (
                            <div className="btn-row" style={{ marginTop: "4px" }}>
                              {derived.badges.map((b) => (
                                <span className="badge badge-info" key={b}>
                                  {b}
                                </span>
                              ))}
                            </div>
                          ) : null}
                        </td>
                        <td>
                          <div>{ev.rationale || "—"}</div>
                          {ev.evidence_codes.length > 0 ? (
                            <div className="form-hint">
                              {ev.evidence_codes.join(", ")}
                            </div>
                          ) : null}
                        </td>
                        <td className="mono">
                          {ev.supersedes_event_id
                            ? shortHash(ev.supersedes_event_id, 10)
                            : "—"}
                        </td>
                        <td>{formatUtcTimestamp(ev.created_at)}</td>
                        <td>
                          <Link
                            className="btn btn-sm"
                            to={`/collections/${encodedId}/pairs/${encodeURIComponent(ev.pair_key)}`}
                          >
                            Pair history
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="pagination-bar">
              <span>
                Offset {activeOffset}–{Math.min(activeOffset + activeRows.length, activeTotal)}{" "}
                of {activeTotal}
              </span>
              <div className="btn-row">
                <button
                  className="btn btn-sm"
                  type="button"
                  disabled={activeOffset === 0}
                  onClick={() => setActiveOffset(Math.max(0, activeOffset - PAGE_SIZE))}
                >
                  Previous
                </button>
                <button
                  className="btn btn-sm"
                  type="button"
                  disabled={activeOffset + PAGE_SIZE >= activeTotal}
                  onClick={() => setActiveOffset(activeOffset + PAGE_SIZE)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
