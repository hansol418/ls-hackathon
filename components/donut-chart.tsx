import Link from "next/link";
import type { ReactNode } from "react";
import type { VerdictCounts } from "@/lib/types";
import { VERDICT_ORDER, totalOf } from "@/lib/mock-data";
import { VERDICT_META } from "./verdict";

const SIZE = 190;
const STROKE = 24;
const RADIUS = (SIZE - STROKE) / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

// 판정 4종 도넛. 색만으로 구분하지 않도록 옆 범례에 이름과 건수를 함께 적는다. 범례 줄을 누르면 그 판정이 있는 검토 건 목록으로 간다.
export function DonutChart({ counts, linkable = true }: { counts: VerdictCounts; linkable?: boolean }) {
  const total = totalOf(counts);
  let offset = 0;

  return (
    <div className="flex w-full flex-col items-center gap-6">
      <div className="relative shrink-0" style={{ width: SIZE, height: SIZE }}>
        <svg
          width={SIZE}
          height={SIZE}
          viewBox={`0 0 ${SIZE} ${SIZE}`}
          role="img"
          aria-label={`전체 ${total}건: ${VERDICT_ORDER.map(
            (key) => `${VERDICT_META[key].label} ${counts[key]}건`,
          ).join(", ")}`}
        >
          <circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            fill="none"
            stroke="var(--line)"
            strokeWidth={STROKE}
          />
          {total > 0 &&
            VERDICT_ORDER.map((key) => {
              const length = (counts[key] / total) * CIRCUMFERENCE;
              const segment = (
                <circle
                  key={key}
                  cx={SIZE / 2}
                  cy={SIZE / 2}
                  r={RADIUS}
                  fill="none"
                  stroke={VERDICT_META[key].bar}
                  strokeWidth={STROKE}
                  strokeDasharray={`${length} ${CIRCUMFERENCE - length}`}
                  strokeDashoffset={-offset}
                  transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
                />
              );
              offset += length;
              return segment;
            })}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="num text-[28px] font-semibold leading-none">{total}</span>
          <span className="mt-1 text-xs text-muted">전체 요구사항</span>
        </div>
      </div>

      <ul className="w-full space-y-1">
        {VERDICT_ORDER.map((key) => {
          const meta = VERDICT_META[key];
          const percent = total === 0 ? 0 : Math.round((counts[key] / total) * 100);
          return (
            <li key={key}>
              <Row linkable={linkable} href={`/reviews?verdict=${key}`}>
                <span className="flex items-center justify-between gap-3">
                  <span
                    className="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium"
                    style={{ color: meta.fg, background: meta.bg }}
                  >
                    {meta.icon}
                    {meta.label}
                  </span>
                  <span className="num text-sm">
                    <strong className="text-lg font-semibold">{counts[key]}건</strong>
                    <span className="ml-2 text-muted">{percent}%</span>
                  </span>
                </span>
                <span aria-hidden="true" className="mt-2 block h-1.5 overflow-hidden rounded-full bg-line">
                  <span className="block h-full rounded-full" style={{ width: `${percent}%`, background: meta.bar }} />
                </span>
              </Row>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// 관리자는 남의 검토 건 목록으로 갈 수 없으므로 링크 없이 줄만 보여 준다.
function Row({ linkable, href, children }: { linkable: boolean; href: string; children: ReactNode }) {
  const cls = "-mx-3 block rounded-lg px-3 py-2";
  return linkable ? (
    <Link href={href} className={`${cls} hover:bg-bg`}>
      {children}
    </Link>
  ) : (
    <div className={cls}>{children}</div>
  );
}
