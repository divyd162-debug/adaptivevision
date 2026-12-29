import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import { buildRetrievalSnapshot, saveSnapshotToSession } from "../api/snapshot";
import {
  assetContentUrl,
  shortHash,
  type AssetResponse,
  type IndexStatusResponse,
  type RetrievalCandidateResponse,
  type SearchResponse,
} from "../api/types";
import { IndexStatusBadge } from "../components/StatusBadge";

export function SearchPage() {
  const { collectionId = "" } = useParams<{ collectionId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const [assets, setAssets] = useState<AssetResponse[]>([]);
  const [indexStatus, setIndexStatus] = useState<IndexStatusResponse | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [initError, setInitError] = useState<string | null>(null);

  const [queryAssetId, setQueryAssetId] = useState(searchParams.get("query") ?? "");
  const [topKPerChannel, setTopKPerChannel] = useState(20);
  const [topKFinal, setTopKFinal] = useState(20);
  const [includeFusion, setIncludeFusion] = useState(true);

  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<ApiError | Error | null>(null);
  const [searchResult, setSearchResult] = useState<SearchResponse | null>(null);

  const assetMap = useMemo(() => {
    const map = new Map<string, AssetResponse>();
    for (const a of assets) map.set(a.asset_id, a);
    return map;
  }, [assets]);

  const loadInit = useCallback(
    async (signal?: AbortSignal) => {
      setLoadingInit(true);
      setInitError(null);
      try {
        const [idx, list] = await Promise.all([
          apiClient.getIndexStatus(collectionId, signal),
          apiClient.listAssets(collectionId, 200, 0, signal),
        ]);
        setIndexStatus(idx);
        setAssets(list.items);
        setQueryAssetId((prev) => {
          if (prev && list.items.some((a) => a.asset_id === prev)) return prev;
          return list.items[0]?.asset_id ?? "";
        });
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setInitError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load collection assets and index status.",
        );
      } finally {
        setLoadingInit(false);
      }
    },
    [collectionId],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadInit(controller.signal);
    return () => controller.abort();
  }, [loadInit]);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!queryAssetId) return;
    setSearching(true);
    setSearchError(null);
    setSearchResult(null);
    setSearchParams({ query: queryAssetId });
    try {
      const result = await apiClient.searchCollection(collectionId, {
        query_asset_id: queryAssetId,
        top_k_per_channel: Math.min(200, Math.max(1, topKPerChannel)),
        top_k_final: Math.min(200, Math.max(1, topKFinal)),
        include_fusion: includeFusion,
      });
      setSearchResult(result);
    } catch (err) {
      setSearchError(
        err instanceof Error ? err : new Error("Search request failed."),
      );
    } finally {
      setSearching(false);
    }
  }

  function openCompare(candidate: RetrievalCandidateResponse) {
    if (!searchResult) return;
    const snapshot = buildRetrievalSnapshot(searchResult, candidate);
    saveSnapshotToSession(collectionId, snapshot);
    navigate(
      `/collections/${encodeURIComponent(collectionId)}/compare?query=${encodeURIComponent(searchResult.query_asset_id)}&candidate=${encodeURIComponent(candidate.asset_id)}`,
      { state: { retrievalSnapshot: snapshot } },
    );
  }

  const queryAsset = assetMap.get(queryAssetId);
  const indexNeedsBuild = indexStatus !== null && indexStatus.status !== "ready";
  const cliCommand = `PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.indexing.cli --config <APP_CONFIG_JSON> --collection-id ${collectionId} --worker-python .runtime/bdup-venv/bin/python --model-dir <LOCAL_DINOV2_DIR>`;

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/collections/${encodeURIComponent(collectionId)}`}>Collection</Link>
        <span aria-hidden="true">/</span>
        <span>Retrieval search</span>
      </nav>

      <div className="page-header">
        <div>
          <h1>Retrieval search</h1>
          <p>
            Query the active immutable index generation across exact raw-byte, canonical
            decoded-pixel, pHash/dHash, and DINOv2-small cosine channels.
          </p>
        </div>
        {indexStatus ? <IndexStatusBadge status={indexStatus.status} /> : null}
      </div>

      <div className="banner banner-warn">
        <strong>Retrieval signals — NOT identity confidence:</strong> Perceptual hashes
        can collapse on shared industrial templates, DINOv2-small cosine similarity is a
        global appearance descriptor, and optional RRF rank fusion is a display-ordering
        aid only. Never treat scores as physical-unit identity probabilities.
      </div>

      {initError ? (
        <div className="banner banner-err" role="alert">
          <strong>Load error:</strong> {initError}
        </div>
      ) : null}

      {indexNeedsBuild ? (
        <div className="banner banner-info" role="status">
          <strong>Index is {indexStatus.status}.</strong> Search requires an up-to-date
          immutable index generation. Build or refresh it using the local CLI (long-running
          builds are never triggered from the browser):
          <pre className="code-block">{cliCommand}</pre>
        </div>
      ) : null}

      <div className="card">
        <div className="card-header">
          <h2>Search parameters</h2>
          {indexStatus?.generation_id ? (
            <span className="mono form-hint">
              Active generation: {shortHash(indexStatus.generation_id, 16)} (
              {indexStatus.asset_count ?? 0} indexed / {indexStatus.current_asset_count}{" "}
              current)
            </span>
          ) : null}
        </div>

        {loadingInit ? (
          <p className="form-hint">Loading assets…</p>
        ) : assets.length === 0 ? (
          <div className="empty-state">
            <strong>No assets in this collection</strong>
            <p>Upload at least two images and build an index locally before searching.</p>
          </div>
        ) : (
          <form className="form-grid" onSubmit={handleSearch}>
            <div className="split-2">
              <div className="form-row">
                <label htmlFor="query-asset-select">Query asset</label>
                <select
                  id="query-asset-select"
                  value={queryAssetId}
                  onChange={(e) => setQueryAssetId(e.target.value)}
                >
                  {assets.map((asset) => (
                    <option key={asset.asset_id} value={asset.asset_id}>
                      {asset.original_filename} ({shortHash(asset.asset_id, 8)} ·{" "}
                      {asset.width}×{asset.height})
                    </option>
                  ))}
                </select>
                {queryAsset ? (
                  <div className="btn-row" style={{ marginTop: "6px" }}>
                    <img
                      src={assetContentUrl(queryAsset.asset_id)}
                      alt={`Query preview: ${queryAsset.original_filename}`}
                      style={{
                        width: "72px",
                        height: "54px",
                        objectFit: "contain",
                        background: "#1b212c",
                        borderRadius: "4px",
                      }}
                    />
                    <span className="mono form-hint">
                      {queryAsset.detected_format} · {queryAsset.width}×{queryAsset.height}
                      <br />
                      sha256 {shortHash(queryAsset.content_sha256, 14)}
                    </span>
                  </div>
                ) : null}
              </div>

              <div className="form-grid">
                <div className="split-2">
                  <div className="form-row">
                    <label htmlFor="topk-channel">Top-K per channel (1–200)</label>
                    <input
                      id="topk-channel"
                      type="number"
                      min={1}
                      max={200}
                      value={topKPerChannel}
                      onChange={(e) =>
                        setTopKPerChannel(Number.parseInt(e.target.value, 10) || 20)
                      }
                    />
                  </div>
                  <div className="form-row">
                    <label htmlFor="topk-final">Final result cap (1–200)</label>
                    <input
                      id="topk-final"
                      type="number"
                      min={1}
                      max={200}
                      value={topKFinal}
                      onChange={(e) =>
                        setTopKFinal(Number.parseInt(e.target.value, 10) || 20)
                      }
                    />
                  </div>
                </div>
                <label className="radio-option">
                  <input
                    type="checkbox"
                    checked={includeFusion}
                    onChange={(e) => setIncludeFusion(e.target.checked)}
                  />
                  <span>
                    Include display-only RRF ordering (<code>rrf_k60_v1</code>) — raw
                    channel distances and ranks are always shown separately.
                  </span>
                </label>
              </div>
            </div>

            <div>
              <button
                className="btn btn-primary"
                type="submit"
                disabled={searching || !queryAssetId}
              >
                {searching ? "Searching…" : "Run hybrid retrieval"}
              </button>
            </div>
          </form>
        )}
      </div>

      {searchError ? (
        <div className="banner banner-err" role="alert">
          <strong>
            {searchError instanceof ApiError ? `${searchError.code}: ` : "Search error: "}
          </strong>
          {searchError.message}
          {searchError instanceof ApiError &&
          (searchError.code === "INDEX_MISSING" || searchError.code === "INDEX_STALE") ? (
            <pre className="code-block">{cliCommand}</pre>
          ) : null}
        </div>
      ) : null}

      {searchResult ? (
        <div className="card">
          <div className="card-header">
            <h2>
              Candidate results ({searchResult.candidates.length})
            </h2>
            <span className="mono form-hint">
              gen {shortHash(searchResult.generation_id, 14)}
              {searchResult.rank_fusion_version
                ? ` · fusion ${searchResult.rank_fusion_version}`
                : " · unfused"}
            </span>
          </div>

          <p className="form-hint" style={{ marginTop: 0 }}>
            {searchResult.score_disclosure}
          </p>

          {searchResult.candidates.length === 0 ? (
            <div className="empty-state">
              <strong>No candidates returned</strong>
              <p>The index contains no other candidate assets matching this query.</p>
            </div>
          ) : (
            searchResult.candidates.map((cand) => {
              const meta = assetMap.get(cand.asset_id);
              return (
                <article className="candidate-row" key={cand.asset_id}>
                  <div className="asset-thumb-box" style={{ borderRadius: "4px" }}>
                    <img
                      src={assetContentUrl(cand.asset_id)}
                      alt={
                        meta?.original_filename ??
                        `Candidate ${shortHash(cand.asset_id, 8)}`
                      }
                      loading="lazy"
                    />
                  </div>
                  <div>
                    <div
                      className="btn-row"
                      style={{ justifyContent: "space-between", alignItems: "flex-start" }}
                    >
                      <div>
                        <strong>{meta?.original_filename ?? "Candidate asset"}</strong>
                        <div className="mono form-hint">
                          id {cand.asset_id}
                          {meta ? ` · ${meta.width}×${meta.height} · ${meta.detected_format}` : ""}
                        </div>
                      </div>
                      <button
                        className="btn btn-primary btn-sm"
                        type="button"
                        onClick={() => openCompare(cand)}
                      >
                        Compare &amp; review
                      </button>
                    </div>

                    <div className="btn-row" style={{ marginTop: "6px" }}>
                      {cand.fusion_rank !== null ? (
                        <span className="badge badge-info">
                          RRF display rank #{cand.fusion_rank}
                          {cand.rrf_score !== null
                            ? ` (${cand.rrf_score.toFixed(5)})`
                            : ""}
                        </span>
                      ) : null}
                      {cand.retrieval_reasons.map((reason) => (
                        <span className="badge badge-neutral" key={reason}>
                          {reason}
                        </span>
                      ))}
                    </div>

                    <div className="channel-metrics" aria-label="Per-channel raw metrics">
                      <span className="metric-chip">
                        Exact raw SHA:{" "}
                        {cand.exact_raw_sha256_match
                          ? `MATCH (rank #${cand.exact_raw_sha256_rank ?? "—"})`
                          : "no"}
                      </span>
                      <span className="metric-chip">
                        Canonical pixel SHA:{" "}
                        {cand.canonical_pixel_sha256_match
                          ? `MATCH (rank #${cand.canonical_pixel_sha256_rank ?? "—"})`
                          : "no"}
                      </span>
                      <span
                        className="metric-chip"
                        title="Hamming distance (0–64); perceptual hashes can collapse on shared templates"
                      >
                        pHash dist:{" "}
                        {cand.phash_distance !== null
                          ? `${cand.phash_distance} (rank #${cand.phash_rank ?? "—"})`
                          : "—"}
                      </span>
                      <span
                        className="metric-chip"
                        title="Hamming distance (0–64); perceptual hashes can collapse on shared templates"
                      >
                        dHash dist:{" "}
                        {cand.dhash_distance !== null
                          ? `${cand.dhash_distance} (rank #${cand.dhash_rank ?? "—"})`
                          : "—"}
                      </span>
                      <span
                        className="metric-chip"
                        title="DINOv2-small CLS cosine similarity (retrieval signal, not identity probability)"
                      >
                        DINOv2 cosine:{" "}
                        {cand.dinov2_cosine !== null
                          ? `${cand.dinov2_cosine.toFixed(4)} (rank #${cand.dinov2_rank ?? "—"})`
                          : "—"}
                      </span>
                    </div>
                  </div>
                </article>
              );
            })
          )}
        </div>
      ) : null}
    </div>
  );
}
