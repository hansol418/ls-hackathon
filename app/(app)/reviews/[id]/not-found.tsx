import Link from "next/link";
import { PageHeader } from "@/components/card";

// 화면 틀(메뉴·챗봇) 안에서 보이는 "검토 건 없음". 기본 404는 틀 밖이라 메뉴로 돌아갈 길이 없다.
// 저장된 검토 건(DB 번호) 화면은 아직 예시 데이터만 읽으므로 여기로 온다. 이때도 오른쪽 아래 챗봇은 그 검토 건으로 답한다.
export default function CaseNotFound() {
  return (
    <>
      <PageHeader title="검토 건을 화면에 열지 못했어요" description="예시 목록에 없는 검토 건이에요. 저장된 검토 건 화면은 연결 중이에요." />
      <p className="rounded-lg border border-dashed border-line bg-surface p-8 text-center text-muted">
        검토 건 목록에서 다시 골라 주세요.{" "}
        <Link href="/reviews" className="font-medium text-accent underline">
          검토 건 목록으로
        </Link>
      </p>
    </>
  );
}
