"use client";

import { useEffect, useRef, useState, type DragEvent } from "react";

// 문서 올리기 영역(IA REV-02a·02b, PRD F-03). 레퍼런스(eBay·PatternFly 업로드): 지원 형식과 크기를 영역 안에 적고,
// 끌어다 놓기와 "파일 선택" 둘 다 되고, 파일마다 상태와 구체적인 이유를 보인다. 예시 화면이라 실제로 올리지는 않고
// 형식과 용량만 이 자리에서 검사한다.
const SUPPORTED = [".xlsx", ".docx", ".pdf"];
const TOTAL_LIMIT_MB = 20; // 파일은 보관함에 올리고 서버가 읽는다(보관함 한도는 파일 하나 50 MB). 분석 함수 메모리·시간을 생각해 합계를 20 MB로 둔다

export type FileState = "ok" | "warn" | "error";

export interface UploadedFile {
  name: string;
  sizeMb: number;
  state: FileState;
  message: string; // 상태 이유와 해결 방법
}

const STATE_META: Record<FileState, { mark: string; label: string; color: string }> = {
  ok: { mark: "●", label: "읽을 수 있음", color: "var(--ok-fg)" },
  warn: { mark: "▲", label: "확인 필요", color: "var(--partial-fg)" },
  error: { mark: "✕", label: "못 읽음", color: "var(--missing-fg)" },
};

function inspect(file: File): UploadedFile {
  const sizeMb = Math.round((file.size / (1024 * 1024)) * 10) / 10;
  const lower = file.name.toLowerCase();
  if (lower.endsWith(".hwp") || lower.endsWith(".hwpx")) {
    return {
      name: file.name,
      sizeMb,
      state: "error",
      message: "한글(.hwp) 문서는 읽지 못해요. Word(.docx)나 PDF로 저장해서 올려 주세요.",
    };
  }
  if (!SUPPORTED.some((ext) => lower.endsWith(ext))) {
    return {
      name: file.name,
      sizeMb,
      state: "error",
      message: "지원하지 않는 형식이에요. Excel(.xlsx), Word(.docx), 글자가 있는 PDF만 올릴 수 있어요.",
    };
  }
  if (lower.endsWith(".pdf")) {
    return {
      name: file.name,
      sizeMb,
      state: "warn",
      message: "스캔한 PDF는 글자를 읽지 못해요(읽은 뒤 이유와 함께 알려 줘요). 글자가 선택되는 PDF인지 확인해 주세요.",
    };
  }
  return { name: file.name, sizeMb, state: "ok", message: "형식이 맞아요. 올리면 읽기를 시작해요." };
}

export function UploadZone({
  title,
  hint,
  initial = [],
  onReady,
  onFiles,
}: {
  title: string;
  hint: string;
  initial?: UploadedFile[];
  onReady?: (ready: boolean) => void; // 읽을 수 있는 파일이 있고 오류가 없을 때 true
  onFiles?: (files: File[]) => void; // 실제로 올릴 파일(읽을 수 있을 때만, 아니면 빈 목록)
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [files, setFiles] = useState<UploadedFile[]>(initial);
  const [raw, setRaw] = useState<File[]>([]); // files와 같은 순서의 실제 파일(예시 initial에는 없다)
  const [dragging, setDragging] = useState(false);

  function add(list: FileList | null) {
    if (!list || list.length === 0) return;
    // FileList는 입력 칸을 비우면 같이 비므로(onChange에서 value = "") 바로 배열로 복사해 둔다
    const added = Array.from(list);
    setFiles((prev) => [...prev, ...added.map(inspect)]);
    setRaw((prev) => [...prev, ...added]);
  }

  function onDrop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    add(event.dataTransfer.files);
  }

  const total = Math.round(files.reduce((sum, file) => sum + file.sizeMb, 0) * 10) / 10;
  const overLimit = total > TOTAL_LIMIT_MB;
  const errors = files.filter((file) => file.state === "error").length + (overLimit ? 1 : 0);
  const ready = files.length > 0 && errors === 0;
  useEffect(() => {
    onReady?.(ready);
  }, [ready, onReady]);
  useEffect(() => {
    onFiles?.(ready ? raw : []);
  }, [ready, raw, onFiles]);

  return (
    <section className="card p-4">
      <h2 className="text-[15px] font-semibold">{title}</h2>
      <p className="mt-0.5 text-xs text-muted">{hint}</p>

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`mt-3 flex flex-col items-center gap-2 rounded-lg border-2 border-dashed px-4 py-6 text-center ${
          dragging ? "border-accent bg-accent-soft" : "border-line bg-bg"
        }`}
      >
        <p className="text-sm">파일을 여기에 끌어다 놓거나</p>
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="h-10 rounded-md border border-line bg-surface px-4 text-[13px] font-medium hover:border-accent"
        >
          파일 선택
        </button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept={SUPPORTED.join(",")}
          className="sr-only"
          aria-label={`${title} 파일 선택`}
          onChange={(event) => {
            add(event.target.files);
            event.target.value = "";
          }}
        />
        <p className="text-xs text-muted">
          Excel · Word · 글자가 있는 PDF, 파일 합계 {TOTAL_LIMIT_MB} MB까지
        </p>
      </div>

      {files.length > 0 && (
        <ul className="mt-3 divide-y divide-line rounded-md border border-line">
          {files.map((file, index) => {
            const meta = STATE_META[file.state];
            return (
              <li key={`${file.name}-${index}`} className="flex items-start gap-3 px-3 py-2">
                <span aria-hidden="true" className="mt-0.5 w-4 shrink-0 text-center text-xs" style={{ color: meta.color }}>
                  {meta.mark}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[13px] font-medium">{file.name}</p>
                  <p className="text-xs" style={{ color: file.state === "ok" ? undefined : meta.color }}>
                    <span className="font-medium">{meta.label}</span> · {file.message}
                  </p>
                </div>
                <span className="num shrink-0 text-xs text-muted">{file.sizeMb} MB</span>
                <button
                  type="button"
                  onClick={() => {
                    setFiles((prev) => prev.filter((_, i) => i !== index));
                    setRaw((prev) => prev.filter((_, i) => i !== index - (files.length - prev.length)));
                  }}
                  aria-label={`${file.name} 빼기`}
                  className="shrink-0 rounded px-1.5 text-xs text-muted hover:bg-bg hover:text-fg"
                >
                  빼기
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {files.length > 0 && (
        <p className="num mt-2 text-xs" style={{ color: overLimit ? "var(--missing-fg)" : "var(--muted)" }}>
          합계 {total} MB / {TOTAL_LIMIT_MB} MB
          {overLimit ? " · 용량을 넘었어요. 일부 파일을 빼거나 나눠서 올려 주세요." : ""}
        </p>
      )}
      {errors > 0 && (
        <p role="alert" className="mt-2 rounded-md bg-[var(--missing-bg)] p-2 text-xs text-[var(--missing-fg)]">
          ✕ 읽지 못하는 파일이 {errors}건 있어요. 이유를 확인하고 고쳐서 다시 올려 주세요. 이 문제가 남아 있으면 대조를 시작할 수 없어요.
        </p>
      )}
    </section>
  );
}
