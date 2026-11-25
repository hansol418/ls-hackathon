import { APP_NAME } from "@/lib/app-name";
import { CriteriaView } from "@/components/criteria-view";

export const metadata = { title: `판정 기준표 · ${APP_NAME}` };

export default function CriteriaPage() {
  return <CriteriaView />;
}
