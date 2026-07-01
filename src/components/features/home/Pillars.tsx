"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FlaskConical, Microscope, BrainCircuit, Gauge } from "lucide-react";
import { motion } from "framer-motion";
import Link from "next/link";

const products = [
    {
        title: "Digital Bioreactor",
        icon: FlaskConical,
        description: "AI-powered simulation of cell culture environments. Optimize biologic drug production without touching a single flask.",
        color: "text-primary",
        gradient: "from-primary/20 to-transparent",
        href: "/products#bioreactor",
    },
    {
        title: "Virtual R&D",
        icon: BrainCircuit,
        description: "Compress years of wet-lab experiments into days. Physics-informed neural networks simulate molecular interactions at scale.",
        color: "text-secondary",
        gradient: "from-secondary/20 to-transparent",
        href: "/products#virtual-rd",
    },
    {
        title: "Target Discovery Pipeline",
        icon: Microscope,
        description: "Identify novel molecular targets for cancer and rare diseases using multi-omics AI — uncovering what human researchers miss.",
        color: "text-blue-400",
        gradient: "from-blue-500/20 to-transparent",
        href: "/products#target-discovery",
    },
    {
        title: "Control Intelligence",
        icon: Gauge,
        description: "For systems too complex to control manually — too many variables, delayed feedback. We simulate, train AI, then deploy in shadow mode.",
        color: "text-orange-400",
        gradient: "from-orange-500/20 to-transparent",
        href: "/products#control-intelligence",
    },
];

export function Pillars() {
    return (
        <section className="py-24 bg-black/50 relative">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6 }}
                    viewport={{ once: true }}
                    className="text-center mb-16"
                >
                    <h2 className="text-3xl md:text-4xl font-bold tracking-tight mb-4">Our Products</h2>
                    <p className="text-muted-foreground text-lg max-w-xl mx-auto">
                        Four AI platforms built to make biology programmable and complex systems controllable.
                    </p>
                </motion.div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                    {products.map((product, index) => (
                        <motion.div
                            key={index}
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5, delay: index * 0.08 }}
                            viewport={{ once: true }}
                        >
                            <Link href={product.href}>
                                <Card className="h-full bg-black/40 border-white/10 backdrop-blur-sm hover:border-white/20 transition-all duration-300 group overflow-hidden cursor-pointer relative">
                                    <div className={`absolute inset-0 bg-gradient-to-br ${product.gradient} opacity-0 group-hover:opacity-100 transition-opacity duration-500`} />

                                    <CardHeader className="relative z-10">
                                        <div className="w-12 h-12 rounded-lg bg-white/5 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform duration-300">
                                            <product.icon className={`h-6 w-6 ${product.color}`} />
                                        </div>
                                        <div className="flex items-center gap-2 mb-1 flex-wrap">
                                            <CardTitle className="text-lg font-heading tracking-wide leading-snug">{product.title}</CardTitle>
                                        </div>
                                        <span className="text-xs font-mono px-2 py-0.5 rounded-full border border-green-500/40 bg-green-500/10 text-green-400 w-fit">
                                            Live
                                        </span>
                                    </CardHeader>
                                    <CardContent className="relative z-10">
                                        <p className="text-muted-foreground leading-relaxed text-sm">
                                            {product.description}
                                        </p>
                                    </CardContent>
                                </Card>
                            </Link>
                        </motion.div>
                    ))}
                </div>
            </div>
        </section>
    );
}
