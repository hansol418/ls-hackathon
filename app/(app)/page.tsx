import { ResearcherHome } from "@/components/researcher-home";
import { RoleHome } from "@/components/role-home";

export default function HomePage() {
  return <RoleHome researcher={<ResearcherHome />} />;
}
