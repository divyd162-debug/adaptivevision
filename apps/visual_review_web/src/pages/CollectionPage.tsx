import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import {
  assetContentUrl,
  formatBytes,
  formatUtcTimestamp,
  shortHash,
  type AssetResponse,
  type CollectionResponse,
  type IndexStatusResponse,
} from "../api/types";
import { IndexStatusBadge } from "../components/StatusBadge";

const PAGE_SIZE = 24;

export function CollectionPage() {
  const { collectionId = "" } = useParams<{ collectionId: string }>();
  const [collection, setCollection] = useState<CollectionResponse | null>(null);
  const [indexStatus, setIndexStatus] = useState<IndexStatusResponse | null>(null);
  const [assets, setAssets] = useState<AssetResponse[]>([]);
  const [totalAssets, setTotalAssets] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(
    async (pageOffset: number, signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const [col, idx, list] = await Promise.all([
          apiClient.getCollection(collectionId, signal),
          apiClient.getIndexStatus(collectionId, signal),
          apiClient.listAssets(collectionId, PAGE_SIZE, pageOffset, signal),
        ]);
        setCollection(col);
        setIndexStatus(idx);
        setAssets(list.items);
        setTotalAssets(list.total);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Unable to load collection details.",
        );
      } finally {
        setLoading(false);
      }
    },
    [collectionId],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadData(offset, controller.signal);
    return () => controller.abort();
  }, [loadData, offset]);

  const encodedId = encodeURIComponent(collectionId);

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <span>{collection?.name ?? shortHash(collectionId, 13)}</span>
      </nav>

      {error ? (
        <div className="banner banner-err" role="alert">
          <strong>Error loading collection:</strong> {error}
        </div>
      ) : null}

      <div className="page-header">
        <div>
          <h1>{collection?.name ?? "Collection overview"}</h1>
          <p>{collection?.description || "No description recorded for this collection."}</p>
        </div>
        <div className="btn-row">
          <button
            className="btn"
            type="button"
            disabled={loading}
            onClick={() => void loadData(offset)}
          >
            Refresh
          </button>
          <Link className="btn btn-primary" to={`/collections/${encodedId}/upload`}>
            Upload images
          </Link>
          <Link className="btn" to={`/collections/${encodedId}/search`}>
            Retrieval search
          </Link>
          <Link className="btn" to={`/collections/${encodedId}/history`}>
            Review history
          </Link>
          <Link className="btn" to={`/collections/${encodedId}/export`}>
            Audit export
          </Link>
        </div>
      </div>

      <div className="summary-strip">
        <div className="summary-item">
          <div className="label">Total assets</div>
          <div className="value mono">{loading ? "…" : totalAssets}</div>
        </div>
        <div className="summary-item">
          <div className="label">Index status</div>
          <div className="value">
            {indexStatus ? <IndexStatusBadge status={indexStatus.status} /> : "—"}
          </div>
        </div>
        <div className="summary-item">
          <div className="label">Active generation</div>
          <div className="value mono" style={{ fontSize: "13px" }}>
            {indexStatus?.generation_id ? shortHash(indexStatus.generation_id, 14) : "None"}
          </div>
        </div>
        <div className="summary-item">
          <div className="label">Created</div>
          <div className="value" style={{ fontSize: "13px" }}>
            {formatUtcTimestamp(collection?.created_at)}
          </div>
        </div>
      </div>

      {indexStatus && indexStatus.status !== "ready" ? (
        <div className="banner banner-info">
          <strong>Index is {indexStatus.status}.</strong> Build or refresh the immutable
          retrieval index locally using the CLI (the browser never starts long-running
          indexing jobs):
          <pre className="code-block">
            {`PYTHONPATH=src .runtime/visual-review-venv/bin/python -m adaptivevision.visual_review.indexing.cli --config <APP_CONFIG_JSON> --collection-id ${collectionId} --worker-python .runtime/bdup-venv/bin/python --model-dir <LOCAL_DINOV2_DIR>`}
          </pre>
        </div>
      ) : null}

      <div className="card">
        <div className="card-header">
          <h2>Ingested assets</h2>
          <span className="form-hint">
            Showing {assets.length} of {totalAssets}
          </span>
        </div>

        {loading ? (
          <p className="form-hint">Loading assets…</p>
        ) : assets.length === 0 ? (
          <div className="empty-state">
            <strong>Collection is empty</strong>
            <p>Upload JPEG, PNG, or WebP images sequentially through the validated API.</p>
            <Link className="btn btn-primary" to={`/collections/${encodedId}/upload`}>
              Go to upload
            </Link>
          </div>
        ) : (
          <>
            <div className="asset-grid">
              {assets.map((asset) => (
                <article className="asset-card" key={asset.asset_id}>
                  <div className="asset-thumb-box">
                    <img
                      src={assetContentUrl(asset.asset_id)}
                      alt={asset.original_filename || `Asset ${shortHash(asset.asset_id, 8)}`}
                      loading="lazy"
                    />
                  </div>
                  <div className="asset-meta">
                    <div className="filename" title={asset.original_filename}>
                      {asset.original_filename}
                    </div>
                    <div className="mono form-hint">
                      {asset.detected_format} · {asset.width}×{asset.height} ·{" "}
                      {formatBytes(asset.file_size_bytes)}
                    </div>
                    <div className="mono form-hint">
                      sha256 {shortHash(asset.content_sha256, 12)}
                    </div>
                    {asset.exact_duplicate_candidate ? (
                      <span className="badge badge-warn">
                        Exact-byte duplicate candidate ({asset.exact_duplicate_candidate_count})
                      </span>
                    ) : null}
                    <div className="btn-row" style={{ marginTop: "4px" }}>
                      <Link
                        className="btn btn-sm"
                        to={`/collections/${encodedId}/search?query=${encodeURIComponent(asset.asset_id)}`}
                      >
                        Find similar
                      </Link>
                    </div>
                  </div>
                </article>
              ))}
            </div>

            <div className="pagination-bar">
              <span>
                Offset {offset}–{Math.min(offset + assets.length, totalAssets)} of{" "}
                {totalAssets}
              </span>
              <div className="btn-row">
                <button
                  className="btn btn-sm"
                  type="button"
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                >
                  Previous
                </button>
                <button
                  className="btn btn-sm"
                  type="button"
                  disabled={offset + PAGE_SIZE >= totalAssets}
                  onClick={() => setOffset(offset + PAGE_SIZE)}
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
