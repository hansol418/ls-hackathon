import { APP_NAME } from "@/lib/app-name";
import { MembersView } from "@/components/members-view";

export const metadata = { title: `구성원 · ${APP_NAME}` };

export default function MembersPage() {
  return <MembersView />;
}
