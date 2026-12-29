import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import {
  UPLOAD_LIMITS,
  formatBytes,
  shortHash,
  type AssetResponse,
} from "../api/types";

interface UploadItemResult {
  id: string;
  filename: string;
  sizeBytes: number;
  status: "pending" | "uploading" | "accepted" | "rejected";
  asset?: AssetResponse;
  errorMessage?: string;
}

function precheckClientFile(file: File): string | null {
  const lowerName = file.name.toLowerCase();
  const hasAllowedExt = UPLOAD_LIMITS.allowedExtensions.some((ext) =>
    lowerName.endsWith(ext),
  );
  if (lowerName.endsWith(".gif")) {
    return "GIF files (including animated GIF) are rejected by V2 ingestion policy.";
  }
  if (lowerName.endsWith(".svg")) {
    return "SVG files are rejected by V2 ingestion policy.";
  }
  if (lowerName.endsWith(".zip") || lowerName.endsWith(".tar") || lowerName.endsWith(".gz")) {
    return "Archive imports are not supported.";
  }
  if (!hasAllowedExt) {
    return "Only JPEG (.jpg/.jpeg), PNG (.png), and non-animated WebP (.webp) images are supported.";
  }
  if (file.size === 0) {
    return "File is empty (0 bytes).";
  }
  if (file.size > UPLOAD_LIMITS.maxFileBytes) {
    return `File exceeds the 25 MiB limit (${formatBytes(file.size)}).`;
  }
  return null;
}

export function UploadPage() {
  const { collectionId = "" } = useParams<{ collectionId: string }>();
  const [results, setResults] = useState<UploadItemResult[]>([]);
  const [uploading, setUploading] = useState(false);
  const [progressCount, setProgressCount] = useState(0);
  const [totalQueued, setTotalQueued] = useState(0);

  async function handleFileSelection(event: React.ChangeEvent<HTMLInputElement>) {
    const fileList = event.target.files;
    if (!fileList || fileList.length === 0) return;

    const files = Array.from(fileList);
    event.target.value = "";

    const initial: UploadItemResult[] = files.map((file, idx) => {
      const preError = precheckClientFile(file);
      return {
        id: `${idx}-${file.name}-${file.size}`,
        filename: file.name,
        sizeBytes: file.size,
        status: preError ? "rejected" : "pending",
        errorMessage: preError ?? undefined,
      };
    });

    setResults(initial);
    setTotalQueued(files.length);
    setProgressCount(0);
    setUploading(true);

    let done = 0;
    for (let i = 0; i < files.length; i += 1) {
      const file = files[i];
      const item = initial[i];
      if (!file || !item) continue;

      if (item.status === "rejected") {
        done += 1;
        setProgressCount(done);
        continue;
      }

      setResults((prev) =>
        prev.map((row) =>
          row.id === item.id ? { ...row, status: "uploading" } : row,
        ),
      );

      try {
        // Sequential single-image upload through the V2 endpoint.
        const asset = await apiClient.uploadAsset(collectionId, file);
        setResults((prev) =>
          prev.map((row) =>
            row.id === item.id
              ? { ...row, status: "accepted", asset, errorMessage: undefined }
              : row,
          ),
        );
      } catch (err) {
        const message =
          err instanceof ApiError
            ? `${err.code}: ${err.message}`
            : "Upload failed due to a network or server error.";
        setResults((prev) =>
          prev.map((row) =>
            row.id === item.id
              ? { ...row, status: "rejected", errorMessage: message }
              : row,
          ),
        );
      } finally {
        done += 1;
        setProgressCount(done);
      }
    }

    setUploading(false);
  }

  const acceptedCount = results.filter((r) => r.status === "accepted").length;
  const rejectedCount = results.filter((r) => r.status === "rejected").length;
  const duplicateCount = results.filter(
    (r) => r.status === "accepted" && r.asset?.exact_duplicate_candidate,
  ).length;
  const pct = totalQueued > 0 ? Math.round((progressCount / totalQueued) * 100) : 0;

  return (
    <div>
      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link to="/">Collections</Link>
        <span aria-hidden="true">/</span>
        <Link to={`/collections/${encodeURIComponent(collectionId)}`}>Collection</Link>
        <span aria-hidden="true">/</span>
        <span>Upload</span>
      </nav>

      <div className="page-header">
        <div>
          <h1>Upload images</h1>
          <p>
            Select one or more local images. Files are uploaded sequentially using the
            single-image validated V2 endpoint; browser filesystem paths are never sent.
          </p>
        </div>
        <Link
          className="btn"
          to={`/collections/${encodeURIComponent(collectionId)}`}
        >
          Back to overview
        </Link>
      </div>

      <div className="card">
        <div className="card-header">
          <h2>V2 ingestion limits (enforced server-side)</h2>
        </div>
        <div className="channel-metrics">
          <span className="metric-chip">JPEG / PNG / non-animated WebP</span>
          <span className="metric-chip">Max 25 MiB per file</span>
          <span className="metric-chip">Max 10,000 × 10,000 px</span>
          <span className="metric-chip">Max 25,000,000 total pixels</span>
          <span className="metric-chip">No GIF · No SVG · No archives</span>
          <span className="metric-chip">Sequential (1 worker)</span>
        </div>

        <div className="dropzone" style={{ marginTop: "1rem" }}>
          <label htmlFor="image-upload-input" className="btn btn-primary">
            {uploading ? "Uploading sequentially…" : "Select image files"}
          </label>
          <input
            id="image-upload-input"
            type="file"
            multiple
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            disabled={uploading}
            onChange={(e) => void handleFileSelection(e)}
            className="sr-only"
          />
          <p className="form-hint" style={{ marginTop: "0.75rem" }}>
            Server validates magic bytes and decodes every image safely. Exact-byte
            duplicates are preserved as distinct asset records and flagged as candidates,
            never automatically merged.
          </p>
        </div>

        {totalQueued > 0 ? (
          <div style={{ marginTop: "1rem" }} aria-live="polite">
            <div className="btn-row" style={{ justifyContent: "space-between", marginBottom: "6px" }}>
              <span className="mono">
                Progress: {progressCount} / {totalQueued} ({pct}%)
              </span>
              <span className="btn-row">
                <span className="badge badge-ok">Accepted: {acceptedCount}</span>
                <span className="badge badge-err">Rejected: {rejectedCount}</span>
                {duplicateCount > 0 ? (
                  <span className="badge badge-warn">
                    Exact-byte duplicate candidates: {duplicateCount}
                  </span>
                ) : null}
              </span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${pct}%` }} />
            </div>
          </div>
        ) : null}
      </div>

      {results.length > 0 ? (
        <div className="card">
          <div className="card-header">
            <h2>Per-file upload results</h2>
          </div>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Size</th>
                  <th>Status</th>
                  <th>Asset ID / SHA-256</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {results.map((item) => (
                  <tr key={item.id}>
                    <td className="mono">{item.filename}</td>
                    <td className="mono">{formatBytes(item.sizeBytes)}</td>
                    <td>
                      {item.status === "accepted" ? (
                        <span className="badge badge-ok">Accepted</span>
                      ) : item.status === "rejected" ? (
                        <span className="badge badge-err">Rejected</span>
                      ) : item.status === "uploading" ? (
                        <span className="badge badge-info">Uploading…</span>
                      ) : (
                        <span className="badge badge-neutral">Pending</span>
                      )}
                    </td>
                    <td className="mono">
                      {item.asset ? (
                        <>
                          <div>{item.asset.asset_id}</div>
                          <div className="form-hint">
                            sha256 {shortHash(item.asset.content_sha256, 14)}
                          </div>
                        </>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      {item.status === "accepted" && item.asset ? (
                        <div>
                          <span>
                            {item.asset.detected_format} {item.asset.width}×
                            {item.asset.height}
                          </span>
                          {item.asset.exact_duplicate_candidate ? (
                            <div style={{ marginTop: "4px" }}>
                              <span className="badge badge-warn">
                                Exact-byte duplicate candidate (
                                {item.asset.exact_duplicate_candidate_count} existing) —
                                stored separately, not merged
                              </span>
                            </div>
                          ) : null}
                        </div>
                      ) : item.errorMessage ? (
                        <span className="form-error">{item.errorMessage}</span>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
