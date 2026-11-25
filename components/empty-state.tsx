import type { ReactNode } from "react";

// 빈 상태(레퍼런스: AWS·Cloudscape·NN/g). 틀은 그대로 두고 "왜 비어 있는지"와 "무엇을 하면 되는지"를 함께 알린다.
// 데이터가 없는 것(빈 상태)과 불러오지 못한 것(오류 상태)은 모양과 문구를 다르게 쓴다.
export function EmptyState({
  title,
  description,
  icon,
  action,
}: {
  title: string;
  description: string;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-line bg-surface px-6 py-12 text-center">
      <span aria-hidden="true" className="flex h-11 w-11 items-center justify-center rounded-full bg-accent-soft text-accent">
        {icon ?? "∅"}
      </span>
      <p className="text-[15px] font-semibold">{title}</p>
      <p className="max-w-md text-sm text-muted">{description}</p>
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}
