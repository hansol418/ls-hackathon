// 이음 로고. 두 개의 고리가 서로 걸려 있는 모양으로 "요구와 시험을 잇는다"를 나타낸다(모양 두 개 + 연결, 작게 써도 읽힌다).
// tone="brand"는 파란 바탕에 흰 고리, tone="light"는 흰 바탕에 파란 고리(어두운 면 위에서 쓴다).
export function LogoMark({ size = 28, tone = "brand" }: { size?: number; tone?: "brand" | "light" }) {
  const tile = tone === "brand" ? "var(--accent)" : "#FFFFFF";
  const link = tone === "brand" ? "var(--on-accent)" : "#0D8585";
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" role="img" aria-label="이음 로고" className="shrink-0">
      <rect width="32" height="32" rx="8" fill={tile} />
      <g fill="none" stroke={link} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
        <rect x="6" y="8.5" width="14" height="8.5" rx="4.25" />
        <rect x="12" y="15" width="14" height="8.5" rx="4.25" />
      </g>
    </svg>
  );
}
