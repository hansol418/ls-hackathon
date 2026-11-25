"use client";

import { useEffect, useRef, type ReactNode } from "react";

// 모달 창의 공통 틀. <dialog>를 쓰면 Esc로 닫기와 키보드 포커스 가두기를 브라우저가 해 준다.
export function DialogFrame({
  open,
  onClose,
  title,
  children,
  width = 480,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  width?: number;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      aria-label={title}
      style={{ width: `min(94vw, ${width}px)` }}
      className="m-auto rounded-lg border border-line bg-surface p-0 text-fg"
    >
      <div className="space-y-4 p-5">
        <h2 className="text-[15px] font-semibold">{title}</h2>
        {open && children}
      </div>
    </dialog>
  );
}

export function DialogButtons({
  onCancel,
  submitLabel,
  disabled,
  danger,
}: {
  onCancel: () => void;
  submitLabel: string;
  disabled?: boolean;
  danger?: boolean;
}) {
  return (
    <div className="flex justify-end gap-2 pt-1">
      <button type="button" onClick={onCancel} className="h-10 rounded-md border border-line px-4 hover:bg-bg">
        취소
      </button>
      <button
        type="submit"
        disabled={disabled}
        className={`h-10 rounded-md px-4 font-medium text-on-accent hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40 ${
          danger ? "bg-danger" : "bg-accent"
        }`}
      >
        {submitLabel}
      </button>
    </div>
  );
}
