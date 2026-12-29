export interface IndexStatusBadgeProps {
  status: string;
}

export function IndexStatusBadge({ status }: IndexStatusBadgeProps) {
  if (status === "ready") {
    return <span className="badge badge-ok">Index ready</span>;
  }
  if (status === "stale") {
    return <span className="badge badge-warn">Index stale</span>;
  }
  if (status === "missing") {
    return <span className="badge badge-neutral">Index missing</span>;
  }
  return <span className="badge badge-err">Index {status}</span>;
}

export interface ReviewRelationBadgesProps {
  physicalUnit: string;
  productModel: string;
  visual: string;
  quality: string;
}

export function ReviewRelationBadges({
  physicalUnit,
  productModel,
  visual,
  quality,
}: ReviewRelationBadgesProps) {
  const unitTone =
    physicalUnit === "same"
      ? "badge-info"
      : physicalUnit === "different"
        ? "badge-neutral"
        : "badge-neutral";
  return (
    <span className="btn-row" style={{ gap: "4px" }}>
      <span className={`badge ${unitTone}`}>Unit: {physicalUnit}</span>
      <span className="badge badge-neutral">Model: {productModel}</span>
      <span className="badge badge-neutral">Visual: {visual}</span>
      <span
        className={`badge ${quality === "sufficient" ? "badge-ok" : "badge-warn"}`}
      >
        {quality === "sufficient" ? "Quality: sufficient" : "Insufficient quality"}
      </span>
    </span>
  );
}
