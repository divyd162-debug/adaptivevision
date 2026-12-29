import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../app/App";

const COL_ID = "11111111-1111-4111-8111-111111111111";
const ASSET_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const ASSET_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const EVENT_1 = "eeeeeeee-1111-4eee-8eee-111111111111";
const EVENT_2 = "eeeeeeee-2222-4eee-8eee-222222222222";
const PAIR_KEY = "p".repeat(64);
const GEN_ID = "g".repeat(64);

function jsonResponse(body: unknown, status = 200, headers?: Record<string, string>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

function makeAsset(id: string, filename: string, extra?: Record<string, unknown>) {
  return {
    asset_id: id,
    collection_id: COL_ID,
    content_sha256: id.startsWith("a") ? "a".repeat(64) : "b".repeat(64),
    original_filename: filename,
    detected_format: "PNG",
    width: 64,
    height: 64,
    file_size_bytes: 512,
    exif_orientation: 1,
    exact_duplicate_candidate: false,
    exact_duplicate_candidate_count: 0,
    created_at: "2026-12-29T12:00:00Z",
    ...extra,
  };
}

function makeReviewEvent(overrides: Record<string, unknown> = {}) {
  return {
    event_id: EVENT_1,
    collection_id: COL_ID,
    pair_key: PAIR_KEY,
    asset_id_a: ASSET_A,
    asset_id_b: ASSET_B,
    presented_query_asset_id: ASSET_A,
    presented_candidate_asset_id: ASSET_B,
    index_generation_id: GEN_ID,
    retrieval_source: "retrieval",
    retrieval_snapshot: null,
    physical_unit_relationship: "unknown",
    product_model_relationship: "unknown",
    visual_relationship: "similar",
    assessment_quality: "sufficient",
    evidence_codes: [],
    evidence_note: null,
    rationale: null,
    reviewer_label: "reviewer-local",
    supersedes_event_id: null,
    schema_version: "review_event_v1",
    created_at: "2026-12-29T12:05:00Z",
    replayed: false,
    ...overrides,
  };
}

function renderAt(path: string, state?: unknown) {
  return render(
    <MemoryRouter initialEntries={[state ? { pathname: path, state } : path]}>
      <App />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.restoreAllMocks();
  sessionStorage.clear();
});

describe("AdaptiveVision Visual Retrieval & Review UI", () => {
  it("lists collections, shows empty state, handles API errors, and creates a collection", async () => {
    const user = userEvent.setup();
    let collections: Array<Record<string, unknown>> = [];

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.startsWith("/api/v1/collections?") && (!init?.method || init.method === "GET")) {
        return jsonResponse({ items: collections, total: collections.length, limit: 50, offset: 0 });
      }
      if (url === "/api/v1/collections" && init?.method === "POST") {
        const payload = JSON.parse(String(init.body)) as { name: string; description?: string };
        const created = {
          collection_id: COL_ID,
          name: payload.name,
          description: payload.description ?? null,
          schema_version: "visual_review_db_v1",
          created_at: "2026-12-29T12:00:00Z",
        };
        collections = [created];
        return jsonResponse(created, 201);
      }
      if (url.includes("/assets?limit=1")) {
        return jsonResponse({ items: [], total: 2, limit: 1, offset: 0 });
      }
      if (url.endsWith("/index")) {
        return jsonResponse({
          collection_id: COL_ID,
          status: "missing",
          generation_id: null,
          manifest_sha256: null,
          asset_count: null,
          current_asset_count: 2,
          vector_dim: null,
          vector_dtype: null,
          canonical_pixel_hash_version: null,
          alpha_composite_policy: null,
          icc_color_policy: null,
          phash_version: null,
          dhash_version: null,
          dinov2_model_revision: null,
          dinov2_checkpoint_sha256: null,
          rank_fusion_version: null,
          created_at: null,
          activated_at: null,
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt("/");
    expect(await screen.findByText("No collections yet")).toBeInTheDocument();

    // Validation when name is empty.
    await user.click(screen.getByRole("button", { name: "Create collection" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Collection name is required.");

    // Create valid collection.
    await user.type(screen.getByLabelText("Collection name (required)"), "Synthetic review set");
    await user.type(screen.getByLabelText("Description (optional)"), "Unit test fixture");
    await user.click(screen.getByRole("button", { name: "Create collection" }));

    expect(await screen.findByText(/Created collection "Synthetic review set"/)).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Synthetic review set" })).toBeInTheDocument();
    expect(screen.getByText("Index missing")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalled();

    // Verify API error state on reload.
    fetchMock.mockImplementationOnce(async () =>
      jsonResponse({ error: { code: "DATABASE_ERROR", message: "temporary failure" } }, 500),
    );
    await user.click(screen.getByRole("button", { name: "Refresh" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("DATABASE_ERROR: temporary failure");
  });

  it("uploads files sequentially, rejects unsupported GIF, and flags exact-byte duplicates", async () => {
    const user = userEvent.setup({ applyAccept: false });
    const uploadOrder: string[] = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url === `/api/v1/collections/${COL_ID}/assets` && init?.method === "POST") {
        const form = init.body as FormData;
        const file = form.get("file") as File;
        uploadOrder.push(file.name);
        if (file.name === "dup.png") {
          return jsonResponse(
            makeAsset(ASSET_B, "dup.png", {
              exact_duplicate_candidate: true,
              exact_duplicate_candidate_count: 1,
            }),
            201,
          );
        }
        return jsonResponse(makeAsset(ASSET_A, file.name), 201);
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt(`/collections/${COL_ID}/upload`);
    const fileInput = screen.getByLabelText(/Select image files/i);
    const png1 = new File([new Uint8Array([137, 80, 78, 71])], "one.png", { type: "image/png" });
    const badGif = new File([new Uint8Array([71, 73, 70])], "anim.gif", { type: "image/gif" });
    const dupPng = new File([new Uint8Array([137, 80, 78, 71])], "dup.png", { type: "image/png" });

    await user.upload(fileInput, [png1, badGif, dupPng]);

    expect(await screen.findByText("Accepted: 2")).toBeInTheDocument();
    expect(screen.getByText("Rejected: 1")).toBeInTheDocument();
    expect(screen.getByText(/Exact-byte duplicate candidates: 1/)).toBeInTheDocument();
    expect(screen.getByText(/GIF files .* rejected/i)).toBeInTheDocument();
    expect(uploadOrder).toEqual(["one.png", "dup.png"]);
  });

  it("shows missing/stale index CLI instructions and displays separated retrieval channels", async () => {
    const user = userEvent.setup();
    let indexState = "stale";

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith("/index")) {
        return jsonResponse({
          collection_id: COL_ID,
          status: indexState,
          generation_id: indexState === "ready" ? GEN_ID : null,
          manifest_sha256: null,
          asset_count: indexState === "ready" ? 2 : null,
          current_asset_count: 2,
          vector_dim: 384,
          vector_dtype: "float32",
          canonical_pixel_hash_version: "canonical_rgb_v1",
          alpha_composite_policy: "rgba_over_white_v1",
          icc_color_policy: "ignore_icc_raw_decoded_rgb_v1",
          phash_version: "phash_64_s3_v1",
          dhash_version: "dhash_64_s3_v1",
          dinov2_model_revision: "ed25f3a31f01632728cabb09d1542f84ab7b0056",
          dinov2_checkpoint_sha256: "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
          rank_fusion_version: "rrf_k60_v1",
          created_at: null,
          activated_at: null,
        });
      }
      if (url.includes("/assets?limit=200")) {
        return jsonResponse({
          items: [makeAsset(ASSET_A, "query.png"), makeAsset(ASSET_B, "cand.png")],
          total: 2,
          limit: 200,
          offset: 0,
        });
      }
      if (url.endsWith("/search") && init?.method === "POST") {
        if (indexState === "stale") {
          return jsonResponse({ error: { code: "INDEX_STALE", message: "index is stale" } }, 409);
        }
        return jsonResponse({
          collection_id: COL_ID,
          query_asset_id: ASSET_A,
          generation_id: GEN_ID,
          rank_fusion_version: "rrf_k60_v1",
          score_disclosure: "Retrieval signals only — not identity probabilities or confidence.",
          candidates: [
            {
              asset_id: ASSET_B,
              retrieval_reasons: ["phash", "dinov2_cosine"],
              exact_raw_sha256_match: false,
              exact_raw_sha256_rank: null,
              canonical_pixel_sha256_match: false,
              canonical_pixel_sha256_rank: null,
              phash_distance: 4,
              phash_rank: 1,
              dhash_distance: 6,
              dhash_rank: 1,
              dinov2_cosine: 0.9123,
              dinov2_rank: 1,
              rrf_score: 0.04918,
              fusion_rank: 1,
            },
          ],
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    const { unmount } = renderAt(`/collections/${COL_ID}/search`);
    expect(await screen.findByText(/Index is stale/)).toBeInTheDocument();
    expect(screen.getByText(/indexing\.cli/)).toBeInTheDocument();
    expect(screen.getByText(/--worker-python/)).toBeInTheDocument();
    expect(screen.getByText(/--model-dir/)).toBeInTheDocument();
    expect(screen.getByText(/NOT identity confidence/i)).toBeInTheDocument();

    // Clicking search while stale surfaces sanitized error + CLI command.
    await user.click(screen.getByRole("button", { name: "Run hybrid retrieval" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("INDEX_STALE: index is stale");

    unmount();
    indexState = "ready";
    renderAt(`/collections/${COL_ID}/search`);
    await screen.findByText("Index ready");
    await user.click(screen.getByRole("button", { name: "Run hybrid retrieval" }));

    expect(await screen.findByText("Candidate results (1)")).toBeInTheDocument();
    expect(screen.getByText(/pHash dist: 4 \(rank #1\)/)).toBeInTheDocument();
    expect(screen.getByText(/dHash dist: 6 \(rank #1\)/)).toBeInTheDocument();
    expect(screen.getByText(/DINOv2 cosine: 0.9123 \(rank #1\)/)).toBeInTheDocument();
    expect(screen.getByText(/RRF display rank #1/)).toBeInTheDocument();
  });

  it("enforces VR-ADR-018 ontology rules, confirmation modal, creation, and supersession", async () => {
    const user = userEvent.setup();
    let history: Array<Record<string, unknown>> = [];
    let current: Record<string, unknown> | null = null;
    const submittedPayloads: Array<Record<string, unknown>> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("/assets?limit=200")) {
        return jsonResponse({
          items: [makeAsset(ASSET_A, "left.png"), makeAsset(ASSET_B, "right.png")],
          total: 2,
          limit: 200,
          offset: 0,
        });
      }
      if (url.endsWith(`/assets/${ASSET_A}`)) return jsonResponse(makeAsset(ASSET_A, "left.png"));
      if (url.endsWith(`/assets/${ASSET_B}`)) return jsonResponse(makeAsset(ASSET_B, "right.png"));
      if (url.includes(`/collections/${COL_ID}/reviews/lookup?`)) {
        if (!current) {
          return jsonResponse({ error: { code: "REVIEW_NOT_FOUND", message: "no review found for pair" } }, 404);
        }
        return jsonResponse({
          pair_key: PAIR_KEY,
          collection_id: COL_ID,
          asset_id_a: ASSET_A,
          asset_id_b: ASSET_B,
          current_event: current,
          history,
        });
      }
      if (url.endsWith(`/reviews/pairs/${PAIR_KEY}`) && current) {
        return jsonResponse({
          pair_key: PAIR_KEY,
          collection_id: COL_ID,
          asset_id_a: ASSET_A,
          asset_id_b: ASSET_B,
          current_event: current,
          history,
        });
      }
      if (url === "/api/v1/reviews" && init?.method === "POST") {
        const body = JSON.parse(String(init.body)) as Record<string, unknown>;
        submittedPayloads.push(body);
        const ev = makeReviewEvent({
          event_id: history.length === 0 ? EVENT_1 : EVENT_2,
          physical_unit_relationship: body.physical_unit_relationship,
          product_model_relationship: body.product_model_relationship,
          visual_relationship: body.visual_relationship,
          assessment_quality: body.assessment_quality,
          evidence_codes: body.evidence_codes,
          rationale: body.rationale,
          supersedes_event_id: body.supersedes_event_id,
          created_at:
            history.length === 0 ? "2026-12-29T12:05:00Z" : "2026-12-29T12:06:00Z",
        });
        current = ev;
        history = [ev, ...history];
        return jsonResponse(ev, 201);
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt(`/collections/${COL_ID}/compare?query=${ASSET_A}&candidate=${ASSET_B}`);
    await screen.findByText(/Side-by-side viewport/);

    // Defaults must NOT accidentally select "same".
    const unitGroup = screen.getByRole("group", { name: /2\. Physical-unit relationship/i });
    expect(within(unitGroup).getByRole("radio", { name: /^unknown/i })).toBeChecked();

    // Selecting visually similar while identity dims stay unknown shows derived display badge.
    const visualGroup = screen.getByRole("group", { name: /4\. Visual relationship/i });
    await user.click(within(visualGroup).getByRole("radio", { name: /^similar —/i }));
    expect(screen.getByText("Visually similar only")).toBeInTheDocument();

    // Insufficient image quality forces all 3 relation dims to unknown and disables non-unknown options.
    const qualityGroup = screen.getByRole("group", { name: /1\. Assessment quality/i });
    await user.click(within(qualityGroup).getByRole("radio", { name: /insufficient_image_quality/i }));
    expect(within(visualGroup).getByRole("radio", { name: /^unknown/i })).toBeChecked();
    expect(within(unitGroup).getByRole("radio", { name: /^same —/i })).toBeDisabled();

    // Switch back to sufficient; test same-physical-unit evidence & rationale requirement + model conflict.
    await user.click(within(qualityGroup).getByRole("radio", { name: /^sufficient/i }));
    await user.click(within(unitGroup).getByRole("radio", { name: /^same —/i }));
    const modelGroup = screen.getByRole("group", { name: /3\. Product-model relationship/i });
    await user.click(within(modelGroup).getByRole("radio", { name: /^different —/i }));
    await user.click(screen.getByRole("button", { name: "Review & confirm assessment" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Same physical unit cannot be combined with a different product model.");
    expect(alert).toHaveTextContent("Same physical unit requires a non-empty rationale.");
    expect(alert).toHaveTextContent("Same physical unit requires at least one supporting evidence code");

    // Fix into valid "same product model, different physical units".
    await user.click(within(unitGroup).getByRole("radio", { name: /^different —/i }));
    await user.click(within(modelGroup).getByRole("radio", { name: /^same —/i }));
    expect(screen.getByText("Same product model, different physical units")).toBeInTheDocument();
    await user.type(screen.getByRole("textbox", { name: /^Rationale/i }), "Matching housing mold; different scratch marks.");

    // Open confirmation dialog and dismiss with Escape first.
    await user.click(screen.getByRole("button", { name: "Review & confirm assessment" }));
    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());

    // Confirm and submit first immutable event.
    await user.click(screen.getByRole("button", { name: "Review & confirm assessment" }));
    await user.click(screen.getByRole("button", { name: /Confirm & submit immutable event/i }));
    expect(await screen.findByText(/Immutable review event recorded:/)).toBeInTheDocument();
    expect(screen.getAllByText(EVENT_1).length).toBeGreaterThanOrEqual(1);

    // Record superseding correction.
    await user.click(screen.getByRole("button", { name: /Record correction \(supersedes current\)/i }));
    expect(screen.getByText(/Recording a superseding correction/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Review & confirm correction/i }));
    await user.click(screen.getByRole("button", { name: /Confirm & submit immutable event/i }));

    await waitFor(() => expect(submittedPayloads).toHaveLength(2));
    expect(submittedPayloads[1]?.supersedes_event_id).toBe(EVENT_1);
    expect((await screen.findAllByText("CURRENT")).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("SUPERSEDED")).toBeInTheDocument();
  });

  it("displays pair history and runs sanitized audit export with checksum and record count", async () => {
    const user = userEvent.setup();
    const sha = "c".repeat(64);
    const jsonl =
      JSON.stringify({ record_type: "manifest", record_count: 2, content_sha256: sha }) +
      "\n" +
      JSON.stringify({ record_type: "review_event", event_id: EVENT_1, is_current: false }) +
      "\n" +
      JSON.stringify({ record_type: "review_event", event_id: EVENT_2, is_current: true }) +
      "\n";

    // Stub URL object methods in jsdom.
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => "blob:mock-export");
    URL.revokeObjectURL = vi.fn();

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes(`/collections/${COL_ID}/reviews?`)) {
        return jsonResponse({ items: [makeReviewEvent({ event_id: EVENT_2 })], total: 1, limit: 1, offset: 0 });
      }
      if (url.includes(`/collections/${COL_ID}/review-events?`)) {
        return jsonResponse({
          items: [
            makeReviewEvent({ event_id: EVENT_2, supersedes_event_id: EVENT_1, is_current: true }),
            makeReviewEvent({ event_id: EVENT_1, is_current: false }),
          ],
          total: 2,
          limit: 25,
          offset: 0,
        });
      }
      if (url.endsWith(`/collections/${COL_ID}/reviews/export`)) {
        return new Response(jsonl, {
          status: 200,
          headers: {
            "Content-Type": "application/x-ndjson",
            "Content-Disposition": 'attachment; filename="review-audit-test.jsonl"',
            "X-Export-Content-Sha256": sha,
            "X-Export-Record-Count": "2",
          },
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    try {
      const { unmount } = renderAt(`/collections/${COL_ID}/history`);
      await screen.findByText(/All immutable events \(2\)/);
      await user.click(screen.getByRole("tab", { name: /All immutable events \(2\)/ }));
      expect(await screen.findByText("CURRENT")).toBeInTheDocument();
      expect(screen.getByText("SUPERSEDED")).toBeInTheDocument();
      unmount();

      renderAt(`/collections/${COL_ID}/export`);
      expect(await screen.findByText("JSONL · review_audit_export_v1")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: "Generate sanitized JSONL export" }));
      expect(await screen.findByText(/Export generated:/)).toBeInTheDocument();
      expect(screen.getByText(sha)).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /Download review-audit-test\.jsonl/i })).toBeInTheDocument();
    } finally {
      URL.createObjectURL = origCreate;
      URL.revokeObjectURL = origRevoke;
    }
  });

  it("renders collection overview, pagination, missing-index CLI notice, and error states", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url === `/api/v1/collections/${COL_ID}`) {
        return jsonResponse({
          collection_id: COL_ID,
          name: "Overview Set",
          description: "Synthetic overview check",
          schema_version: "visual_review_db_v1",
          created_at: "2026-12-29T12:00:00Z",
        });
      }
      if (url.endsWith("/index")) {
        return jsonResponse({
          collection_id: COL_ID,
          status: "missing",
          generation_id: null,
          manifest_sha256: null,
          asset_count: null,
          current_asset_count: 26,
          vector_dim: null,
          vector_dtype: null,
          canonical_pixel_hash_version: null,
          alpha_composite_policy: null,
          icc_color_policy: null,
          phash_version: null,
          dhash_version: null,
          dinov2_model_revision: null,
          dinov2_checkpoint_sha256: null,
          rank_fusion_version: null,
          created_at: null,
          activated_at: null,
        });
      }
      if (url.includes("/assets?limit=24&offset=0")) {
        return jsonResponse({
          items: [
            makeAsset(ASSET_A, "page1.png", {
              exact_duplicate_candidate: true,
              exact_duplicate_candidate_count: 1,
            }),
          ],
          total: 26,
          limit: 24,
          offset: 0,
        });
      }
      if (url.includes("/assets?limit=24&offset=24")) {
        return jsonResponse({
          items: [makeAsset(ASSET_B, "page2.png")],
          total: 26,
          limit: 24,
          offset: 24,
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt(`/collections/${COL_ID}`);
    expect(await screen.findByRole("heading", { name: "Overview Set" })).toBeInTheDocument();
    expect(screen.getByText(/indexing\.cli/)).toBeInTheDocument();
    expect(screen.getByText("page1.png")).toBeInTheDocument();
    expect(screen.getByText(/Exact-byte duplicate candidate \(1\)/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(await screen.findByText("page2.png")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Previous" }));
    expect(await screen.findByText("page1.png")).toBeInTheDocument();
  });

  it("supports independent zoom, upload server errors, pair detail route, export errors, and 404", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("/assets?limit=200")) {
        return jsonResponse({
          items: [makeAsset(ASSET_A, "left.png"), makeAsset(ASSET_B, "right.png")],
          total: 2,
          limit: 200,
          offset: 0,
        });
      }
      if (url.endsWith(`/assets/${ASSET_A}`)) return jsonResponse(makeAsset(ASSET_A, "left.png"));
      if (url.endsWith(`/assets/${ASSET_B}`)) return jsonResponse(makeAsset(ASSET_B, "right.png"));
      if (url.includes(`/collections/${COL_ID}/reviews/lookup?`)) {
        return jsonResponse({ error: { code: "REVIEW_NOT_FOUND", message: "no review found for pair" } }, 404);
      }
      if (url.includes(`/collections/${COL_ID}/reviews?`)) {
        return jsonResponse({ items: [], total: 0, limit: 1, offset: 0 });
      }
      if (url.includes(`/collections/${COL_ID}/review-events?`)) {
        return jsonResponse({ items: [], total: 0, limit: 1, offset: 0 });
      }
      if (url.endsWith(`/reviews/pairs/${PAIR_KEY}`)) {
        return jsonResponse({
          pair_key: PAIR_KEY,
          collection_id: COL_ID,
          asset_id_a: ASSET_A,
          asset_id_b: ASSET_B,
          current_event: makeReviewEvent({ event_id: EVENT_2, supersedes_event_id: EVENT_1, rationale: "Latest note" }),
          history: [
            makeReviewEvent({ event_id: EVENT_2, supersedes_event_id: EVENT_1, rationale: "Latest note" }),
            makeReviewEvent({ event_id: EVENT_1, rationale: "Older note" }),
          ],
        });
      }
      if (url === `/api/v1/collections/${COL_ID}/assets` && init?.method === "POST") {
        return jsonResponse({ error: { code: "IMAGE_DECODE_FAILED", message: "corrupt png stream" } }, 422);
      }
      if (url.endsWith(`/collections/${COL_ID}/reviews/export`)) {
        return jsonResponse({ error: { code: "DATABASE_ERROR", message: "export unavailable" } }, 500);
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    // Independent zoom on Compare.
    const r1 = renderAt(`/collections/${COL_ID}/compare?query=${ASSET_A}&candidate=${ASSET_B}`);
    await screen.findByText("Side-by-side viewport");
    const syncCheckbox = screen.getByRole("checkbox", { name: "Sync zoom" });
    await user.click(syncCheckbox);
    expect(syncCheckbox).not.toBeChecked();
    await user.click(screen.getByRole("button", { name: "200%" }));
    expect(screen.getAllByText("Zoom 200%")).toHaveLength(2);
    await user.click(screen.getByRole("button", { name: "Fit (100%)" }));
    expect(screen.getAllByText("Zoom 100%")).toHaveLength(2);
    r1.unmount();

    // Server-side upload decode failure displays sanitized error.
    const r2 = renderAt(`/collections/${COL_ID}/upload`);
    const badPng = new File([new Uint8Array([0, 1, 2, 3])], "corrupt.png", { type: "image/png" });
    await user.upload(screen.getByLabelText(/Select image files/i), badPng);
    expect(await screen.findByText(/IMAGE_DECODE_FAILED: corrupt png stream/)).toBeInTheDocument();
    expect(screen.getByText("Accepted: 0")).toBeInTheDocument();
    r2.unmount();

    // Pair detail supersession timeline.
    const r3 = renderAt(`/collections/${COL_ID}/pairs/${PAIR_KEY}`);
    expect(await screen.findByText(/Supersession timeline \(2 event\(s\)\)/)).toBeInTheDocument();
    expect(screen.getByText("CURRENT")).toBeInTheDocument();
    expect(screen.getByText("SUPERSEDED")).toBeInTheDocument();
    expect(screen.getByText("Older note")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Open in Compare/i })).toBeInTheDocument();
    r3.unmount();

    // Export error feedback.
    const r4 = renderAt(`/collections/${COL_ID}/export`);
    await screen.findByRole("button", { name: "Generate sanitized JSONL export" });
    await user.click(screen.getByRole("button", { name: "Generate sanitized JSONL export" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("DATABASE_ERROR: export unavailable");
    r4.unmount();

    // Unknown route fallback.
    renderAt("/nonexistent-route");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });

  it("loads existing review via targeted lookup (never capped listCurrentReviews) and enables supersession", async () => {
    const user = userEvent.setup();
    const listSpy = vi.fn();
    let lookupCalled = false;
    const existing = makeReviewEvent({
      event_id: EVENT_1,
      physical_unit_relationship: "different",
      product_model_relationship: "same",
      visual_relationship: "similar",
      rationale: "Existing review beyond 200 pairs",
    });

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/assets?limit=200")) {
        return jsonResponse({
          items: [makeAsset(ASSET_A, "left.png"), makeAsset(ASSET_B, "right.png")],
          total: 2,
          limit: 200,
          offset: 0,
        });
      }
      if (url.endsWith(`/assets/${ASSET_A}`)) return jsonResponse(makeAsset(ASSET_A, "left.png"));
      if (url.endsWith(`/assets/${ASSET_B}`)) return jsonResponse(makeAsset(ASSET_B, "right.png"));
      if (url.includes(`/collections/${COL_ID}/reviews?`)) {
        listSpy(url);
        return jsonResponse({ items: [], total: 205, limit: 200, offset: 0 });
      }
      if (url.includes(`/collections/${COL_ID}/reviews/lookup?`)) {
        lookupCalled = true;
        return jsonResponse({
          pair_key: PAIR_KEY,
          collection_id: COL_ID,
          asset_id_a: ASSET_A,
          asset_id_b: ASSET_B,
          current_event: existing,
          history: [existing],
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt(`/collections/${COL_ID}/compare?query=${ASSET_A}&candidate=${ASSET_B}`);
    expect((await screen.findAllByText("Existing review beyond 200 pairs")).length).toBeGreaterThanOrEqual(1);
    expect(lookupCalled).toBe(true);
    expect(listSpy).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: /Record correction \(supersedes current\)/i }));
    expect(screen.getByText(/Recording a superseding correction/i)).toBeInTheDocument();
    expect(screen.getByText(EVENT_1)).toBeInTheDocument();
  });

  it("renders authoritative CURRENT/SUPERSEDED status on HistoryPage past 200 pairs without extra list lookup", async () => {
    const user = userEvent.setup();
    const listCurrentUrls: string[] = [];

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes(`/collections/${COL_ID}/reviews?`)) {
        listCurrentUrls.push(url);
        return jsonResponse({
          items: [makeReviewEvent({ event_id: EVENT_2, is_current: true })],
          total: 205,
          limit: 25,
          offset: 0,
        });
      }
      if (url.includes(`/collections/${COL_ID}/review-events?`)) {
        return jsonResponse({
          items: [
            makeReviewEvent({ event_id: EVENT_2, supersedes_event_id: EVENT_1, is_current: true }),
            makeReviewEvent({ event_id: EVENT_1, is_current: false }),
          ],
          total: 207,
          limit: 25,
          offset: 0,
        });
      }
      return jsonResponse({ error: { code: "NOT_FOUND", message: "not found" } }, 404);
    });

    renderAt(`/collections/${COL_ID}/history`);
    await screen.findByText(/All immutable events \(207\)/);
    // Must NEVER request limit=200 current lookup scan.
    expect(listCurrentUrls.every((u) => !u.includes("limit=200"))).toBe(true);

    await user.click(screen.getByRole("tab", { name: /All immutable events \(207\)/ }));
    expect(await screen.findByText("CURRENT")).toBeInTheDocument();
    expect(screen.getByText("SUPERSEDED")).toBeInTheDocument();
    expect(screen.queryByText("HISTORICAL")).not.toBeInTheDocument();
  });
});
