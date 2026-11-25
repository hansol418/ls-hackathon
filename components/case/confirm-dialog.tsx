"use client";

import { useState, type FormEvent } from "react";
import type { ConfirmedVerdict, MissingCondition, Reason, Requirement } from "@/lib/types";
import { customMissing, formatMissingCondition } from "@/lib/missing-condition";
import { CONFIRMED_LABEL, PARTIAL_REASONS, REASON_LABEL } from "@/lib/case-state";
import { DialogButtons, DialogFrame } from "../dialog-frame";
import { VerdictBadge } from "../verdict";

export interface ConfirmInput {
  verdict: ConfirmedVerdict;
  reasons: Reason[];
  missing: MissingCondition[];
  note: string;
}

const CHOICES: ConfirmedVerdict[] = ["satisfied", "partial", "missing"];

function ConfirmForm({
  requirement,
  onCancel,
  onSubmit,
}: {
  requirement: Requirement;
  onCancel: () => void;
  onSubmit: (input: ConfirmInput) => void;
}) {
  // 확인 필요는 그대로 확정할 수 없다. 연구원이 근거를 보고 셋 중 하나를 고른다.
  const initial = requirement.verdict === "needs_review" ? undefined : requirement.verdict;
  const [verdict, setVerdict] = useState<ConfirmedVerdict | undefined>(initial);
  const [reasons, setReasons] = useState<Reason[]>(
    requirement.verdict === "partial" ? requirement.reasons : [],
  );
  const [checkedMissing, setCheckedMissing] = useState<string[]>(requirement.missing.map(formatMissingCondition));
  const [extraMissing, setExtraMissing] = useState("");
  const [note, setNote] = useState("");

  const needsReasons = verdict === "partial";
  const invalid = !verdict || (needsReasons && reasons.length === 0);

  function toggle<T>(list: T[], value: T): T[] {
    return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!verdict) return;
    // 고른 항목은 엔진이 낸 모양 그대로 저장하고, 직접 적은 것만 목록형 한 칸으로 저장한다.
    const missing: MissingCondition[] =
      verdict === "satisfied" ? [] : requirement.missing.filter((item) => checkedMissing.includes(formatMissingCondition(item)));
    if (extraMissing.trim() && verdict !== "satisfied") missing.push(customMissing(extraMissing.trim()));
    onSubmit({ verdict, reasons: needsReasons ? reasons : [], missing, note: note.trim() });
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-semibold">{requirement.id}</span>
        <span className="text-muted">AI·규칙 판정</span>
        <VerdictBadge verdict={requirement.verdict} />
      </div>
      <p className="text-sm">{requirement.text}</p>
      {requirement.verdict === "needs_review" && (
        <p className="rounded-md bg-bg p-3 text-sm text-muted">
          확인 필요는 그대로 확정할 수 없어요. 근거를 보고 충족, 부분 검증, 누락 중 하나를 골라 주세요.
        </p>
      )}

      <fieldset>
        <legend className="mb-1 text-xs text-muted">확정 판정</legend>
        <div className="grid grid-cols-3 gap-2">
          {CHOICES.map((choice) => (
            <label
              key={choice}
              className={`flex h-10 cursor-pointer items-center justify-center rounded-md border text-sm ${
                verdict === choice ? "border-accent bg-accent-soft font-medium text-accent" : "border-line"
              }`}
            >
              <input
                type="radio"
                name="verdict"
                checked={verdict === choice}
                onChange={() => setVerdict(choice)}
                className="sr-only"
              />
              {CONFIRMED_LABEL[choice]}
            </label>
          ))}
        </div>
      </fieldset>

      {needsReasons && (
        <fieldset>
          <legend className="mb-1 text-xs text-muted">이유 (하나 이상)</legend>
          <div className="grid grid-cols-2 gap-2">
            {PARTIAL_REASONS.map((reason) => (
              <label key={reason} className="flex min-h-10 items-center gap-2 rounded-md border border-line px-3">
                <input
                  type="checkbox"
                  checked={reasons.includes(reason)}
                  onChange={() => setReasons((prev) => toggle(prev, reason))}
                />
                {REASON_LABEL[reason]}
              </label>
            ))}
          </div>
        </fieldset>
      )}

      {verdict && verdict !== "satisfied" && (
        <fieldset>
          <legend className="mb-1 text-xs text-muted">빠진 조건</legend>
          <div className="space-y-1">
            {requirement.missing.map((item) => {
              const label = formatMissingCondition(item);
              return (
                <label key={label} className="flex items-start gap-2">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={checkedMissing.includes(label)}
                    onChange={() => setCheckedMissing((prev) => toggle(prev, label))}
                  />
                  {label}
                </label>
              );
            })}
          </div>
          <input
            value={extraMissing}
            onChange={(event) => setExtraMissing(event.target.value)}
            placeholder="빠진 조건 직접 적기"
            className="mt-2 h-10 w-full rounded-md border border-line bg-bg px-3"
          />
        </fieldset>
      )}

      <label className="block text-xs text-muted">
        메모 (선택)
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          rows={2}
          className="mt-1 w-full rounded-md border border-line bg-bg p-2 text-fg"
        />
      </label>

      <DialogButtons onCancel={onCancel} submitLabel="판정 확정" disabled={invalid} />
    </form>
  );
}

// REV-02c-M1: 판정 수정·확정. AI 원본은 그대로 두고, 고친 값은 확정 이력에 새로 쌓인다.
export function ConfirmDialog({
  requirement,
  onClose,
  onSubmit,
}: {
  requirement?: Requirement;
  onClose: () => void;
  onSubmit: (input: ConfirmInput) => void;
}) {
  return (
    <DialogFrame open={!!requirement} onClose={onClose} title="판정 확정" width={520}>
      {requirement && (
        <ConfirmForm key={requirement.id} requirement={requirement} onCancel={onClose} onSubmit={onSubmit} />
      )}
    </DialogFrame>
  );
}
