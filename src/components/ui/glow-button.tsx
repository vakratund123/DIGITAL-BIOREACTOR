"use client";

import React from "react";
import { cn } from "@/lib/utils";
import { motion, HTMLMotionProps } from "framer-motion";

interface GlowButtonProps extends Omit<HTMLMotionProps<"button">, "ref"> {
    children: React.ReactNode;
    className?: string;
    variant?: "primary" | "secondary";
}

export function GlowButton({ children, className, variant = "primary", ...props }: GlowButtonProps) {
    return (
        <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className={cn(
                "relative group px-8 py-4 rounded-full font-medium text-sm tracking-wider uppercase transition-all duration-300",
                variant === "primary"
                    ? "bg-black text-white border border-white/10 hover:border-primary/50"
                    : "bg-white/5 text-white border border-white/10 hover:bg-white/10",
                className
            )}
            {...props}
        >
            {/* Gradient Glow Background (Primary Only) */}
            {variant === "primary" && (
                <div className="absolute inset-0 rounded-full bg-gradient-to-r from-primary/20 via-secondary/20 to-primary/20 opacity-0 group-hover:opacity-100 blur-xl transition-opacity duration-500" />
            )}

            {/* Shimmer Effect */}
            <div className="absolute inset-0 rounded-full overflow-hidden">
                <div className="absolute top-0 left-[-100%] w-[50%] h-full bg-gradient-to-r from-transparent via-white/10 to-transparent skew-x-[-25deg] group-hover:animate-[shimmer_1.5s_infinite]" />
            </div>

            {/* Content */}
            <span className="relative z-10 flex items-center justify-center gap-2">
                {children}
            </span>
        </motion.button>
    );
}
