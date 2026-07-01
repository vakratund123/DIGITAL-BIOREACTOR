import { Hero } from "@/components/features/home/Hero";
import { Pillars } from "@/components/features/home/Pillars";
import { TrustBadges } from "@/components/features/home/TrustBadges";

export default function Home() {
  return (
    <div className="flex flex-col min-h-screen">
      <Hero />
      <Pillars />
      <TrustBadges />
    </div>
  );
}
