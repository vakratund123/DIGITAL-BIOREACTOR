"use client";

import Link from "next/link";
import { Lock } from "lucide-react";
import { Button } from "@/components/ui/button";

export function AdvisoryCTA() {
    return (
        <section className="py-24 bg-zinc-950 text-white relative overflow-hidden border-y border-white/10">
            {/* Background Pattern */}
            <div className="absolute inset-0 opacity-10" style={{ backgroundImage: "radial-gradient(#444 1px, transparent 1px)", backgroundSize: "20px 20px" }}></div>

            <div className="max-w-4xl mx-auto px-4 text-center relative z-10">
                <div className="inline-flex items-center justify-center p-3 bg-white/5 rounded-full mb-8 border border-white/10">
                    <Lock className="w-5 h-5 text-white mr-2" />
                    <span className="text-sm font-mono tracking-widest uppercase text-white">For Accredited Investors Only</span>
                </div>

                <h2 className="text-4xl md:text-5xl font-bold tracking-tighter mb-6">
                    Exponential Preparation Advisory
                </h2>
                <p className="text-xl text-zinc-400 mb-10 max-w-2xl mx-auto">
                    Personalized reports & ongoing advisory to survive and thrive in the AI exponential era.
                    Limited to one client per week.
                </p>

                <Button asChild size="lg" className="bg-white text-black hover:bg-zinc-200 px-8 py-6 text-lg">
                    <Link href="/advisory">Apply for Access</Link>
                </Button>
            </div>
        </section>
    );
}
