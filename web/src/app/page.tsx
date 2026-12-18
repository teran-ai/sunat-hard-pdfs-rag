import { Overview } from "@/features/overview";
import { getSiteData } from "@/shared/data";

export default function HomePage() {
  return <Overview data={getSiteData()} />;
}
