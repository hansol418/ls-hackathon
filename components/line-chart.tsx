"use client";

import { useEffect, useRef, useState } from "react";
import type { WeeklyConfirmed } from "@/lib/types";

// 부드러운 곡선 + 연한 면 + 가장 높은 지점의 말풍선(레퍼런스 "Market Value Trends" 모양). 그래프 라이브러리 없이 SVG로 그린다.
const PAD = { left: 34, right: 16, top: 38, bottom: 30 };

// 곡선이 데이터 사이에서 0 아래로 꺼지거나 위로 튀지 않게 제어점의 높이를 그래프 안쪽으로 묶는다.
function smoothPath(points: Array<[number, number]>, minY: number, maxY: number): string {
  const clampY = (y: number) => Math.min(Math.max(y, minY), maxY);
  if (points.length < 2) return "";
  let d = `M ${points[0][0]} ${points[0][1]}`;
  for (let i = 0; i < points.length - 1; i += 1) {
    const p0 = points[i - 1] ?? points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] ?? p2;
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = clampY(p1[1] + (p2[1] - p0[1]) / 6);
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = clampY(p2[1] - (p3[1] - p1[1]) / 6);
    d += ` C ${c1x} ${c1y}, ${c2x} ${c2y}, ${p2[0]} ${p2[1]}`;
  }
  return d;
}

export function LineChart({ weeks }: { weeks: WeeklyConfirmed[] }) {
  const [range, setRange] = useState<4 | 6>(6);
  // 카드가 늘어나면 그래프도 남는 높이를 채우도록 칸 크기를 재서 그 크기로 그린다(글자가 찌그러지지 않는다).
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 640, h: 240 });
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const measure = () => setSize({ w: Math.max(320, Math.round(el.clientWidth)), h: Math.max(200, Math.round(el.clientHeight)) });
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  const W = size.w;
  const H = size.h;
  const data = weeks.slice(-range);
  const max = Math.max(4, ...data.map((item) => item.confirmed));
  const top = Math.ceil(max / 4) * 4;
  const innerW = W - PAD.left - PAD.right;
  const innerH = H - PAD.top - PAD.bottom;
  const points: Array<[number, number]> = data.map((item, index) => [
    PAD.left + (data.length === 1 ? innerW / 2 : (index / (data.length - 1)) * innerW),
    PAD.top + innerH - (item.confirmed / top) * innerH,
  ]);
  const line = smoothPath(points, PAD.top, PAD.top + innerH);
  const area = points.length > 1 ? `${line} L ${points[points.length - 1][0]} ${PAD.top + innerH} L ${points[0][0]} ${PAD.top + innerH} Z` : "";
  const peakIndex = data.reduce((best, item, index) => (item.confirmed > data[best].confirmed ? index : best), 0);
  const peak = points[peakIndex];
  // 말풍선이 그래프 가장자리에서 잘리지 않게 안쪽으로 밀어 넣는다.
  const tipX = peak ? Math.min(Math.max(peak[0] - 24, 4), W - 4 - 48) : 0;
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((ratio) => ({ ratio, value: Math.round(top * ratio) }));

  return (
    <div className="flex flex-1 flex-col">
      <div className="mb-1 flex justify-end gap-1.5" role="group" aria-label="보는 기간">
        {([6, 4] as const).map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setRange(value)}
            aria-pressed={range === value}
            className={`h-7 rounded-full px-3 text-xs ${
              range === value ? "bg-accent font-medium text-on-accent" : "bg-bg text-muted hover:text-fg"
            }`}
          >
            {value}주
          </button>
        ))}
      </div>
      <div ref={box} className="relative min-h-[220px] flex-1">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`주간 확정 건수: ${data.map((item) => `${item.label} ${item.confirmed}건`).join(", ")}`}
        className="absolute inset-0 h-full w-full"
      >
        <defs>
          <linearGradient id="trend-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.22" />
            <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
          </linearGradient>
        </defs>
        {ticks.map((tick) => {
          const y = PAD.top + innerH - tick.ratio * innerH;
          return (
            <g key={tick.ratio}>
              <line x1={PAD.left} x2={W - PAD.right} y1={y} y2={y} stroke="var(--line)" strokeDasharray={tick.ratio === 0 ? undefined : "3 5"} />
              <text x={PAD.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="var(--muted)" className="num">
                {tick.value}
              </text>
            </g>
          );
        })}
        {area && <path d={area} fill="url(#trend-fill)" />}
        <path d={line} fill="none" stroke="var(--accent)" strokeWidth="3" strokeLinecap="round" />
        {points.map(([x, y], index) => (
          <circle key={data[index].label} cx={x} cy={y} r={index === peakIndex ? 5.5 : 3.5} fill="var(--surface)" stroke="var(--accent)" strokeWidth="2.5" />
        ))}
        {peak && (
          <g>
            <line x1={peak[0]} x2={peak[0]} y1={peak[1] + 8} y2={PAD.top + innerH} stroke="var(--accent)" strokeOpacity="0.35" strokeDasharray="3 4" />
            <rect x={tipX} y={peak[1] - 33} width="48" height="22" rx="7" fill="var(--fg)" />
            <text x={tipX + 24} y={peak[1] - 18} textAnchor="middle" fontSize="12" fontWeight="600" fill="var(--surface)" className="num">
              {data[peakIndex].confirmed}건
            </text>
          </g>
        )}
        {points.map(([x], index) => (
          <text key={data[index].label} x={x} y={H - 8} textAnchor="middle" fontSize="11" fill="var(--muted)" className="num">
            {data[index].label}
          </text>
        ))}
      </svg>
      </div>
    </div>
  );
}
