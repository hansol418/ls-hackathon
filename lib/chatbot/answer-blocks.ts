// 챗봇 답 글을 화면 블록으로 나눈다. Claude 답에 자주 나오는 문단·목록·표·굵게만 다루고,
// HTML로 바꾸지 않고 값으로만 넘겨 화면이 글자로 그린다(답 속 글이 태그로 실행되지 않게).
export type Span = { text: string; bold: boolean };
export type AnswerBlock =
  | { type: "paragraph"; lines: Span[][] }
  | { type: "list"; items: Span[][] }
  | { type: "table"; rows: Span[][][] };

const LIST_ITEM = /^\s*[-*]\s+/;
const TABLE_ROW = /^\s*\|.*\|\s*$/;
const TABLE_RULE = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;

export function inlineSpans(line: string): Span[] {
  const parts = line.split(/\*\*(.+?)\*\*/g);
  return parts
    .map((part, index) => ({ text: part, bold: index % 2 === 1 }))
    .filter((span) => span.text !== "");
}

function tableCells(line: string): Span[][] {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => inlineSpans(cell.trim()));
}

function kindOf(line: string): AnswerBlock["type"] | "blank" | "rule" {
  if (!line.trim()) return "blank";
  if (TABLE_RULE.test(line) && line.includes("-")) return "rule";
  if (TABLE_ROW.test(line)) return "table";
  return LIST_ITEM.test(line) ? "list" : "paragraph";
}

function append(blocks: AnswerBlock[], kind: AnswerBlock["type"], line: string) {
  const last = blocks.at(-1);
  if (kind === "table") {
    if (last?.type === "table") last.rows.push(tableCells(line));
    else blocks.push({ type: "table", rows: [tableCells(line)] });
  } else if (kind === "list") {
    const item = inlineSpans(line.replace(LIST_ITEM, ""));
    if (last?.type === "list") last.items.push(item);
    else blocks.push({ type: "list", items: [item] });
  } else if (last?.type === "paragraph") {
    last.lines.push(inlineSpans(line));
  } else {
    blocks.push({ type: "paragraph", lines: [inlineSpans(line)] });
  }
}

export function answerBlocks(answer: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  let previous: string = "blank";
  for (const line of answer.split(/\r?\n/)) {
    const kind = kindOf(line);
    if (kind === "rule") continue;
    if (kind === "blank") {
      previous = "blank";
      continue;
    }
    // 빈 줄 뒤의 문단은 새 문단이다(같은 종류라도 이어 붙이지 않는다)
    if (previous === "blank" && kind === "paragraph" && blocks.at(-1)?.type === "paragraph") {
      blocks.push({ type: "paragraph", lines: [inlineSpans(line)] });
    } else {
      append(blocks, kind, line);
    }
    previous = kind;
  }
  return blocks;
}
