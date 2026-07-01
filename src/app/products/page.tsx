"use client";

import { motion } from "framer-motion";
import { FlaskConical, BrainCircuit, Microscope, Gauge, ArrowRight } from "lucide-react";
import Link from "next/link";

const products = [
    {
        id: "bioreactor",
        icon: FlaskConical,
        name: "Digital Bioreactor",
        tagline: "Simulate cell culture. Optimize biologics.",
        color: "text-primary",
        border: "border-primary/30",
        bg: "bg-primary/10",
        hover: "from-primary/20",
        glow: "shadow-[0_0_40px_rgba(139,92,246,0.1)]",
        description: "The Digital Bioreactor is an AI-powered simulation engine that replicates the conditions inside a physical bioreactor — temperature, pH, dissolved oxygen, nutrient gradients, and cell growth dynamics — with high fidelity.\n\nInstead of running expensive, time-consuming physical experiments, researchers can simulate thousands of culture conditions in silico, identify optimal parameters, and reduce failure rates in production.",
        capabilities: [
            "Real-time cell growth simulation",
            "Multi-variable process optimization",
            "AI control agents for automated tuning",
            "Export parameters for physical lab validation",
        ],
    },
    {
        id: "virtual-rd",
        icon: BrainCircuit,
        name: "Virtual R&D",
        tagline: "Compress years into days.",
        color: "text-secondary",
        border: "border-secondary/30",
        bg: "bg-secondary/10",
        hover: "from-secondary/20",
        glow: "shadow-[0_0_40px_rgba(236,72,153,0.1)]",
        description: "Virtual R&D applies physics-informed neural networks and foundation models to simulate molecular interactions, pharmacokinetics, and biological pathways — replacing or augmenting early-stage wet lab work.\n\nResearch cycles that take months in a lab can run in hours. Teams get more iterations, test more hypotheses, and arrive at the clinic with better candidates.",
        capabilities: [
            "Molecular dynamics simulation",
            "ADMET property prediction",
            "Pharmacokinetic modeling",
            "Hypothesis-driven experiment design",
        ],
    },
    {
        id: "target-discovery",
        icon: Microscope,
        name: "Target Discovery Pipeline",
        tagline: "Find the targets biology hides.",
        color: "text-blue-400",
        border: "border-blue-500/30",
        bg: "bg-blue-500/10",
        hover: "from-blue-500/20",
        glow: "shadow-[0_0_40px_rgba(59,130,246,0.1)]",
        description: "Our Target Discovery Pipeline uses multi-omics AI — integrating genomics, transcriptomics, proteomics, and metabolomics — to identify novel molecular targets for cancer and rare diseases.\n\nTraditional approaches find targets in well-studied pathways. Ours finds signals buried in the biological noise — previously invisible to human researchers and classical bioinformatics tools.",
        capabilities: [
            "Multi-omics data integration",
            "Novel target identification for oncology",
            "Rare disease pathway analysis",
            "Provisional patent-protected methodology",
        ],
    },
    {
        id: "control-intelligence",
        icon: Gauge,
        name: "Control Intelligence",
        tagline: "Train in simulation. Deploy in shadow. Take control.",
        color: "text-orange-400",
        border: "border-orange-500/30",
        bg: "bg-orange-500/10",
        hover: "from-orange-500/20",
        glow: "shadow-[0_0_40px_rgba(249,115,22,0.1)]",
        description: "Some systems are too complex to control manually — too many variables in play, feedback that arrives too late, and consequences too costly to learn from in the real world.\n\nControl Intelligence simulates these environments with high fidelity, trains AI agents to master control within the simulation, then deploys them in shadow mode — running alongside existing systems, observing and validating before taking over.",
        capabilities: [
            "High-fidelity simulation of complex control environments",
            "Reinforcement learning agent training at scale",
            "Shadow mode deployment — observe before you act",
            "Applicable to bioreactors, energy grids, industrial processes & more",
        ],
    },
];

export default function ProductsPage() {
    return (
        <div className="min-h-screen bg-background">
            {/* Hero */}
            <section className="py-28 px-4 text-center relative overflow-hidden">
                <div className="absolute inset-0 z-0 opacity-20">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[700px] bg-primary/20 rounded-full blur-[128px]" />
                </div>
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                    className="relative z-10 max-w-4xl mx-auto"
                >
                    <h1 className="text-5xl md:text-7xl font-bold tracking-tighter mb-6">
                        Our <span className="text-primary">Products</span>
                    </h1>
                    <p className="text-xl md:text-2xl text-muted-foreground leading-relaxed max-w-2xl mx-auto">
                        Four AI platforms built to make biology programmable and complex systems controllable.
                    </p>
                </motion.div>
            </section>

            {/* Product cards */}
            <section className="pb-32 px-4">
                <div className="max-w-5xl mx-auto space-y-16">
                    {products.map((product, i) => (
                        <motion.div
                            key={product.id}
                            id={product.id}
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.6, delay: 0.05 }}
                            viewport={{ once: true }}
                            className={`rounded-3xl border ${product.border} ${product.bg} ${product.glow} p-8 md:p-12 relative overflow-hidden group`}
                        >
                            <div className={`absolute inset-0 bg-gradient-to-br ${product.hover} to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-700`} />
                            <div className="relative z-10">
                                {/* Header */}
                                <div className="flex flex-col md:flex-row md:items-center gap-4 mb-6">
                                    <div className={`w-14 h-14 rounded-2xl ${product.bg} border ${product.border} flex items-center justify-center shrink-0`}>
                                        <product.icon className={`w-7 h-7 ${product.color}`} />
                                    </div>
                                    <div>
                                        <div className="flex items-center gap-3 flex-wrap">
                                            <h2 className="text-3xl font-bold">{product.name}</h2>
                                            <span className="text-xs font-mono px-2.5 py-1 rounded-full border border-green-500/40 bg-green-500/10 text-green-400">
                                                Live
                                            </span>
                                        </div>
                                        <p className={`text-lg mt-1 ${product.color}`}>{product.tagline}</p>
                                    </div>
                                </div>

                                {/* Description + Capabilities */}
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                                    <div>
                                        {product.description.split("\n\n").map((para, j) => (
                                            <p key={j} className="text-muted-foreground leading-relaxed mb-4">{para}</p>
                                        ))}
                                        {product.id === "bioreactor" && (
                                            <Link
                                                href="/bioreactor/"
                                                className="inline-flex items-center gap-2 mt-2 mb-6 px-5 py-2.5 rounded-full bg-primary text-primary-foreground hover:opacity-90 transition-all font-medium text-sm shadow-[0_0_20px_rgba(139,92,246,0.3)]"
                                            >
                                                Launch Live Simulator <ArrowRight className="w-4 h-4" />
                                            </Link>
                                        )}
                                    </div>
                                    <div>
                                        <h3 className="text-sm font-semibold tracking-widest uppercase text-muted-foreground mb-4">Capabilities</h3>
                                        <ul className="space-y-3">
                                            {product.capabilities.map((cap, j) => (
                                                <li key={j} className="flex items-start gap-3">
                                                    <ArrowRight className={`w-4 h-4 mt-0.5 shrink-0 ${product.color}`} />
                                                    <span className="text-sm text-foreground">{cap}</span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </section>

            {/* CTA */}
            <section className="py-20 px-4 text-center border-t border-white/5 bg-zinc-950/60">
                <motion.div
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    transition={{ duration: 0.7 }}
                    viewport={{ once: true }}
                    className="max-w-2xl mx-auto"
                >
                    <h2 className="text-3xl font-bold mb-4">Interested in collaborating?</h2>
                    <p className="text-muted-foreground mb-8">
                        Whether you're a pharma company, research institution, industrial operator, or investor — we'd love to explore how AI7 can accelerate your work.
                    </p>
                    <Link
                        href="/contact"
                        className="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-primary text-primary-foreground font-semibold hover:opacity-90 transition-opacity"
                    >
                        Get in touch <ArrowRight className="w-4 h-4" />
                    </Link>
                </motion.div>
            </section>
        </div>
    );
}
