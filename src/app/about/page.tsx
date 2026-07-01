"use client";

import { motion } from "framer-motion";
import { BadgeCheck, Cpu, Dna, MapPin } from "lucide-react";

const highlights = [
    {
        icon: Dna,
        title: "Biotech Company",
        desc: "We build AI platforms that simulate biological systems — making drug discovery faster, smarter, and more predictable.",
    },
    {
        icon: BadgeCheck,
        title: "Provisional Patent",
        desc: "Our core technology is protected with a provisional patent filed for our digital bioreactor simulation methodology.",
    },
    {
        icon: Cpu,
        title: "NVIDIA Inception Member",
        desc: "Selected into the NVIDIA Inception Program — giving us access to cutting-edge GPU compute for our AI simulations.",
    },
    {
        icon: MapPin,
        title: "Based in India",
        desc: "AI7 Private Limited is incorporated in India, building world-class deep-tech from one of the world's fastest growing innovation hubs.",
    },
];

export default function AboutPage() {
    return (
        <div className="min-h-screen bg-background">
            {/* Hero */}
            <section className="py-32 px-4 text-center relative overflow-hidden">
                <div className="absolute inset-0 z-0 opacity-20">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-primary/20 rounded-full blur-[120px]" />
                </div>
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                    className="relative z-10 max-w-3xl mx-auto"
                >
                    <h1 className="text-5xl md:text-6xl font-bold tracking-tighter mb-6">
                        About <span className="text-primary">AI7</span>
                    </h1>
                    <p className="text-xl text-muted-foreground leading-relaxed">
                        AI7 Private Limited is a biotech startup at the intersection of artificial intelligence and biology.
                        We build computational tools that simulate biological systems — accelerating drug discovery and reducing clinical trial failures.
                    </p>
                </motion.div>
            </section>

            {/* Highlights Grid */}
            <section className="py-16 px-4">
                <div className="max-w-5xl mx-auto grid grid-cols-1 sm:grid-cols-2 gap-8">
                    {highlights.map((item, i) => (
                        <motion.div
                            key={i}
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5, delay: i * 0.1 }}
                            viewport={{ once: true }}
                            className="p-6 rounded-2xl bg-card border border-border/50 hover:border-primary/40 transition-colors group relative overflow-hidden"
                        >
                            <div className="absolute inset-0 bg-gradient-to-br from-primary/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                            <div className="relative z-10">
                                <item.icon className="w-8 h-8 text-primary mb-4" />
                                <h3 className="text-xl font-bold mb-2">{item.title}</h3>
                                <p className="text-muted-foreground leading-relaxed">{item.desc}</p>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </section>

            {/* Tagline closer */}
            <section className="py-20 px-4 text-center">
                <motion.p
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    transition={{ duration: 0.8 }}
                    viewport={{ once: true }}
                    className="text-2xl md:text-3xl font-semibold text-muted-foreground max-w-2xl mx-auto"
                >
                    Simulating Tomorrow's Biology —{" "}
                    <span className="text-primary">today</span>.
                </motion.p>
            </section>
        </div>
    );
}
