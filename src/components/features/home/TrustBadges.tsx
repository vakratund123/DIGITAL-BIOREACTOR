"use client";

import { motion } from "framer-motion";
import { FlaskConical, BadgeCheck } from "lucide-react";
import { NvidiaBadge } from "@/components/ui/nvidia-badge";

type IconBadge = {
    type?: "icon";
    icon: React.ElementType;
    label: string;
    sublabel: string;
    color: string;
    border: string;
    bg: string;
    glow: string;
};

type NvidiaEntry = {
    type: "nvidia";
    label: string;
    sublabel: string;
    color: string;
    border: string;
    bg: string;
    glow: string;
};

type Badge = IconBadge | NvidiaEntry;

const badges: Badge[] = [
    {
        type: "icon",
        icon: BadgeCheck,
        label: "Provisional Patent",
        sublabel: "IP Protection Filed",
        color: "text-purple-400",
        border: "border-purple-500/30",
        bg: "bg-purple-500/10",
        glow: "shadow-[0_0_20px_rgba(168,85,247,0.15)]",
    },
    {
        type: "nvidia",
        label: "NVIDIA Inception",
        sublabel: "Program Member",
        color: "text-[#76b900]",
        border: "border-[#76b900]/30",
        bg: "bg-white/5",
        glow: "shadow-[0_0_20px_rgba(118,185,0,0.15)]",
    },
    {
        type: "icon",
        icon: FlaskConical,
        label: "Biotech Startup",
        sublabel: "Incorporated in India",
        color: "text-blue-400",
        border: "border-blue-500/30",
        bg: "bg-blue-500/10",
        glow: "shadow-[0_0_20px_rgba(59,130,246,0.15)]",
    },
];

export function TrustBadges() {
    return (
        <section className="py-20 bg-zinc-950 relative overflow-hidden border-y border-white/5">
            {/* Background dot pattern */}
            <div
                className="absolute inset-0 opacity-10"
                style={{ backgroundImage: "radial-gradient(#444 1px, transparent 1px)", backgroundSize: "24px 24px" }}
            />

            <div className="max-w-5xl mx-auto px-4 relative z-10">
                <motion.p
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    transition={{ duration: 0.6 }}
                    viewport={{ once: true }}
                    className="text-center text-xs font-mono tracking-widest uppercase text-muted-foreground mb-10"
                >
                    Recognition &amp; Credentials
                </motion.p>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                    {badges.map((badge, i) => (
                        <motion.div
                            key={i}
                            initial={{ opacity: 0, y: 16 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.5, delay: i * 0.12 }}
                            viewport={{ once: true }}
                            className={`flex flex-col items-center gap-3 p-6 rounded-2xl border ${badge.border} ${badge.bg} ${badge.glow} backdrop-blur-sm group hover:scale-105 transition-transform duration-300`}
                        >
                            {badge.type === "nvidia" ? (
                                /* NVIDIA card — show the styled badge component */
                                <div className="flex flex-col items-center gap-3 w-full">
                                    <NvidiaBadge size="lg" />
                                </div>
                            ) : (
                                /* Icon card */
                                <>
                                    <div className={`w-12 h-12 rounded-xl ${badge.bg} border ${badge.border} flex items-center justify-center group-hover:scale-110 transition-transform duration-300`}>
                                        <badge.icon className={`w-6 h-6 ${badge.color}`} />
                                    </div>
                                    <div className="text-center">
                                        <p className={`font-semibold text-base ${badge.color}`}>{badge.label}</p>
                                        <p className="text-xs text-muted-foreground mt-0.5">{badge.sublabel}</p>
                                    </div>
                                </>
                            )}
                        </motion.div>
                    ))}
                </div>
            </div>
        </section>
    );
}
