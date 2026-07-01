"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Lock, CheckCircle } from "lucide-react";
import { useState } from "react";

export default function AdvisoryPage() {
    const [submitted, setSubmitted] = useState(false);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        setSubmitted(true);
        // In a real app, this would send data to an API
    };

    return (
        <div className="min-h-screen bg-black text-white">
            {/* Hero Section */}
            <section className="py-24 px-4 border-b border-white/10 relative overflow-hidden">
                <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-purple-900/20 via-black to-black opacity-50" />
                <div className="max-w-4xl mx-auto text-center relative z-10">
                    <div className="inline-flex items-center justify-center p-3 bg-white/5 rounded-full mb-8 border border-white/10">
                        <Lock className="w-5 h-5 text-red-500 mr-2" />
                        <span className="text-sm font-mono tracking-widest uppercase text-red-500">Confidential</span>
                    </div>
                    <h1 className="text-5xl md:text-7xl font-bold tracking-tighter mb-6">
                        Exponential Preparation Advisory
                    </h1>
                    <p className="text-xl text-zinc-400 max-w-2xl mx-auto">
                        Strategic guidance for ultra-high-net-worth individuals to navigate the singularity.
                        Wealth preservation, longevity access, and existential risk mitigation.
                    </p>
                </div>
            </section>

            {/* Content & Form */}
            <div className="max-w-7xl mx-auto px-4 py-24 grid grid-cols-1 lg:grid-cols-2 gap-16">
                <div>
                    <h2 className="text-3xl font-bold mb-8">The Service</h2>
                    <div className="space-y-8">
                        <div className="flex gap-4">
                            <div className="w-12 h-12 rounded-full bg-purple-900/20 flex items-center justify-center flex-shrink-0 border border-purple-500/20">
                                <span className="text-purple-400 font-bold">01</span>
                            </div>
                            <div>
                                <h3 className="text-xl font-bold mb-2">Personalized Risk Assessment</h3>
                                <p className="text-zinc-400">
                                    Deep analysis of your portfolio, physical location, and biological status against AI-driven disruption scenarios.
                                </p>
                            </div>
                        </div>
                        <div className="flex gap-4">
                            <div className="w-12 h-12 rounded-full bg-cyan-900/20 flex items-center justify-center flex-shrink-0 border border-cyan-500/20">
                                <span className="text-cyan-400 font-bold">02</span>
                            </div>
                            <div>
                                <h3 className="text-xl font-bold mb-2">Longevity & Biotech Access</h3>
                                <p className="text-zinc-400">
                                    Early access to AI7's target discovery pipeline and partner network for experimental therapies.
                                </p>
                            </div>
                        </div>
                        <div className="flex gap-4">
                            <div className="w-12 h-12 rounded-full bg-red-900/20 flex items-center justify-center flex-shrink-0 border border-red-500/20">
                                <span className="text-red-400 font-bold">03</span>
                            </div>
                            <div>
                                <h3 className="text-xl font-bold mb-2">The Bunker Strategy</h3>
                                <p className="text-zinc-400">
                                    Physical and digital security protocols for the post-AGI world.
                                </p>
                            </div>
                        </div>
                    </div>

                    <div className="mt-12 p-6 bg-zinc-900/50 border border-white/10 rounded-lg">
                        <h3 className="text-lg font-bold mb-2">Pricing</h3>
                        <p className="text-zinc-400 mb-4">
                            Engagement starts at <span className="text-white font-bold">$50,000</span> for initial report.
                            Annual advisory retainer from <span className="text-white font-bold">$250,000</span>.
                        </p>
                        <p className="text-xs text-zinc-500 uppercase tracking-widest">
                            *Accredited Investors Only
                        </p>
                    </div>
                </div>

                <div className="bg-zinc-900/30 p-8 rounded-xl border border-white/10">
                    {submitted ? (
                        <div className="h-full flex flex-col items-center justify-center text-center py-12">
                            <CheckCircle className="w-16 h-16 text-green-500 mb-6" />
                            <h3 className="text-2xl font-bold mb-2">Application Received</h3>
                            <p className="text-zinc-400">
                                Our team will review your profile. If you qualify, we will contact you via encrypted signal within 48 hours.
                            </p>
                        </div>
                    ) : (
                        <>
                            <h3 className="text-2xl font-bold mb-6">Apply for Access</h3>
                            <form onSubmit={handleSubmit} className="space-y-6">
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <div className="space-y-2">
                                        <Label htmlFor="firstName">First name</Label>
                                        <Input id="firstName" placeholder="Elon" className="bg-black/50 border-white/10" required />
                                    </div>
                                    <div className="space-y-2">
                                        <Label htmlFor="lastName">Last name</Label>
                                        <Input id="lastName" placeholder="Musk" className="bg-black/50 border-white/10" required />
                                    </div>
                                </div>
                                <div className="space-y-2">
                                    <Label htmlFor="email">Email</Label>
                                    <Input id="email" type="email" placeholder="elon@x.ai" className="bg-black/50 border-white/10" required />
                                </div>
                                <div className="space-y-2">
                                    <Label htmlFor="netWorth">Estimated Net Worth</Label>
                                    <Input id="netWorth" placeholder="$100M+" className="bg-black/50 border-white/10" />
                                </div>
                                <div className="space-y-2">
                                    <Label htmlFor="message">Why do you need this?</Label>
                                    <Textarea
                                        id="message"
                                        placeholder="I want to live forever..."
                                        className="bg-black/50 border-white/10 min-h-[100px]"
                                    />
                                </div>
                                <Button type="submit" className="w-full bg-white text-black hover:bg-zinc-200 py-6 text-lg">
                                    Submit Application
                                </Button>
                            </form>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
