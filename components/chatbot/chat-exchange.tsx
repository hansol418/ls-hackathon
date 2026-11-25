import { answerBlocks, type AnswerBlock, type Span } from "@/lib/chatbot/answer-blocks";
import { sourceLabel, stepLabel, type ChatReply } from "@/lib/chatbot/chat-rules";

export type Entry =
  | { kind: "exchange"; id: number; question: string; reply?: ChatReply; error?: string }
  | { kind: "note"; id: number; text: string };

// 질문 하나와 그 답(또는 오류). 답 글은 블록으로 나눠 글자로만 그린다(HTML로 넣지 않는다).
export function ChatExchange({ entry }: { entry: Entry }) {
  if (entry.kind === "note") return <p className="chatbot-msg chatbot-note">{entry.text}</p>;
  const { reply, error } = entry;
  return (
    <>
      <p className="chatbot-msg chatbot-user">{entry.question}</p>
      {error && <p className="chatbot-msg chatbot-error" role="alert">{error}</p>}
      {reply && (
        <div className="chatbot-msg chatbot-bot">
          {answerBlocks(reply.answer).map((block, index) => <Block key={index} block={block} />)}
          {reply.sources.length > 0 && (
            <ul className="chatbot-sources" aria-label="근거">
              <li className="chatbot-sources-title" aria-hidden="true">근거</li>
              {reply.sources.map((source) => {
                const label = sourceLabel(source);
                return <li key={label} className="chatbot-source" translate="no">{label}</li>;
              })}
            </ul>
          )}
          {reply.steps.length > 0 && (
            <details className="chatbot-steps">
              <summary>어떻게 찾았나 ({reply.steps.length}단계)</summary>
              <ol translate="no">{reply.steps.map((step, index) => <li key={index}>{stepLabel(step)}</li>)}</ol>
            </details>
          )}
        </div>
      )}
    </>
  );
}

function Spans({ spans }: { spans: Span[] }) {
  return spans.map((span, index) => (span.bold ? <strong key={index}>{span.text}</strong> : <span key={index}>{span.text}</span>));
}

function Block({ block }: { block: AnswerBlock }) {
  if (block.type === "list") {
    return <ul className="chatbot-list">{block.items.map((item, index) => <li key={index}><Spans spans={item} /></li>)}</ul>;
  }
  if (block.type === "table") {
    const [head, ...rows] = block.rows;
    return (
      <div className="chatbot-table-wrap">
        <table className="chatbot-table">
          <thead><tr>{head.map((cell, index) => <th key={index} scope="col"><Spans spans={cell} /></th>)}</tr></thead>
          <tbody>
            {rows.map((row, r) => <tr key={r}>{row.map((cell, c) => <td key={c}><Spans spans={cell} /></td>)}</tr>)}
          </tbody>
        </table>
      </div>
    );
  }
  return (
    <p>
      {block.lines.map((line, index) => (
        <span key={index}>{index > 0 && <br />}<Spans spans={line} /></span>
      ))}
    </p>
  );
}
