import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import type { AuditExportResult } from "../api/types";

export function ExportPage() {
  const { collectionId = "" } = useParams<{ collectionId: string }>();
  const [currentCount, setCurrentCount] = useState<number | null>(null);
  const [eventCount, setEventCount] = useState<number | null>(null);
  const [loadingCounts, setLoadingCounts] = useState(true);
  const [countError, setCountError] = useState<string | null>(null);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [exportResult, setExportResult] = useState<AuditExportResult | null>(null);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);

  const loadCounts = useCallback(
    async (signal?: AbortSignal) => {
      setLoadingCounts(true);
      setCountError(null);
      try {
        const [cur, evs] = await Promise.all([
          apiClient.listCurrentReviews(collectionId, 1, 0, signal),
          apiClient.listReviewEvents(collectionId, 1, 0, signal),
        ]);
        setCurrentCount(cur.total);
        setEventCount(evs.total);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setCountError(
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Failed to load review counts.",
        );
      } finally {
        setLoadingCounts(false);
      }
    },
    [collectionId],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadCounts(controller.signal);
    return () => controller.abort();
  }, [loadCounts]);

  useEffect(() => {
    return () => {
      if (downloadUrl) {
        URL.revokeObjectURL(downloadUrl);
      }
    };
  }, [downloadUrl]);

  async function handleGenerateExport() {
    setExporting(true);
    setExportError(null);
    if (downloadUrl) {
      URL.revokeObjectURL(downloadUrl);
      setDownloadUrl(null);
    }
    try {
      const result = await apiClient.exportCollectionReviews(collectionId);
      setExportResult(result);
      const blob = new Blob([result.jsonlText], { type: "application/x-ndjson" });
      setDownloadUrl(URL.createObjectURL(blob));
    } catch (err) {
      setExportError(
        err instanceof ApiError
          ? `${err.code}: ${err.message}`
          : "Failed to generate sanitized audit export.",
      );
    } finally {
      setExporting(false);
    }
  }

  const encodedId = encodeURIComponent(collectionId);
  const previewLines = exportResult
    ? exportResult.jsonlText.trim().split("\n").slice(0, 6).join("\n")
    : "";

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/collections/${encodedId}`}>Collection</Link>
        <span aria-hidden="true">/</span>
        <span>Audit export</span>
      </nav>

      <div className="page-header">
        <div>
          <h1>Sanitized audit export</h1>
          <p>
            Generate a deterministic, read-only JSONL export of all immutable review
            events (including superseded history) without exposing local paths, images, or
            environment metadata.
          </p>
        </div>
        <div className="btn-row">
          <button
            className="btn"
            type="button"
            disabled={loadingCounts}
            onClick={() => void loadCounts()}
          >
            Refresh counts
          </button>
          <Link className="btn" to={`/collections/${encodedId}/history`}>
            View history
          </Link>
        </div>
      </div>

      {countError ? (
        <div className="banner banner-err" role="alert">
          <strong>Error loading counts:</strong> {countError}
        </div>
      ) : null}

      <div className="summary-strip">
        <div className="summary-item">
          <div className="label">Export format</div>
          <div className="value mono" style={{ fontSize: "13px" }}>
            JSONL · review_audit_export_v1
          </div>
        </div>
        <div className="summary-item">
          <div className="label">Current pairs</div>
          <div className="value mono">{loadingCounts ? "…" : (currentCount ?? "—")}</div>
        </div>
        <div className="summary-item">
          <div className="label">Total immutable events</div>
          <div className="value mono">{loadingCounts ? "…" : (eventCount ?? "—")}</div>
        </div>
        <div className="summary-item">
          <div className="label">Event ordering</div>
          <div className="value mono" style={{ fontSize: "12px" }}>
            (pair_key, created_at, event_id)
          </div>
        </div>
      </div>

      <div className="split-2">
        <div className="card">
          <div className="card-header">
            <h2>Included fields</h2>
          </div>
          <ul style={{ margin: 0, paddingLeft: "18px" }}>
            <li>Manifest record with schema version, record count, and SHA-256 digest</li>
            <li>Event IDs, pair keys, asset IDs, and asset content SHA-256 hashes</li>
            <li>All four VR-ADR-018 ontology dimensions and controlled evidence codes</li>
            <li>Evidence note, rationale, optional local reviewer label, timestamps</li>
            <li>
              Supersession chain (<code>supersedes_event_id</code>,{" "}
              <code>is_current</code>)
            </li>
            <li>Retrieval generation ID and channel-level snapshot evidence</li>
          </ul>
        </div>
        <div className="card">
          <div className="card-header">
            <h2>Excluded by design</h2>
          </div>
          <ul style={{ margin: 0, paddingLeft: "18px" }}>
            <li>Absolute or relative local filesystem paths</li>
            <li>Source image bytes, embeddings, and model weights</li>
            <li>EXIF, GPS, OS usernames, hostnames, and environment variables</li>
            <li>Secrets, tokens, idempotency keys, and unredacted internal errors</li>
          </ul>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2>Generate export</h2>
        </div>
        <p className="form-hint" style={{ marginTop: 0 }}>
          <code>content_sha256</code> hashes the canonical JSONL event lines only
          (excluding the manifest <code>exported_at</code> timestamp), so repeated exports
          over the same immutable event set reproduce the exact same digest.
        </p>
        <button
          className="btn btn-primary"
          type="button"
          onClick={() => void handleGenerateExport()}
          disabled={exporting || loadingCounts}
        >
          {exporting ? "Generating export…" : "Generate sanitized JSONL export"}
        </button>

        {exportError ? (
          <div className="banner banner-err" role="alert" style={{ marginTop: "1rem" }}>
            <strong>Export failed:</strong> {exportError}
          </div>
        ) : null}

        {exportResult ? (
          <div style={{ marginTop: "1rem" }} aria-live="polite">
            <div className="banner banner-ok">
              <strong>Export generated:</strong> {exportResult.recordCount} event
              record(s) ready.
            </div>
            <dl className="kv-list">
              <dt>Filename</dt>
              <dd className="mono">{exportResult.filename}</dd>
              <dt>Record count</dt>
              <dd className="mono">{exportResult.recordCount}</dd>
              <dt>Content SHA-256</dt>
              <dd className="mono" style={{ wordBreak: "break-all" }}>
                {exportResult.contentSha256}
              </dd>
            </dl>
            {downloadUrl ? (
              <a
                className="btn btn-primary"
                href={downloadUrl}
                download={exportResult.filename}
              >
                Download {exportResult.filename}
              </a>
            ) : null}
            <div style={{ marginTop: "1rem" }}>
              <div className="form-label">Preview (first lines, read-only)</div>
              <pre className="code-block">{previewLines}</pre>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
