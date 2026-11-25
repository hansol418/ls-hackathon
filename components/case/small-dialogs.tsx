"use client";

import { useState, type FormEvent } from "react";
import type { Requirement } from "@/lib/types";
import { BULK_EXCLUDE_LABEL } from "@/lib/case-state";
import { DialogButtons, DialogFrame } from "../dialog-frame";

// REV-02c-M2: 일괄 확정 확인. 판정만 확정하고, 근거가 약한 충족은 빠진 이유와 함께 보여 준다.
export function BulkDialog({
  open,
  eligible,
  excluded,
  onClose,
  onConfirm,
}: {
  open: boolean;
  eligible: Requirement[];
  excluded: Requirement[];
  onClose: () => void;
  onConfirm: () => void;
}) {
  return (
    <DialogFrame open={open} onClose={onClose} title="충족 일괄 확정" width={560}>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          onConfirm();
        }}
        className="space-y-4"
      >
        <p className="text-sm">
          <strong className="num">{eligible.length}건</strong>의 판정을 <strong>충족</strong>으로 확정해요. 재사용 인정은
          건드리지 않아요(항목마다 따로 적어요).
        </p>
        <ul className="max-h-32 space-y-1 overflow-y-auto rounded-md bg-bg p-3 text-[13px]">
          {eligible.length === 0 && <li className="text-muted">일괄로 확정할 충족이 없어요.</li>}
          {eligible.map((item) => (
            <li key={item.id}>
              <span className="font-medium">{item.id}</span> {item.text}
            </li>
          ))}
        </ul>

        {excluded.length > 0 && (
          <div>
            <p className="mb-1 text-sm font-medium">{excluded.length}건은 근거가 약해 일괄에서 뺐어요. 개별로 확인하세요.</p>
            <ul className="space-y-1 rounded-md border border-line p-3 text-[13px]">
              {excluded.map((item) => (
                <li key={item.id}>
                  <span className="font-medium">{item.id}</span> {item.text}
                  <span className="block text-xs text-muted">
                    {item.bulkExclude.map((reason) => BULK_EXCLUDE_LABEL[reason]).join(", ")}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <DialogButtons onCancel={onClose} submitLabel="일괄 확정" disabled={eligible.length === 0} />
      </form>
    </DialogFrame>
  );
}

function ReopenForm({ onCancel, onSubmit }: { onCancel: () => void; onSubmit: (note: string) => void }) {
  const [note, setNote] = useState("");
  function submit(event: FormEvent) {
    event.preventDefault();
    if (note.trim()) onSubmit(note.trim());
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-sm text-muted">
        다시 열면 새 확정 이력이 생겨요. 이전 확정과 AI 원본은 지워지지 않아요. 다시 분석이 필요하면 새 문서를 올리고
        &quot;다시 분석&quot;을 눌러 주세요(다시 분석하면 재사용 인정 값은 미입력으로 돌아가요).
      </p>
      <label className="block text-xs text-muted">
        다시 여는 이유 (필수)
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          rows={3}
          required
          placeholder="예: 고객 사양 Rev.D로 온도 범위 변경"
          className="mt-1 w-full rounded-md border border-line bg-bg p-2 text-fg"
        />
      </label>
      <DialogButtons onCancel={onCancel} submitLabel="다시 검토 열기" disabled={!note.trim()} />
    </form>
  );
}

// REV-02e: 다시 검토 열기. 이유는 필수다(ERD 확정 이력 `reopened` 행의 note).
export function ReopenDialog({
  requirement,
  onClose,
  onSubmit,
}: {
  requirement?: Requirement;
  onClose: () => void;
  onSubmit: (note: string) => void;
}) {
  return (
    <DialogFrame open={!!requirement} onClose={onClose} title={`${requirement?.id ?? ""} 다시 검토 열기`}>
      {requirement && <ReopenForm key={requirement.id} onCancel={onClose} onSubmit={onSubmit} />}
    </DialogFrame>
  );
}

function RequirementForm({
  initial,
  onCancel,
  onSubmit,
}: {
  initial: string;
  onCancel: () => void;
  onSubmit: (text: string) => void;
}) {
  const [text, setText] = useState(initial);
  function submit(event: FormEvent) {
    event.preventDefault();
    if (text.trim()) onSubmit(text.trim());
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block text-xs text-muted">
        요구사항 내용
        <textarea
          value={text}
          onChange={(event) => setText(event.target.value)}
          rows={3}
          required
          className="mt-1 w-full rounded-md border border-line bg-bg p-2 text-fg"
        />
      </label>
      <DialogButtons onCancel={onCancel} submitLabel={initial ? "수정본 저장" : "추가"} disabled={!text.trim()} />
    </form>
  );
}

// REV-02a: 요구사항 추가·수정. AI가 뽑은 원본은 보존하고, 연구원이 고친 것은 새 행으로 남긴다.
export function RequirementDialog({
  mode,
  initial,
  onClose,
  onSubmit,
}: {
  mode: "add" | "edit" | null;
  initial: string;
  onClose: () => void;
  onSubmit: (text: string) => void;
}) {
  return (
    <DialogFrame open={mode !== null} onClose={onClose} title={mode === "edit" ? "요구사항 수정" : "요구사항 추가"}>
      {mode && <RequirementForm initial={initial} onCancel={onClose} onSubmit={onSubmit} />}
    </DialogFrame>
  );
}
