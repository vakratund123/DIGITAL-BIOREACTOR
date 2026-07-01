"use client";

import { motion } from "framer-motion";
import { FlaskConical, BrainCircuit, Microscope, Dna, Cpu, Globe } from "lucide-react";

export default function MissionPage() {
    return (
        <div className="min-h-screen bg-background">
            {/* Hero */}
            <section className="py-32 px-4 text-center relative overflow-hidden">
                <div className="absolute inset-0 z-0 opacity-20">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-primary/20 rounded-full blur-[128px]" />
                </div>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                    className="relative z-10 max-w-4xl mx-auto"
                >
                    <h1 className="text-5xl md:text-7xl font-bold tracking-tighter mb-8">
                        Simulating <span className="text-primary">Tomorrow's Biology</span>.
                    </h1>
                    <p className="text-xl md:text-2xl text-muted-foreground leading-relaxed">
                        90% of drugs fail in clinical trials. Most failures are predictable — if you can simulate biology accurately enough.
                        AI7 is building that simulation layer.
                    </p>
                </motion.div>
            </section>

            {/* Roadmap */}
            <section className="py-24 bg-zinc-950/50 border-y border-white/5">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <motion.h2
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ duration: 0.6 }}
                        viewport={{ once: true }}
                        className="text-3xl font-bold text-center mb-16"
                    >
                        How We Get There
                    </motion.h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-12">
                        {[
                            {
                                icon: FlaskConical,
                                color: "text-secondary",
                                border: "border-secondary/20",
                                bg: "bg-secondary/10",
                                hover: "from-secondary/20",
                                phase: "Phase 1: Simulate",
                                desc: "Digital bioreactors and virtual lab environments that replicate cell culture conditions with AI precision — eliminating costly physical experiments.",
                            },
                            {
                                icon: Microscope,
                                color: "text-primary",
                                border: "border-primary/20",
                                bg: "bg-primary/10",
                                hover: "from-primary/20",
                                phase: "Phase 2: Discover",
                                desc: "Our target discovery pipeline uses multi-omics AI to identify novel molecular targets for cancer and rare diseases — finding signals buried in biological noise.",
                            },
                            {
                                icon: BrainCircuit,
                                color: "text-blue-400",
                                border: "border-blue-500/20",
                                bg: "bg-blue-500/10",
                                hover: "from-blue-500/20",
                                phase: "Phase 3: Scale",
                                desc: "Virtual R&D compresses years of experimental cycles into days. Faster iterations. Smarter hypotheses. Drugs that reach patients sooner.",
                            },
                        ].map((item, i) => (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.5, delay: i * 0.1 }}
                                viewport={{ once: true }}
                                className="p-6 rounded-xl bg-card border border-border/50 hover:border-white/50 transition-colors group relative overflow-hidden"
                            >
                                <div className={`absolute inset-0 bg-gradient-to-br ${item.hover} to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500`} />
                                <div className="space-y-6 relative z-10">
                                    <div className={`w-16 h-16 rounded-2xl ${item.bg} flex items-center justify-center border ${item.border}`}>
                                        <item.icon className={`w-8 h-8 ${item.color}`} />
                                    </div>
                                    <h2 className="text-2xl font-bold">{item.phase}</h2>
                                    <p className="text-muted-foreground">{item.desc}</p>
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Core Principles */}
            <section className="py-24">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <h2 className="text-3xl font-bold text-center mb-16">Core Principles</h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8">
                        {[
                            { icon: Dna, title: "Biology is Software", desc: "We treat biological systems as code to be read, debugged, and optimized using computation." },
                            { icon: Cpu, title: "Compute First", desc: "We solve problems in silicon before we touch a pipette. Simulation drives every lab decision." },
                            { icon: Globe, title: "Global Access", desc: "Better drugs, faster and cheaper. Our mission is to make life-saving therapies accessible to billions." },
                        ].map((item, i) => (
                            <motion.div
                                key={i}
                                initial={{ opacity: 0, y: 20 }}
                                whileInView={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.5, delay: i * 0.1 }}
                                viewport={{ once: true }}
                                className="p-6 rounded-xl bg-card border border-border/50 hover:border-primary/50 transition-colors group relative overflow-hidden"
                            >
                                <div className="absolute inset-0 bg-gradient-to-br from-primary/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                                <div className="relative z-10">
                                    <item.icon className="w-8 h-8 text-primary mb-4" />
                                    <h3 className="text-xl font-bold mb-2">{item.title}</h3>
                                    <p className="text-muted-foreground">{item.desc}</p>
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </div>
            </section>
        </div>
    );
}
