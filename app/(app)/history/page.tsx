import { APP_NAME } from "@/lib/app-name";
import { HistoryView } from "@/components/history-view";
import { ResearcherOnly } from "@/components/researcher-only";

export const metadata = { title: `확정 이력 · ${APP_NAME}` };

export default function HistoryPage() {
  return (
    <ResearcherOnly>
      <HistoryView />
    </ResearcherOnly>
  );
}
