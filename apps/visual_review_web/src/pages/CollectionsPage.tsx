import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, apiClient } from "../api/client";
import { formatUtcTimestamp, shortHash, type CollectionResponse } from "../api/types";
import { IndexStatusBadge } from "../components/StatusBadge";

interface CollectionSummary {
  collection: CollectionResponse;
  assetCount: number | null;
  indexStatus: string;
  generationId: string | null;
}

export function CollectionsPage() {
  const [summaries, setSummaries] = useState<CollectionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [createSuccess, setCreateSuccess] = useState<string | null>(null);

  const loadCollections = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const list = await apiClient.listCollections(50, 0, signal);
      const enriched = await Promise.all(
        list.items.map(async (collection) => {
          const [assetsRes, idxRes] = await Promise.allSettled([
            apiClient.listAssets(collection.collection_id, 1, 0, signal),
            apiClient.getIndexStatus(collection.collection_id, signal),
          ]);
          return {
            collection,
            assetCount:
              assetsRes.status === "fulfilled" ? assetsRes.value.total : null,
            indexStatus:
              idxRes.status === "fulfilled" ? idxRes.value.status : "unknown",
            generationId:
              idxRes.status === "fulfilled" ? idxRes.value.generation_id : null,
          };
        }),
      );
      setSummaries(enriched);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiError
          ? `${err.code}: ${err.message}`
          : "Unable to load collections from the local backend.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadCollections(controller.signal);
    return () => controller.abort();
  }, [loadCollections]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setCreateError("Collection name is required.");
      return;
    }
    setCreating(true);
    setCreateError(null);
    setCreateSuccess(null);
    try {
      const created = await apiClient.createCollection({
        name: trimmedName,
        description: description.trim() || null,
      });
      setName("");
      setDescription("");
      setCreateSuccess(`Created collection "${created.name}".`);
      await loadCollections();
    } catch (err) {
      setCreateError(
        err instanceof ApiError
          ? `${err.code}: ${err.message}`
          : "Failed to create collection.",
      );
    } finally {
      setCreating(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Collections</h1>
          <p>
            Manage isolated local image collections, inspect index readiness, and launch
            human-in-the-loop candidate retrieval and pairwise review workflows.
          </p>
        </div>
        <button
          className="btn"
          type="button"
          onClick={() => void loadCollections()}
          disabled={loading}
        >
          Refresh
        </button>
      </div>

      <div className="banner banner-warn">
        <strong>Research &amp; identity boundary:</strong> This application assists human
        reviewers. Similarity scores, perceptual hashes, and exact digests never perform
        automatic physical-unit merging or establish ground-truth identity.
      </div>

      <div className="card">
        <div className="card-header">
          <h2>Create collection</h2>
        </div>
        <form className="form-grid" onSubmit={handleCreate} noValidate>
          <div className="split-2">
            <div className="form-row">
              <label htmlFor="collection-name">Collection name (required)</label>
              <input
                id="collection-name"
                type="text"
                maxLength={200}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Synthetic fixture review set"
              />
            </div>
            <div className="form-row">
              <label htmlFor="collection-desc">Description (optional)</label>
              <input
                id="collection-desc"
                type="text"
                maxLength={2000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Scope, source policy, or inspection notes"
              />
            </div>
          </div>
          {createError ? (
            <div className="form-error" role="alert">
              {createError}
            </div>
          ) : null}
          {createSuccess ? (
            <div className="banner banner-ok" role="status" style={{ marginBottom: 0 }}>
              {createSuccess}
            </div>
          ) : null}
          <div>
            <button className="btn btn-primary" type="submit" disabled={creating}>
              {creating ? "Creating…" : "Create collection"}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="card-header">
          <h2>Existing collections</h2>
          <span className="form-hint">
            {loading ? "Loading…" : `${summaries.length} collection(s)`}
          </span>
        </div>

        {error ? (
          <div className="banner banner-err" role="alert">
            <strong>Failed to load collections:</strong> {error}
          </div>
        ) : null}

        {loading ? (
          <p className="form-hint">Loading collections from /api/v1/collections…</p>
        ) : summaries.length === 0 && !error ? (
          <div className="empty-state">
            <strong>No collections yet</strong>
            <p>Create a collection above to start ingesting images sequentially.</p>
          </div>
        ) : (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Description</th>
                  <th>Assets</th>
                  <th>Index status</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {summaries.map(({ collection, assetCount, indexStatus, generationId }) => (
                  <tr key={collection.collection_id}>
                    <td>
                      <Link to={`/collections/${encodeURIComponent(collection.collection_id)}`}>
                        <strong>{collection.name}</strong>
                      </Link>
                      <div className="mono form-hint">
                        {shortHash(collection.collection_id, 13)}
                      </div>
                    </td>
                    <td>{collection.description || "—"}</td>
                    <td className="mono">{assetCount === null ? "—" : assetCount}</td>
                    <td>
                      <IndexStatusBadge status={indexStatus} />
                      {generationId ? (
                        <div className="mono form-hint">
                          gen {shortHash(generationId, 10)}
                        </div>
                      ) : null}
                    </td>
                    <td>{formatUtcTimestamp(collection.created_at)}</td>
                    <td>
                      <div className="btn-row">
                        <Link
                          className="btn btn-sm"
                          to={`/collections/${encodeURIComponent(collection.collection_id)}`}
                        >
                          Open
                        </Link>
                        <Link
                          className="btn btn-sm"
                          to={`/collections/${encodeURIComponent(collection.collection_id)}/search`}
                        >
                          Search
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
