import { useEffect, useRef, useState } from "react";
import {
  EVIDENCE_CODES,
  EVIDENCE_CODE_LABELS,
  deriveDisplayLabels,
  type AssessmentQuality,
  type EvidenceCode,
  type PhysicalUnitRelationship,
  type ProductModelRelationship,
  type VisualRelationship,
} from "../api/types";

export interface OntologyFormValues {
  assessment_quality: AssessmentQuality;
  physical_unit_relationship: PhysicalUnitRelationship;
  product_model_relationship: ProductModelRelationship;
  visual_relationship: VisualRelationship;
  evidence_codes: EvidenceCode[];
  evidence_note: string;
  rationale: string;
  reviewer_label: string;
}

export interface OntologyFormProps {
  initialSupersedeEventId?: string | null;
  submitting: boolean;
  serverError: string | null;
  onSubmitConfirmed: (values: OntologyFormValues) => Promise<void> | void;
  onCancel?: () => void;
}

export function validateOntologyValues(values: OntologyFormValues): string[] {
  const errors: string[] = [];

  if (values.assessment_quality === "insufficient_image_quality") {
    if (
      values.physical_unit_relationship !== "unknown" ||
      values.product_model_relationship !== "unknown" ||
      values.visual_relationship !== "unknown"
    ) {
      errors.push(
        "When assessment quality is insufficient_image_quality, all three relationship dimensions must be unknown.",
      );
    }
  }

  if (
    values.physical_unit_relationship === "same" &&
    values.product_model_relationship === "different"
  ) {
    errors.push(
      "Same physical unit cannot be combined with a different product model.",
    );
  }

  const trimmedRationale = values.rationale.trim();
  if (values.physical_unit_relationship === "same") {
    if (values.assessment_quality !== "sufficient") {
      errors.push("Same physical unit requires sufficient image quality.");
    }
    if (!trimmedRationale) {
      errors.push("Same physical unit requires a non-empty rationale.");
    }
    const supporting = values.evidence_codes.filter(
      (code) => code !== "insufficient_reference_evidence",
    );
    if (supporting.length === 0) {
      errors.push(
        "Same physical unit requires at least one supporting evidence code (other than insufficient reference evidence).",
      );
    }
  }

  if (values.physical_unit_relationship === "different") {
    if (values.assessment_quality !== "sufficient") {
      errors.push("Different physical unit requires sufficient image quality.");
    }
    if (!trimmedRationale) {
      errors.push("Different physical unit requires a non-empty rationale.");
    }
  }

  if (
    values.product_model_relationship === "same" ||
    values.product_model_relationship === "different"
  ) {
    if (values.assessment_quality !== "sufficient") {
      errors.push("Decided product-model relationship requires sufficient image quality.");
    }
    if (!trimmedRationale) {
      errors.push("Decided product-model relationship requires a non-empty rationale.");
    }
  }

  if (values.evidence_note.length > 1000) {
    errors.push("Evidence note must be 1,000 characters or fewer.");
  }
  if (values.rationale.length > 4000) {
    errors.push("Rationale must be 4,000 characters or fewer.");
  }
  if (values.reviewer_label.length > 100) {
    errors.push("Local reviewer label must be 100 characters or fewer.");
  }

  return errors;
}

const DEFAULT_VALUES: OntologyFormValues = {
  assessment_quality: "sufficient",
  physical_unit_relationship: "unknown",
  product_model_relationship: "unknown",
  visual_relationship: "unknown",
  evidence_codes: [],
  evidence_note: "",
  rationale: "",
  reviewer_label: "",
};

export function OntologyForm({
  initialSupersedeEventId,
  submitting,
  serverError,
  onSubmitConfirmed,
  onCancel,
}: OntologyFormProps) {
  const [values, setValues] = useState<OntologyFormValues>(DEFAULT_VALUES);
  const [validationErrors, setValidationErrors] = useState<string[]>([]);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const confirmBtnRef = useRef<HTMLButtonElement | null>(null);

  const isInsufficient = values.assessment_quality === "insufficient_image_quality";
  const derived = deriveDisplayLabels(values);

  useEffect(() => {
    if (!confirmOpen) return;
    confirmBtnRef.current?.focus();
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setConfirmOpen(false);
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [confirmOpen]);

  function handleQualityChange(next: AssessmentQuality) {
    if (next === "insufficient_image_quality") {
      setValues((prev) => ({
        ...prev,
        assessment_quality: next,
        physical_unit_relationship: "unknown",
        product_model_relationship: "unknown",
        visual_relationship: "unknown",
      }));
    } else {
      setValues((prev) => ({ ...prev, assessment_quality: next }));
    }
    setValidationErrors([]);
  }

  function toggleEvidence(code: EvidenceCode) {
    setValues((prev) => {
      const exists = prev.evidence_codes.includes(code);
      return {
        ...prev,
        evidence_codes: exists
          ? prev.evidence_codes.filter((c) => c !== code)
          : [...prev.evidence_codes, code],
      };
    });
    setValidationErrors([]);
  }

  function handleReviewBeforeSubmit(event: React.FormEvent) {
    event.preventDefault();
    const errs = validateOntologyValues(values);
    if (errs.length > 0) {
      setValidationErrors(errs);
      return;
    }
    setValidationErrors([]);
    setConfirmOpen(true);
  }

  async function handleConfirm() {
    setConfirmOpen(false);
    await onSubmitConfirmed(values);
  }

  return (
    <>
      <form onSubmit={handleReviewBeforeSubmit} className="form-grid" noValidate>
        {initialSupersedeEventId ? (
          <div className="banner banner-info" role="status">
            <strong>Recording a superseding correction</strong> for current event{" "}
            <span className="mono">{initialSupersedeEventId}</span>. The prior event
            remains permanently preserved in the audit log.
          </div>
        ) : null}

        <div className="split-2">
          <fieldset className="ontology-fieldset">
            <legend>1. Assessment quality</legend>
            <p className="form-hint">
              Can these two images support a meaningful visual comparison?
            </p>
            <div className="radio-group">
              <label className="radio-option">
                <input
                  type="radio"
                  name="assessment_quality"
                  value="sufficient"
                  checked={values.assessment_quality === "sufficient"}
                  onChange={() => handleQualityChange("sufficient")}
                />
                <span>
                  <strong>sufficient</strong> — Images allow assessment.
                </span>
              </label>
              <label className="radio-option">
                <input
                  type="radio"
                  name="assessment_quality"
                  value="insufficient_image_quality"
                  checked={isInsufficient}
                  onChange={() => handleQualityChange("insufficient_image_quality")}
                />
                <span>
                  <strong>insufficient_image_quality</strong> — Blur, occlusion, crop,
                  or lighting prevents judgment (forces all relations to unknown).
                </span>
              </label>
            </div>
          </fieldset>

          <fieldset className="ontology-fieldset">
            <legend>2. Physical-unit relationship</legend>
            <p className="form-hint">
              Do both images depict the exact same individual physical unit? Defaults to{" "}
              <code>unknown</code>.
            </p>
            <div className="radio-group">
              {(
                [
                  ["unknown", "Cannot determine individual physical unit."],
                  [
                    "same",
                    "Same individual physical unit (requires rationale + supporting evidence).",
                  ],
                  ["different", "Different physical units (requires rationale)."],
                ] as const
              ).map(([opt, help]) => (
                <label className="radio-option" key={opt}>
                  <input
                    type="radio"
                    name="physical_unit_relationship"
                    value={opt}
                    disabled={isInsufficient && opt !== "unknown"}
                    checked={values.physical_unit_relationship === opt}
                    onChange={() => {
                      setValues((prev) => ({
                        ...prev,
                        physical_unit_relationship: opt,
                      }));
                      setValidationErrors([]);
                    }}
                  />
                  <span>
                    <strong>{opt}</strong> — {help}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="ontology-fieldset">
            <legend>3. Product-model relationship</legend>
            <p className="form-hint">
              Do both images depict the same product model/type, independent of physical
              unit?
            </p>
            <div className="radio-group">
              {(
                [
                  ["unknown", "Cannot determine product model/type."],
                  ["same", "Same product model/type (requires rationale)."],
                  ["different", "Different product model/type (requires rationale)."],
                ] as const
              ).map(([opt, help]) => (
                <label className="radio-option" key={opt}>
                  <input
                    type="radio"
                    name="product_model_relationship"
                    value={opt}
                    disabled={isInsufficient && opt !== "unknown"}
                    checked={values.product_model_relationship === opt}
                    onChange={() => {
                      setValues((prev) => ({
                        ...prev,
                        product_model_relationship: opt,
                      }));
                      setValidationErrors([]);
                    }}
                  />
                  <span>
                    <strong>{opt}</strong> — {help}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="ontology-fieldset">
            <legend>4. Visual relationship</legend>
            <p className="form-hint">
              Do the images appear visually similar? Visual resemblance never implies
              physical identity.
            </p>
            <div className="radio-group">
              {(
                [
                  ["unknown", "Cannot determine visual resemblance."],
                  ["similar", "Visually similar in appearance."],
                  ["not_similar", "Clearly visually dissimilar."],
                ] as const
              ).map(([opt, help]) => (
                <label className="radio-option" key={opt}>
                  <input
                    type="radio"
                    name="visual_relationship"
                    value={opt}
                    disabled={isInsufficient && opt !== "unknown"}
                    checked={values.visual_relationship === opt}
                    onChange={() => {
                      setValues((prev) => ({
                        ...prev,
                        visual_relationship: opt,
                      }));
                      setValidationErrors([]);
                    }}
                  />
                  <span>
                    <strong>{opt}</strong> — {help}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        </div>

        {derived.badges.length > 0 ? (
          <div className="btn-row" aria-live="polite">
            <span className="form-hint">Derived display label:</span>
            {derived.badges.map((badge) => (
              <span className="badge badge-info" key={badge}>
                {badge}
              </span>
            ))}
          </div>
        ) : null}

        <fieldset className="ontology-fieldset">
          <legend>Supporting evidence codes (controlled vocabulary)</legend>
          <p className="form-hint">
            No single evidence code proves physical identity automatically; explain the
            concrete observation in the rationale below.
          </p>
          <div className="evidence-grid">
            {EVIDENCE_CODES.map((code) => (
              <label className="radio-option" key={code}>
                <input
                  type="checkbox"
                  checked={values.evidence_codes.includes(code)}
                  onChange={() => toggleEvidence(code)}
                />
                <span>{EVIDENCE_CODE_LABELS[code]}</span>
              </label>
            ))}
          </div>
          <div className="form-row" style={{ marginTop: "0.75rem" }}>
            <label htmlFor="evidence-note">Evidence note (optional, max 1,000 chars)</label>
            <input
              id="evidence-note"
              type="text"
              maxLength={1000}
              value={values.evidence_note}
              onChange={(e) =>
                setValues((prev) => ({ ...prev, evidence_note: e.target.value }))
              }
              placeholder="e.g., scratch near top-left fastener on both views"
            />
          </div>
        </fieldset>

        <div className="form-row">
          <label htmlFor="review-rationale">
            Rationale{" "}
            {values.physical_unit_relationship !== "unknown" ||
            values.product_model_relationship !== "unknown"
              ? "(required)"
              : "(optional for unknown-only assessments)"}
          </label>
          <textarea
            id="review-rationale"
            maxLength={4000}
            value={values.rationale}
            onChange={(e) => {
              setValues((prev) => ({ ...prev, rationale: e.target.value }));
              setValidationErrors([]);
            }}
            placeholder="Describe the observable details supporting this assessment. Avoid pasting personal data or local paths."
          />
        </div>

        <div className="form-row">
          <label htmlFor="reviewer-label">
            Local reviewer label (optional — unverified, no authentication in V4)
          </label>
          <input
            id="reviewer-label"
            type="text"
            maxLength={100}
            value={values.reviewer_label}
            onChange={(e) =>
              setValues((prev) => ({ ...prev, reviewer_label: e.target.value }))
            }
            placeholder="e.g., reviewer-local"
          />
          <span className="form-hint">
            Self-reported tag stored for local audit readability only; not a verified
            user identity.
          </span>
        </div>

        {validationErrors.length > 0 ? (
          <div className="banner banner-err" role="alert" aria-live="polite">
            <strong>Please fix the following before submitting:</strong>
            <ul style={{ margin: "6px 0 0 18px", padding: 0 }}>
              {validationErrors.map((err) => (
                <li key={err}>{err}</li>
              ))}
            </ul>
          </div>
        ) : null}

        {serverError ? (
          <div className="banner banner-err" role="alert">
            <strong>Submission rejected:</strong> {serverError}
          </div>
        ) : null}

        <div className="btn-row">
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting
              ? "Recording immutable event…"
              : initialSupersedeEventId
                ? "Review & confirm correction"
                : "Review & confirm assessment"}
          </button>
          {onCancel ? (
            <button className="btn" type="button" onClick={onCancel} disabled={submitting}>
              Cancel
            </button>
          ) : null}
        </div>
      </form>

      {confirmOpen ? (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-review-title"
          onClick={(e) => {
            if (e.target === e.currentTarget) setConfirmOpen(false);
          }}
        >
          <div className="modal-panel">
            <h2 id="confirm-review-title">Confirm immutable review event</h2>
            <p className="form-hint">
              This appends a permanent record to the SQLite review history. It cannot be
              edited or deleted later — only superseded by a new event. It records a human
              judgment, not automatically verified ground truth.
            </p>
            <dl className="kv-list">
              <dt>Assessment quality</dt>
              <dd className="mono">{values.assessment_quality}</dd>
              <dt>Physical unit</dt>
              <dd className="mono">{values.physical_unit_relationship}</dd>
              <dt>Product model</dt>
              <dd className="mono">{values.product_model_relationship}</dd>
              <dt>Visual relationship</dt>
              <dd className="mono">{values.visual_relationship}</dd>
              <dt>Evidence codes</dt>
              <dd>
                {values.evidence_codes.length > 0
                  ? values.evidence_codes.join(", ")
                  : "None selected"}
              </dd>
              <dt>Evidence note</dt>
              <dd>{values.evidence_note.trim() || "—"}</dd>
              <dt>Rationale</dt>
              <dd>{values.rationale.trim() || "—"}</dd>
              <dt>Local reviewer label</dt>
              <dd>{values.reviewer_label.trim() || "—"}</dd>
              {initialSupersedeEventId ? (
                <>
                  <dt>Supersedes event</dt>
                  <dd className="mono">{initialSupersedeEventId}</dd>
                </>
              ) : null}
            </dl>
            <div className="btn-row" style={{ justifyContent: "flex-end" }}>
              <button
                className="btn"
                type="button"
                onClick={() => setConfirmOpen(false)}
              >
                Back to edit
              </button>
              <button
                ref={confirmBtnRef}
                className="btn btn-primary"
                type="button"
                onClick={() => void handleConfirm()}
              >
                Confirm &amp; submit immutable event
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
