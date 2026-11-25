"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import type { CaseKind } from "@/lib/types";

export interface NewCaseInput {
  title: string;
  kind: CaseKind;
  baseProduct?: string;
}

// REV-01-M1: 새 검토 건 만들기. 종류(가 / 나)를 먼저 고르고, (나)면 기반 제품 이름을 적는다.
export function NewCaseDialog({
  open,
  onClose,
  onCreate,
}: {
  open: boolean;
  onClose: () => void;
  onCreate: (input: NewCaseInput) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState<CaseKind>("carry_over");
  const [baseProduct, setBaseProduct] = useState("");

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  function submit(event: FormEvent) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) return;
    onCreate({
      title: trimmed,
      kind,
      baseProduct: kind === "carry_over" ? baseProduct.trim() || undefined : undefined,
    });
    setTitle("");
    setBaseProduct("");
  }

  const fieldClass = "mt-1 h-10 w-full rounded-md border border-line bg-bg px-3 text-fg";

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      aria-labelledby="new-case-title"
      className="m-auto w-[min(92vw,480px)] rounded-lg border border-line bg-surface p-0 text-fg"
    >
      <form onSubmit={submit} className="space-y-4 p-5">
        <h2 id="new-case-title" className="text-[15px] font-semibold">
          새 검토 건
        </h2>

        <fieldset>
          <legend className="text-xs text-muted">종류</legend>
          <div className="mt-1 grid gap-2 sm:grid-cols-2">
            {(
              [
                ["carry_over", "(나) 기존 결과 재사용", "새 고객 요구 ↔ 기반 제품의 기존 시험 결과"],
                ["same_project", "(가) 같은 프로젝트", "요구 문서 ↔ 그 프로젝트의 시험 문서"],
              ] as const
            ).map(([value, label, hint]) => (
              <label
                key={value}
                className={`cursor-pointer rounded-md border p-3 ${
                  kind === value ? "border-accent bg-accent-soft" : "border-line"
                }`}
              >
                <input
                  type="radio"
                  name="kind"
                  value={value}
                  checked={kind === value}
                  onChange={() => setKind(value)}
                  className="sr-only"
                />
                <span className="block font-medium">{label}</span>
                <span className="mt-0.5 block text-xs text-muted">{hint}</span>
              </label>
            ))}
          </div>
        </fieldset>

        <label className="block text-xs text-muted">
          검토 건 이름
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            placeholder="예: 고객 A 신규 요구"
            className={fieldClass}
          />
        </label>

        {kind === "carry_over" && (
          <label className="block text-xs text-muted">
            기반 제품 이름
            <input
              value={baseProduct}
              onChange={(event) => setBaseProduct(event.target.value)}
              placeholder="기존 시험 결과가 있는 제품"
              className={fieldClass}
            />
          </label>
        )}

        <div className="flex justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={onClose}
            className="h-10 rounded-md border border-line px-4 hover:bg-bg"
          >
            취소
          </button>
          <button
            type="submit"
            className="h-10 rounded-md bg-accent px-4 font-medium text-on-accent hover:opacity-90"
          >
            만들기
          </button>
        </div>
      </form>
    </dialog>
  );
}
