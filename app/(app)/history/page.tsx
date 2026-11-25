import { APP_NAME } from "@/lib/app-name";
import { HistoryView } from "@/components/history-view";

export const metadata = { title: `확정 이력 · ${APP_NAME}` };

export default function HistoryPage() {
  return <HistoryView />;
}
